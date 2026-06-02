from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import Optional
from fastapi import WebSocket


@dataclass
class Device:
    device_name: str
    ws: WebSocket
    ip: str
    last_heartbeat: float = field(default_factory=time.time)

    @property
    def is_online(self) -> bool:
        return time.time() - self.last_heartbeat < 30


class DeviceManager:
    def __init__(self):
        self._devices: dict[str, Device] = {}

    def register(self, device_name: str, ws: WebSocket, ip: str):
        self._devices[device_name] = Device(
            device_name=device_name, ws=ws, ip=ip
        )

    def unregister(self, device_name: str):
        self._devices.pop(device_name, None)

    def get_by_ws(self, ws: WebSocket) -> Device | None:
        for d in self._devices.values():
            if d.ws is ws:
                return d
        return None

    def heartbeat(self, device_name: str):
        if device_name in self._devices:
            self._devices[device_name].last_heartbeat = time.time()

    def get_ws(self, device_name: str) -> WebSocket | None:
        d = self._devices.get(device_name)
        if d and d.is_online:
            return d.ws
        return None

    def list_devices(self) -> list[dict]:
        now = time.time()
        return [
            {
                "name": d.device_name,
                "ip": d.ip,
                "online": now - d.last_heartbeat < 30,
                "last_seen": d.last_heartbeat,
            }
            for d in self._devices.values()
        ]


device_manager = DeviceManager()
