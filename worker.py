from fastapi import FastAPI, Request
from workers import WorkerEntrypoint
import asgi

app = FastAPI(title="Habit Tracker API")


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        return await asgi.fetch(
            app, request, self.env
        )


@app.get("/")
async def root():
    return {
        "message": "Habit Tracker API is running"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}


@app.get("/health/database")
async def database_health(request: Request):
    db = request.scope["env"].DB

    result = await db.prepare(
        "SELECT 1 AS connected"
    ).first()

    return {
        "database": "Cloudflare D1",
        "connected": result.connected == 1
    }