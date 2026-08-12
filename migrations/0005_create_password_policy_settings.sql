CREATE TABLE password_policy_settings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    min_length INTEGER NOT NULL DEFAULT 8,
    max_length INTEGER NOT NULL DEFAULT 128,

    require_uppercase BOOLEAN NOT NULL DEFAULT 1,
    require_lowercase BOOLEAN NOT NULL DEFAULT 1,
    require_number BOOLEAN NOT NULL DEFAULT 1,
    require_special_char BOOLEAN NOT NULL DEFAULT 1,

    allow_previous_passwords INTEGER NOT NULL DEFAULT 5,

    max_attempts INTEGER NOT NULL DEFAULT 5,
    lockout_duration_minutes INTEGER NOT NULL DEFAULT 15,
    password_expiry_days INTEGER NOT NULL DEFAULT 90,

    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);
