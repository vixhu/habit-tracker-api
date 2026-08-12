-- Migration number: 0003 	 2026-08-12T00:47:41.048Z


CREATE TABLE habit_completions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    habit_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,

    completion_date TEXT NOT NULL,
    completed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

    created_by INTEGER,
    updated_by INTEGER,

    FOREIGN KEY (habit_id) REFERENCES habits(id),
    FOREIGN KEY (user_id) REFERENCES users(id),

    UNIQUE(habit_id, completion_date)
);