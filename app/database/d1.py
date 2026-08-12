import aiosqlite

class D1Database:
    def __init__(self, db_binding=None):
        self.db_binding = db_binding
        self.local_db_path = "local.db"

    async def execute(self, sql: str, params: list | None = None):
        params = params or []
        
        if self.db_binding:
            # Native Cloudflare D1 Binding
            stmt = self.db_binding.prepare(sql)
            if params:
                stmt = stmt.bind(*params)
            
            result = await stmt.all()
            
            # The result from stmt.all() can be a dict-like or JSProxy object
            # We want to extract the 'results' array and ensure it's a list of dicts.
            if hasattr(result, "to_py"):
                # Handle pyodide JsProxy
                result = result.to_py()
            
            if isinstance(result, dict):
                return result.get("results", [])
            elif hasattr(result, "results"):
                return list(result.results)
            else:
                return []
        else:
            # Local fallback using aiosqlite for uvicorn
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