-- Migration number: 0002 	 2026-08-12T00:47:17.745Z

CREATE TABLE habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL,

    name TEXT NOT NULL,
    description TEXT,

    -- Habit configuration
    frequency_type TEXT NOT NULL DEFAULT 'daily',
    frequency_value INTEGER NOT NULL DEFAULT 1,

    -- Goal
    target_count INTEGER NOT NULL DEFAULT 1,

    -- Scheduling
    start_date TEXT NOT NULL DEFAULT CURRENT_DATE,
    end_date TEXT,

    -- Reminder
    reminder_enabled INTEGER NOT NULL DEFAULT 0,
    reminder_time TEXT,

    -- Appearance
    icon TEXT,
    color TEXT,

    -- Status
    is_active INTEGER NOT NULL DEFAULT 1,
    is_archived INTEGER NOT NULL DEFAULT 0,

    -- Audit
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by INTEGER,

    FOREIGN KEY (user_id) REFERENCES users(id),
    FOREIGN KEY (created_by) REFERENCES users(id),
    FOREIGN KEY (updated_by) REFERENCES users(id)
);