import os
import base64
import stat
from datetime import datetime
from pathlib import Path

from config import is_path_allowed


def list_directory(path: str) -> dict:
    if not is_path_allowed(path):
        return {"error": f"Access denied: {path}"}

    p = Path(path)
    if not p.exists():
        return {"error": f"Path not found: {path}"}
    if not p.is_dir():
        return {"error": f"Not a directory: {path}"}

    items = []
    try:
        for entry in sorted(p.iterdir(), key=lambda e: (not e.is_dir(), e.name.lower())):
            try:
                st = entry.stat()
                items.append({
                    "name": entry.name,
                    "is_dir": entry.is_dir(),
                    "size": st.st_size if not entry.is_dir() else None,
                    "modified": datetime.fromtimestamp(st.st_mtime).strftime("%Y-%m-%d %H:%M"),
                })
            except (PermissionError, OSError):
                items.append({
                    "name": entry.name,
                    "is_dir": entry.is_dir(),
                    "size": None,
                    "modified": None,
                    "error": "access denied",
                })
    except PermissionError:
        return {"error": f"Permission denied: {path}"}

    return {"path": str(p), "items": items}


def read_file(path: str) -> dict:
    if not is_path_allowed(path):
        return {"error": f"Access denied: {path}"}

    p = Path(path)
    if not p.exists():
        return {"error": f"File not found: {path}"}
    if not p.is_file():
        return {"error": f"Not a file: {path}"}

    # Size check: 100MB
    size = p.stat().st_size
    if size > 100 * 1024 * 1024:
        return {"error": f"File too large ({size // 1024 // 1024}MB, max 100MB)"}

    try:
        content = p.read_bytes()
        return {
            "path": str(p),
            "filename": p.name,
            "size": size,
            "content_base64": base64.b64encode(content).decode("ascii"),
        }
    except PermissionError:
        return {"error": f"Permission denied: {path}"}


def write_file(path: str, content_base64: str) -> dict:
    if not is_path_allowed(path):
        return {"error": f"Access denied: {path}"}

    try:
        content = base64.b64decode(content_base64)
    except Exception:
        return {"error": "Invalid base64 content"}

    # Size check
    if len(content) > 100 * 1024 * 1024:
        return {"error": f"File too large ({len(content) // 1024 // 1024}MB, max 100MB)"}

    p = Path(path)
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(content)
        return {"path": str(p), "size": len(content), "status": "ok"}
    except PermissionError:
        return {"error": f"Permission denied: {path}"}
