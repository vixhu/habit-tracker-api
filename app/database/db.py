import httpx
from app.config import settings

class Database:
    def __init__(self):
        self.account_id = settings.CLOUDFLARE_ACCOUNT_ID
        self.database_id = settings.D1_DATABASE_ID
        self.api_token = settings.CLOUDFLARE_API_TOKEN
        self.base_url = f"https://api.cloudflare.com/client/v4/accounts/{self.account_id}/d1/database/{self.database_id}/query"

    async def execute(self, sql: str, params: list | None = None):
        params = params or []
        
        headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "sql": sql,
            "params": params
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(self.base_url, headers=headers, json=payload)
            response.raise_for_status()
            data = response.json()
            
            if not data.get("success"):
                raise Exception(f"Database query failed: {data.get('errors')}")
                
            results = data.get("result", [{}])[0].get("results", [])
            
            if sql.strip().upper().startswith("SELECT") or "RETURNING" in sql.strip().upper():
                return results
            else:
                return []