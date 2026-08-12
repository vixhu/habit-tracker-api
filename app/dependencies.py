from fastapi import Request
from app.database.db import Database

def get_db(request: Request) -> Database:
    return Database()
