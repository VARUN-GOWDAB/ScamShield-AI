"""Bound JSON requests before FastAPI parses them."""

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

MAX_REQUEST_BYTES = 256 * 1024


class LimitRequestBody:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] != "http"
            or scope["method"] not in {"POST", "PUT", "PATCH"}
            or not scope["path"].startswith("/api/v1/")
        ):
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        media_type = headers.get("content-type", "").split(";", 1)[0].strip().lower()
        data: bytearray | None = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(data) + len(chunk) > MAX_REQUEST_BYTES:
                await JSONResponse(
                    {"detail": "Request body exceeds 256 KiB."}, status_code=413
                )(scope, receive, send)
                return
            data.extend(chunk)
            if not message.get("more_body"):
                break

        if data and media_type != "application/json":
            await JSONResponse(
                {"detail": "Use application/json for request bodies."}, status_code=415
            )(scope, receive, send)
            return

        async def replay() -> dict:
            nonlocal data
            if data is not None:
                body = bytes(data)
                data = None
                return {"type": "http.request", "body": body, "more_body": False}
            return await receive()

        await self.app(scope, replay, send)
