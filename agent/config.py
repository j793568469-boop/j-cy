import os
import sys
import json
from pathlib import Path

# Agent config file path — next to the exe (not inside the PyInstaller temp dir)
if getattr(sys, 'frozen', False):
    # Running as PyInstaller exe: config is next to the .exe file
    CONFIG_FILE = Path(sys.executable).parent / "agent_config.json"
else:
    # Running as script: config is next to this .py file
    CONFIG_FILE = Path(__file__).parent / "agent_config.json"

# Default config
DEFAULT_CONFIG = {
    "server_url": "ws://192.168.1.100:9876/ws",
    "device_name": "PC-001",
    "token": "company-hub-secret-2026",
}

# Allowed directories for file operations (safety whitelist)
ALLOWED_PREFIXES = [
    "C:\\Users",
    "D:\\",
    "E:\\",
    "/Users",      # macOS
    "/home",       # Linux
]


def load_config() -> dict:
    if CONFIG_FILE.exists():
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
            # Merge with defaults
            for k, v in DEFAULT_CONFIG.items():
                cfg.setdefault(k, v)
            return cfg
    return DEFAULT_CONFIG.copy()


def save_config(cfg: dict):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)


def is_path_allowed(path: str) -> bool:
    # Normalize path separators for cross-platform checking
    normalized = path.replace("\\", "/")
    return any(normalized.startswith(prefix.replace("\\", "/")) for prefix in ALLOWED_PREFIXES)
