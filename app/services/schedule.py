"""Due-day and streak rules shared by Today, dashboard, and analytics.

frequency_days is a comma-separated list of weekday numbers, Monday=1
through Sunday=7. 0 is accepted as Sunday. Example: "1,2,3,4,5".

weekly and times_per_week are week quotas (Monday–Sunday). A week counts
once the number of successful check-ins reaches frequency_value. The
current week does not break a streak while it can still be finished.
Skipped days do not count toward that quota.

Streak rule:
- A due day with no completion breaks the streak.
- status=skipped does not break the streak and does not increment it.
- status=partial counts as done when quantity_logged >= quantity_target
  (quantity habits) or quantity_logged >= target_count (count habits).
  Otherwise partial does not increment and does not break.
- status=done increments.
- Today with no completion is still open: it does not break the streak.
"""

from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo


def parse_iso_date(value):
    if not value:
        return None
    text = str(value)[:10]
    try:
        return datetime.strptime(text, "%Y-%m-%d").date()
    except ValueError:
        return None


def local_today(tz_name: str | None) -> date:
    if tz_name:
        try:
            return datetime.now(ZoneInfo(tz_name)).date()
        except Exception:
            pass
    return datetime.now(timezone.utc).date()


def resolve_day(date_str: str | None, tz_name: str | None) -> date:
    parsed = parse_iso_date(date_str) if date_str else None
    return parsed or local_today(tz_name)


def weekday_number(day: date) -> int:
    return day.isoweekday()


def parse_frequency_days(value) -> set[int]:
    if value is None:
        return set()
    if isinstance(value, (list, tuple)):
        raw_parts = value
    else:
        text = str(value).strip()
        if not text:
            return set()
        if text.startswith("["):
            text = text.strip("[]")
        raw_parts = text.split(",")
    days = set()
    for part in raw_parts:
        try:
            number = int(str(part).strip())
        except ValueError:
            continue
        if number == 0:
            number = 7
        if 1 <= number <= 7:
            days.add(number)
    return days


def _truthy(value) -> bool:
    return str(value).lower() in {"1", "true", "yes"}


def in_date_range(habit: dict, day: date) -> bool:
    if not _truthy(habit.get("is_active", True)):
        return False
    if _truthy(habit.get("is_archived", False)):
        return False
    start = parse_iso_date(habit.get("start_date"))
    end = parse_iso_date(habit.get("end_date"))
    if start and day < start:
        return False
    if end and day > end:
        return False
    return True


def frequency_type(habit: dict) -> str:
    return str(habit.get("frequency_type") or "daily").lower()


def is_week_quota(habit: dict) -> bool:
    return frequency_type(habit) in {"weekly", "times_per_week"}


def is_scheduled_day(habit: dict, day: date) -> bool:
    """True when this calendar day is a checkpoint for a daily or custom habit."""
    if not in_date_range(habit, day):
        return False
    kind = frequency_type(habit)
    if kind == "custom_days":
        return weekday_number(day) in parse_frequency_days(habit.get("frequency_days"))
    if is_week_quota(habit):
        return False
    return True


def meets_target(habit: dict, completion: dict) -> bool:
    """Partial is done when the logged amount reaches the habit's goal.

    Quantity habits compare quantity_logged to quantity_target.
    Count habits compare quantity_logged to target_count (done_count).
    """
    logged = completion.get("quantity_logged")
    if logged is None:
        return False
    try:
        amount = float(logged)
    except (TypeError, ValueError):
        return False
    quantity_target = habit.get("quantity_target")
    if quantity_target is not None:
        try:
            return amount >= float(quantity_target)
        except (TypeError, ValueError):
            return False
    try:
        target_count = float(habit.get("target_count") or 1)
    except (TypeError, ValueError):
        target_count = 1
    return amount >= target_count


def classify_completion(habit: dict, completion: dict | None) -> str:
    """Return done, neutral, or miss."""
    if not completion:
        return "miss"
    status = str(completion.get("status") or "").lower()
    if status == "skipped":
        return "neutral"
    if status == "done":
        return "done"
    if status == "partial":
        return "done" if meets_target(habit, completion) else "neutral"
    if status in {"miss", "missed"}:
        return "miss"
    return "neutral"


def counts_as_done(habit: dict, completion: dict | None) -> bool:
    return classify_completion(habit, completion) == "done"


def week_start(day: date) -> date:
    return day - timedelta(days=day.weekday())


def quota_target(habit: dict) -> int:
    try:
        return max(int(habit.get("frequency_value") or 1), 1)
    except (TypeError, ValueError):
        return 1


def done_in_week(habit: dict, start: date, by_date: dict) -> int:
    done = 0
    for offset in range(7):
        completion = by_date.get(start + timedelta(days=offset))
        if counts_as_done(habit, completion):
            done += 1
    return done


def week_due_today(habit: dict, day: date, by_date: dict) -> bool:
    """A quota habit is due today until this week's successes reach frequency_value.

    Today's own success still counts as due so the row stays on the list.
    """
    if not in_date_range(habit, day) or not is_week_quota(habit):
        return False
    start = week_start(day)
    done = done_in_week(habit, start, by_date)
    today_done = counts_as_done(habit, by_date.get(day))
    if today_done:
        return True
    return done < quota_target(habit)


def is_due_on(habit: dict, day: date, by_date: dict | None = None) -> bool:
    by_date = by_date or {}
    if is_week_quota(habit):
        return week_due_today(habit, day, by_date)
    return is_scheduled_day(habit, day)


def index_completions(rows: list[dict]) -> dict:
    indexed = {}
    for row in rows:
        parsed = parse_iso_date(row.get("completion_date"))
        if parsed:
            indexed[parsed] = row
    return indexed


def progress_for(habit: dict, completion: dict | None) -> dict:
    logged = None
    if completion and completion.get("quantity_logged") is not None:
        logged = completion.get("quantity_logged")
    done = counts_as_done(habit, completion)
    return {
        "done_count": 1 if done else 0,
        "target_count": int(habit.get("target_count") or 1),
        "quantity_logged": logged if logged is not None else 0,
        "quantity_target": habit.get("quantity_target"),
    }


def _earliest(habit: dict, today: date) -> date:
    start = parse_iso_date(habit.get("start_date"))
    floor = today - timedelta(days=400)
    if start and start > floor:
        return start
    return floor


def _daily_kinds(habit: dict, by_date: dict, today: date):
    day = _earliest(habit, today)
    while day <= today:
        if is_scheduled_day(habit, day):
            completion = by_date.get(day)
            if completion is None and day == today:
                yield day, "open"
            else:
                yield day, classify_completion(habit, completion)
        day += timedelta(days=1)


def _weekly_kinds(habit: dict, by_date: dict, today: date):
    start = week_start(_earliest(habit, today))
    current_week = week_start(today)
    while start <= current_week:
        if any(in_date_range(habit, start + timedelta(days=offset)) for offset in range(7)):
            done = done_in_week(habit, start, by_date)
            if done >= quota_target(habit):
                yield start, "done"
            elif start == current_week:
                yield start, "open"
            else:
                yield start, "miss"
        start += timedelta(days=7)


def _streaks_from_kinds(kinds: list[str]) -> tuple[int, int]:
    best = 0
    run = 0
    for kind in kinds:
        if kind == "done":
            run += 1
            best = max(best, run)
        elif kind == "neutral":
            continue
        elif kind == "open":
            continue
        else:
            run = 0
    current = 0
    for kind in reversed(kinds):
        if kind == "open":
            continue
        if kind == "done":
            current += 1
            continue
        if kind == "neutral":
            continue
        break
    return current, best


def streak_pair(habit: dict, rows: list[dict], today: date) -> tuple[int, int]:
    by_date = index_completions(rows)
    if is_week_quota(habit):
        kinds = [kind for _, kind in _weekly_kinds(habit, by_date, today)]
    else:
        kinds = [kind for _, kind in _daily_kinds(habit, by_date, today)]
    return _streaks_from_kinds(kinds)


def rate_between(habit: dict, rows: list[dict], today: date, window_days: int) -> float:
    by_date = index_completions(rows)
    start = today - timedelta(days=window_days - 1)
    done = 0
    checkpoints = 0
    if is_week_quota(habit):
        week = week_start(start)
        last = week_start(today)
        while week <= last:
            if week + timedelta(days=6) < start:
                week += timedelta(days=7)
                continue
            if not any(in_date_range(habit, week + timedelta(days=offset)) for offset in range(7)):
                week += timedelta(days=7)
                continue
            kind = "done" if done_in_week(habit, week, by_date) >= quota_target(habit) else "miss"
            if week == last and kind == "miss":
                week += timedelta(days=7)
                continue
            checkpoints += 1
            if kind == "done":
                done += 1
            week += timedelta(days=7)
    else:
        day = start
        while day <= today:
            if is_scheduled_day(habit, day):
                completion = by_date.get(day)
                if completion is None and day == today:
                    day += timedelta(days=1)
                    continue
                kind = classify_completion(habit, completion)
                if kind == "neutral":
                    day += timedelta(days=1)
                    continue
                checkpoints += 1
                if kind == "done":
                    done += 1
            day += timedelta(days=1)
    if checkpoints == 0:
        return 0.0
    return done / checkpoints
