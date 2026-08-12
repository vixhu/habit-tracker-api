import os

import httpx
from dotenv import load_dotenv

load_dotenv()


class D1Database:
    def __init__(self):
        self.account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
        self.database_id = os.getenv("D1_DATABASE_ID")
        self.api_token = os.getenv("CLOUDFLARE_API_TOKEN")

        if not self.account_id:
            raise RuntimeError("CLOUDFLARE_ACCOUNT_ID is not set")

        if not self.database_id:
            raise RuntimeError("D1_DATABASE_ID is not set")

        if not self.api_token:
            raise RuntimeError("CLOUDFLARE_API_TOKEN is not set")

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