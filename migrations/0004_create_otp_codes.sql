CREATE TABLE otp_codes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL,
    otp_code TEXT NOT NULL,
    otp_type TEXT NOT NULL DEFAULT 'EMAIL',
    expires_at TEXT NOT NULL,
    is_used BOOLEAN NOT NULL DEFAULT 0,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER NOT NULL,

    FOREIGN KEY (user_id) REFERENCES users(id)
);
