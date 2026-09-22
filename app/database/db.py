import httpx
from app.config import settings


class Database:
    def __init__(self):
        self.account_id = settings.cloudflare_account_id
        self.database_id = settings.d1_database_id
        self.api_token = settings.cloudflare_api_token
        self.base_url = (
            f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}"
            f"/d1/database/{self.database_id}/query"
        )

    async def execute(self, sql: str, params: list | None = None):
        params = params or []
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }
        payload = {
            "sql": sql,
            "params": params,
        }

        async with httpx.AsyncClient() as client:
            response = await client.post(self.base_url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()

        if not data.get("success"):
            raise Exception(f"Database query failed: {data.get('errors')}")

        results = data.get("result", [{}])[0].get("results", [])
        statement = sql.strip().upper()
        if statement.startswith("SELECT") or "RETURNING" in statement:
            return results
        return []


def get_db():
    return Database()
