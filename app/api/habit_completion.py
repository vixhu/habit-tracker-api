from datetime import date

from fastapi import APIRouter, Depends

from app.schemas.habit_completion import (
    HabitCompletionCreate,
    HabitCompletionResponse,
    HabitCompletionUpdate,
)
from app.services.habit_completion_service import (
    HabitCompletionService,
    get_habit_completion_service,
)
from app.services.token_service import oauth2_scheme

router = APIRouter(prefix="/habit-completion", tags=["Habit Completion API"])


@router.post("/complete")
async def complete_habit(
    habit_completion_data: HabitCompletionCreate,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.complete_habit(habit_completion_data, token)


@router.post("/undo/{habit_completion_id}")
async def undo_habit_completion(
    habit_completion_id: int,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.undo_habit_completion(habit_completion_id, token)


@router.put("/update")
async def update_habit_completion(
    habit_completion_data: HabitCompletionUpdate,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.update_habit_completion(
        habit_completion_data, token
    )


@router.get("/by-date/{completion_date}", response_model=list[HabitCompletionResponse])
async def get_completion_by_date(
    completion_date: date,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.get_completion_by_date(completion_date, token)


@router.get("/daily/{completion_date}", response_model=list[HabitCompletionResponse])
async def get_daily_completions(
    completion_date: date,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.get_daily_completions(completion_date, token)


@router.get("/by-habit/{habit_id}", response_model=list[HabitCompletionResponse])
async def get_all_habit_completions(
    habit_id: int,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.get_all_habit_completions(habit_id, token)


@router.get("/by-date-range", response_model=list[HabitCompletionResponse])
async def get_completions_by_date_range(
    from_date: date,
    to_date: date,
    token: str = Depends(oauth2_scheme),
    habit_completion_service: HabitCompletionService = Depends(
        get_habit_completion_service
    ),
):
    return await habit_completion_service.get_completions_by_date_range(
        from_date, to_date, token
    )
