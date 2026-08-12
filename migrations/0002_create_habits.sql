-- Migration number: 0002 	 2026-08-12T00:47:17.745Z

CREATE TABLE habits (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    user_id INTEGER NOT NULL,

    name TEXT NOT NULL,
    description TEXT,

    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    created_by INTEGER,

    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_by INTEGER,

    FOREIGN KEY (user_id) REFERENCES users(id)
);