import httpx
from app.config import settings


class D1Database:
    def __init__(self):
        self.account_id = settings.CLOUDFLARE_ACCOUNT_ID
        self.database_id = settings.D1_DATABASE_ID
        self.api_token = settings.CLOUDFLARE_API_TOKEN

        self.url = (
            "https://api.cloudflare.com/client/v4"
            f"/accounts/{self.account_id}"
            f"/d1/database/{self.database_id}/query"
        )

    async def execute(self, sql: str, params: list | None = None):
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
        }

        payload = {
            "sql": sql,
            "params": params or [],
        }

        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.post(
                self.url,
                headers=headers,
                json=payload,
            )

        response.raise_for_status()

        data = response.json()

        if not data.get("success"):
            raise RuntimeError(
                f"D1 query failed: {data.get('errors')}"
            )

        return data