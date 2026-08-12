from fastapi import Request
from app.database.d1 import D1Database

def get_db(request: Request) -> D1Database:
    env = request.scope.get("env")
    db_binding = env.DB if env and hasattr(env, "DB") else None
    return D1Database(db_binding=db_binding)
