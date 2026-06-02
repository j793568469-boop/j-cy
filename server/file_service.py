import uuid
import asyncio
from fastapi import WebSocket

from config import MAX_FILE_SIZE


class FileService:
    """Sends file operation commands to agent and waits for response."""

    def __init__(self):
        self._pending: dict[str, asyncio.Future] = {}

    def set_pending(self, request_id: str, future: asyncio.Future):
        self._pending[request_id] = future

    def resolve(self, request_id: str, data: dict):
        fut = self._pending.pop(request_id, None)
        if fut and not fut.done():
            fut.set_result(data)

    async def send_command(
        self, ws: WebSocket, command: dict, timeout: float = 30
    ) -> dict:
        request_id = str(uuid.uuid4())
        command["request_id"] = request_id

        loop = asyncio.get_event_loop()
        future = loop.create_future()
        self.set_pending(request_id, future)

        await ws.send_json(command)
        return await asyncio.wait_for(future, timeout=timeout)

    async def list_dir(self, ws: WebSocket, path: str) -> dict:
        return await self.send_command(ws, {"type": "list_dir", "path": path})

    async def read_file(self, ws: WebSocket, path: str) -> dict:
        return await self.send_command(ws, {"type": "read_file", "path": path})

    async def write_file(
        self, ws: WebSocket, path: str, content_base64: str
    ) -> dict:
        if len(content_base64) * 3 // 4 > MAX_FILE_SIZE:
            return {"error": f"File too large (max {MAX_FILE_SIZE // 1024 // 1024}MB)"}
        return await self.send_command(
            ws,
            {"type": "write_file", "path": path, "content_base64": content_base64},
            timeout=120,
        )

    async def exec_command(self, ws: WebSocket, command: str, timeout: float = 120, agent_timeout: int = 60) -> dict:
        return await self.send_command(
            ws, {"type": "exec", "command": command, "timeout": agent_timeout}, timeout=timeout
        )


file_service = FileService()
