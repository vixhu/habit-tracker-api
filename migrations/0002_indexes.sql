-- Indexes that match the ownership and uniqueness rules of the habit tables.
-- Applied after 0001. Existing rows are left in place.

CREATE UNIQUE INDEX IF NOT EXISTS uq_habit_completion_day
ON habit_completions (habit_id, completion_date);

CREATE UNIQUE INDEX IF NOT EXISTS uq_habit_schedule_slot
ON habit_schedules (habit_id, day_of_week, target_time);

CREATE INDEX IF NOT EXISTS ix_habits_user_id ON habits (user_id);
CREATE INDEX IF NOT EXISTS ix_habit_schedules_habit_id ON habit_schedules (habit_id);
CREATE INDEX IF NOT EXISTS ix_habit_completions_user_date
ON habit_completions (user_id, completion_date);
CREATE INDEX IF NOT EXISTS ix_habit_events_user_habit
ON habit_events (user_id, habit_id, event_type);
CREATE INDEX IF NOT EXISTS ix_user_sessions_user ON user_sessions (user_id);
CREATE INDEX IF NOT EXISTS ix_email_otps_user ON email_otps (user_id);
CREATE INDEX IF NOT EXISTS ix_ai_insights_user ON ai_insights (user_id, is_read);
