from fastapi import Request
from app.database.d1 import D1Database

db = D1Database()

def get_db(request: Request) -> D1Database:
    return db
