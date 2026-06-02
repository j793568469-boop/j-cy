import sys
import os
import json
import time
import asyncio
import logging
from pathlib import Path

import websockets

from config import load_config, save_config
from file_handler import list_directory, read_file, write_file
from executor import execute_command

# Suppress noisy websocket logs
logging.basicConfig(level=logging.INFO, format="%(asctime)s [AGENT] %(message)s")
logger = logging.getLogger(__name__)

HEARTBEAT_INTERVAL = 10  # seconds
RECONNECT_DELAY = 5      # seconds between reconnect attempts
MAX_RECONNECT_DELAY = 60


async def heartbeat_loop(ws, device_name):
    """Send heartbeat every HEARTBEAT_INTERVAL seconds."""
    while True:
        await asyncio.sleep(HEARTBEAT_INTERVAL)
        try:
            await ws.send(json.dumps({"type": "heartbeat", "device_name": device_name}))
        except Exception:
            break


def handle_message(msg: dict) -> dict:
    """Process a command from the server and return a response."""
    msg_type = msg.get("type")
    request_id = msg.get("request_id")

    if msg_type == "list_dir":
        result = list_directory(msg.get("path", ""))
    elif msg_type == "read_file":
        result = read_file(msg.get("path", ""))
    elif msg_type == "write_file":
        result = write_file(msg.get("path", ""), msg.get("content_base64", ""))
    elif msg_type == "exec":
        timeout = msg.get("timeout", 60)
        result = execute_command(msg.get("command", ""), timeout=timeout)
    else:
        result = {"error": f"Unknown command: {msg_type}"}

    if "error" in result:
        return {"type": "error", "request_id": request_id, "message": result["error"]}
    return {"type": "response", "request_id": request_id, "data": result}


async def run_agent(cfg: dict):
    device_name = cfg["device_name"]
    server_url = cfg["server_url"]
    token = cfg["token"]
    delay = RECONNECT_DELAY

    while True:
        try:
            logger.info(f"Connecting to {server_url} as {device_name}...")
            async with websockets.connect(server_url, max_size=200 * 1024 * 1024) as ws:
                # Register
                await ws.send(json.dumps({
                    "type": "register",
                    "device_name": device_name,
                    "token": token,
                }))

                raw = await ws.recv()
                resp = json.loads(raw)
                if resp.get("type") != "registered":
                    logger.error(f"Registration failed: {resp}")
                    continue

                logger.info(f"Registered as {device_name}")
                delay = RECONNECT_DELAY  # Reset delay on success

                # Start heartbeat in background
                heartbeat_task = asyncio.create_task(heartbeat_loop(ws, device_name))

                try:
                    async for raw in ws:
                        try:
                            msg = json.loads(raw)
                        except json.JSONDecodeError:
                            continue

                        if msg.get("type") == "heartbeat":
                            continue  # Server ack, ignore

                        # Handle command in this task (simpler, good enough for 20 users)
                        response = handle_message(msg)
                        await ws.send(json.dumps(response))

                finally:
                    heartbeat_task.cancel()

        except websockets.ConnectionClosed:
            logger.warning("Connection closed, reconnecting...")
        except ConnectionRefusedError:
            logger.warning(f"Server unreachable, retrying in {delay}s...")
        except Exception as e:
            logger.error(f"Error: {e}")

        await asyncio.sleep(delay)
        delay = min(delay * 2, MAX_RECONNECT_DELAY)


def main():
    cfg = load_config()

    # First-run: prompt for config
    if "--setup" in sys.argv:
        print("=== Company Hub Agent Setup ===")
        server = input(f"Server URL [{cfg['server_url']}]: ").strip()
        if server:
            cfg["server_url"] = server
        name = input(f"Device name [{cfg['device_name']}]: ").strip()
        if name:
            cfg["device_name"] = name
        token = input(f"Auth token [{cfg['token']}]: ").strip()
        if token:
            cfg["token"] = token
        save_config(cfg)
        print(f"Config saved to {cfg}")
        return

    logger.info(f"Device: {cfg['device_name']}")
    logger.info(f"Server: {cfg['server_url']}")

    try:
        asyncio.run(run_agent(cfg))
    except KeyboardInterrupt:
        logger.info("Agent stopped.")


if __name__ == "__main__":
    main()
