from workers import WorkerEntrypoint


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        import asgi

        from main import app

        return await asgi.fetch(
            app,
            request,
            self.env,
        )