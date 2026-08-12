from fastapi import Request
from app.database.d1 import D1Database
from app.main import db

def get_db(request: Request) -> D1Database:
    # Since we instantiate db globally in main.py, we can just return it.
    # Alternatively, you could instantiate it per request if needed.
    return db
