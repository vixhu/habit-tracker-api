from fastapi import Depends, HTTPException

from app.database import Database, get_db
from app.schemas.routines import RoutineCreate
from app.services.user_service import UserService, get_user_service
from app.utils.pagination import page_meta, page_window


class RoutineService:
    def __init__(self, db, user_service: UserService):
        self.db = db
        self.user_service = user_service

    async def get_all_routines(self, token: str, page: int | None = None, limit: int | None = None):
        user = await self.user_service.get_user_from_token(token)
        window = page_window(page, limit)
        where = "WHERE user_id = ?"
        params = [user["id"]]

        if window is None:
            return await self.db.execute(
                f"SELECT * FROM routines {where} ORDER BY id DESC",
                params,
            )

        page, limit, offset = window
        count_rows = await self.db.execute(f"SELECT COUNT(*) AS total FROM routines {where}", params)
        total = count_rows[0]["total"] if count_rows else 0
        results = await self.db.execute(
            f"SELECT * FROM routines {where} ORDER BY id DESC LIMIT ? OFFSET ?",
            params + [limit, offset],
        )
        return {"data": results, **page_meta(page, limit, total)}

    async def create_routine(self, routine_data: RoutineCreate, token: str):
        user = await self.user_service.get_user_from_token(token)
        results = await self.db.execute(
            """
            INSERT INTO routines (user_id, name, habit_ids)
            VALUES (?, ?, ?)
            RETURNING id
            """,
            [user["id"], routine_data.name, routine_data.habit_ids],
        )
        if not results:
            raise HTTPException(status_code=500, detail="Failed to create routine")

        return {
            "message": "Routine created successfully",
            "id": results[0]["id"],
        }


def get_routine_service(
    db: Database = Depends(get_db),
    user_service: UserService = Depends(get_user_service),
) -> RoutineService:
    return RoutineService(db, user_service)
