from __future__ import annotations

import os
import sys
import json
import asyncio
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles

from config import HOST, PORT, AUTH_TOKEN, HEARTBEAT_TIMEOUT
from device_manager import device_manager
from file_service import file_service

logging.basicConfig(level=logging.INFO, format="%(asctime)s [SERVER] %(message)s")
logger = logging.getLogger(__name__)

WEB_DIR = Path(__file__).parent.parent / "web"


def check_auth(request: Request):
    token = request.headers.get("Authorization", "").replace("Bearer ", "")
    if token != AUTH_TOKEN:
        raise HTTPException(status_code=401, detail="Unauthorized")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info(f"Server starting on {HOST}:{PORT}")
    logger.info(f"Auth token: {AUTH_TOKEN[:4]}{'*' * (len(AUTH_TOKEN) - 4)}")
    yield
    logger.info("Server shutting down")


app = FastAPI(title="Company Hub", lifespan=lifespan)


# --- HTTP API ---

@app.get("/", response_class=HTMLResponse)
async def index():
    html_path = WEB_DIR / "index.html"
    return HTMLResponse(html_path.read_text(encoding="utf-8"))


@app.get("/style.css")
async def css():
    return FileResponse(WEB_DIR / "style.css", media_type="text/css")


@app.get("/app.js")
async def js():
    return FileResponse(WEB_DIR / "app.js", media_type="application/javascript")


@app.get("/api/devices")
async def api_devices(request: Request):
    check_auth(request)
    return JSONResponse(device_manager.list_devices())


@app.post("/api/device/{device_name}/browse")
async def api_browse(device_name: str, request: Request):
    check_auth(request)
    body = await request.json()
    path = body.get("path", "C:\\Users")

    ws = device_manager.get_ws(device_name)
    if not ws:
        return JSONResponse({"error": "Device offline"}, status_code=404)

    try:
        result = await file_service.list_dir(ws, path)
        return JSONResponse(result)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/device/{device_name}/download")
async def api_download(device_name: str, request: Request):
    check_auth(request)
    body = await request.json()
    path = body.get("path")
    if not path:
        return JSONResponse({"error": "path is required"}, status_code=400)

    ws = device_manager.get_ws(device_name)
    if not ws:
        return JSONResponse({"error": "Device offline"}, status_code=404)

    try:
        result = await file_service.read_file(ws, path)
        return JSONResponse(result)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/device/{device_name}/upload")
async def api_upload(device_name: str, request: Request):
    check_auth(request)
    body = await request.json()
    path = body.get("path")
    content = body.get("content_base64")
    if not path or not content:
        return JSONResponse({"error": "path and content_base64 required"}, status_code=400)

    ws = device_manager.get_ws(device_name)
    if not ws:
        return JSONResponse({"error": "Device offline"}, status_code=404)

    try:
        result = await file_service.write_file(ws, path, content)
        return JSONResponse(result)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/device/{device_name}/exec")
async def api_exec(device_name: str, request: Request):
    check_auth(request)
    body = await request.json()
    command = body.get("command")
    if not command:
        return JSONResponse({"error": "command is required"}, status_code=400)

    ws = device_manager.get_ws(device_name)
    if not ws:
        return JSONResponse({"error": "Device offline"}, status_code=404)

    try:
        result = await file_service.exec_command(ws, command)
        return JSONResponse(result)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


@app.post("/api/device/{device_name}/exec-long")
async def api_exec_long(device_name: str, request: Request):
    """Long-running exec with 10min server timeout and 5min agent timeout."""
    check_auth(request)
    body = await request.json()
    command = body.get("command")
    if not command:
        return JSONResponse({"error": "command is required"}, status_code=400)

    ws = device_manager.get_ws(device_name)
    if not ws:
        return JSONResponse({"error": "Device offline"}, status_code=404)

    try:
        result = await file_service.exec_command(ws, command, timeout=600, agent_timeout=300)
        return JSONResponse(result)
    except asyncio.TimeoutError:
        return JSONResponse({"error": "Command timed out (5 min limit)"}, status_code=504)
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=500)


# --- WebSocket ---

@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()

    # Wait for registration message
    try:
        raw = await ws.receive_text()
        msg = json.loads(raw)
    except Exception:
        await ws.close(code=4001)
        return

    if msg.get("type") != "register" or msg.get("token") != AUTH_TOKEN:
        await ws.close(code=4003)
        return

    device_name = msg["device_name"]
    client_ip = ws.client.host if ws.client else "unknown"
    device_manager.register(device_name, ws, client_ip)
    logger.info(f"Device registered: {device_name} ({client_ip})")

    await ws.send_json({"type": "registered", "device_name": device_name})

    try:
        while True:
            raw = await ws.receive_text()
            msg = json.loads(raw)

            if msg.get("type") == "heartbeat":
                device_manager.heartbeat(device_name)
            elif msg.get("type") in ("response", "error"):
                file_service.resolve(msg["request_id"], msg)
            else:
                logger.warning(f"Unknown message from {device_name}: {msg.get('type')}")

    except WebSocketDisconnect:
        logger.info(f"Device disconnected: {device_name}")
    except Exception as e:
        logger.error(f"WebSocket error for {device_name}: {e}")
    finally:
        device_manager.unregister(device_name)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=HOST, port=PORT)
