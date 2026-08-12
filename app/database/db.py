import aiosqlite

class Database:
    def __init__(self):
        self.local_db_path = "local.db"

    async def execute(self, sql: str, params: list | None = None):
        params = params or []
        
        async with aiosqlite.connect(self.local_db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(sql, params) as cursor:
                if sql.strip().upper().startswith("SELECT") or "RETURNING" in sql.strip().upper():
                    rows = await cursor.fetchall()
                    await db.commit()
                    return [dict(row) for row in rows]
                else:
                    await db.commit()
                    return []