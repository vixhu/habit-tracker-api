-- Initial D1 schema converted from the ten SQLAlchemy models.
-- Dates/times use ISO text; booleans use integers.
-- Client-side scalar defaults translated to SQL defaults.
-- No new foreign keys; enum checks enforce declared choices.


CREATE TABLE "users" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "username" TEXT NOT NULL UNIQUE,
    "email" TEXT NOT NULL UNIQUE,
    "password" TEXT,
    "first_name" TEXT NOT NULL,
    "last_name" TEXT NOT NULL,
    "avatar_url" TEXT,
    "timezone" TEXT NOT NULL,
    "last_login_at" TEXT NOT NULL,
    "is_admin" INTEGER NOT NULL DEFAULT 0 CHECK ("is_admin" IN (0, 1)),
    "is_email_verified" INTEGER DEFAULT 0 CHECK ("is_email_verified" IN (0, 1)),
    "is_active" INTEGER NOT NULL DEFAULT 1 CHECK ("is_active" IN (0, 1)),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL,
    "deleted_at" TEXT,
    "deleted_by" INTEGER
);


CREATE TABLE "user_settings" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL UNIQUE,
    "theme" TEXT NOT NULL DEFAULT 'system' CHECK ("theme" IN ('system', 'light', 'dark')),
    "language" TEXT NOT NULL DEFAULT 'en',
    "time_format" TEXT NOT NULL DEFAULT '12h' CHECK ("time_format" IN ('12h', '24h')),
    "date_format" TEXT NOT NULL DEFAULT 'DD/MM/YYYY',
    "notifications_enabled" INTEGER NOT NULL DEFAULT 1 CHECK ("notifications_enabled" IN (0, 1)),
    "push_notifications" INTEGER NOT NULL DEFAULT 1 CHECK ("push_notifications" IN (0, 1)),
    "email_notifications" INTEGER NOT NULL DEFAULT 1 CHECK ("email_notifications" IN (0, 1)),
    "first_day_of_week" INTEGER NOT NULL DEFAULT 0,
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL
);


CREATE TABLE "user_sessions" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "refresh_token_hash" TEXT NOT NULL,
    "device_name" TEXT,
    "ip_address" TEXT,
    "user_agent" TEXT,
    "expires_at" TEXT NOT NULL,
    "is_revoked" INTEGER NOT NULL DEFAULT 0 CHECK ("is_revoked" IN (0, 1)),
    "revoked_at" TEXT,
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL
);


CREATE TABLE "email_otps" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "otp_code" TEXT NOT NULL,
    "expires_at" TEXT NOT NULL,
    "is_used" INTEGER DEFAULT 0 CHECK ("is_used" IN (0, 1)),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL
);
CREATE INDEX ix_email_otps_id ON "email_otps" ("id");

CREATE TABLE "password_reset_tokens" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "reset_token" TEXT NOT NULL,
    "expires_at" TEXT NOT NULL,
    "is_used" INTEGER NOT NULL DEFAULT 0 CHECK ("is_used" IN (0, 1)),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER
);
CREATE INDEX ix_password_reset_tokens_reset_token ON "password_reset_tokens" ("reset_token");

CREATE TABLE "habits" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "title" TEXT NOT NULL,
    "description" TEXT,
    "start_date" TEXT NOT NULL,
    "end_date" TEXT,
    "frequency_type" TEXT NOT NULL DEFAULT 'daily' CHECK ("frequency_type" IN ('daily', 'weekly', 'monthly')),
    "frequency_value" INTEGER NOT NULL DEFAULT 1,
    "target_value" INTEGER NOT NULL DEFAULT 1,
    "target_unit" TEXT NOT NULL DEFAULT 'count' CHECK ("target_unit" IN ('count', 'minutes', 'hours')),
    "is_active" INTEGER NOT NULL DEFAULT 1 CHECK ("is_active" IN (0, 1)),
    "is_public" INTEGER NOT NULL DEFAULT 0 CHECK ("is_public" IN (0, 1)),
    "is_archived" INTEGER NOT NULL DEFAULT 0 CHECK ("is_archived" IN (0, 1)),
    "is_completed" INTEGER NOT NULL DEFAULT 0 CHECK ("is_completed" IN (0, 1)),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL
);


CREATE TABLE "habit_schedules" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "habit_id" INTEGER NOT NULL,
    "day_of_week" INTEGER NOT NULL,
    "target_time" TEXT,
    "is_active" INTEGER NOT NULL DEFAULT 1 CHECK ("is_active" IN (0, 1)),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL
);


CREATE TABLE "habit_completions" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "habit_id" INTEGER NOT NULL,
    "completion_date" TEXT NOT NULL,
    "completed_at" TEXT NOT NULL,
    "value" NUMERIC(10,2) NOT NULL,
    "notes" TEXT,
    "source" TEXT NOT NULL DEFAULT 'manual' CHECK ("source" IN ('manual', 'reminder')),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL,
    "updated_at" TEXT NOT NULL,
    "updated_by" INTEGER NOT NULL
);


CREATE TABLE "habit_events" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "habit_id" INTEGER NOT NULL,
    "event_name" TEXT NOT NULL,
    "event_date" TEXT NOT NULL,
    "event_type" TEXT NOT NULL CHECK ("event_type" IN ('completed', 'missed', 'skipped')),
    "event_data" TEXT NOT NULL,
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL
);


CREATE TABLE "ai_insights" (
    "id" INTEGER PRIMARY KEY AUTOINCREMENT,
    "user_id" INTEGER NOT NULL,
    "habit_id" INTEGER NOT NULL,
    "insight_type" TEXT NOT NULL CHECK ("insight_type" IN ('streak', 'trend', 'suggestion')),
    "title" TEXT NOT NULL,
    "content" TEXT NOT NULL,
    "metadata" TEXT NOT NULL,
    "generated_at" TEXT NOT NULL,
    "expires_at" TEXT NOT NULL,
    "is_read" INTEGER NOT NULL DEFAULT 0 CHECK ("is_read" IN (0, 1)),
    "created_at" TEXT NOT NULL,
    "created_by" INTEGER NOT NULL
);

