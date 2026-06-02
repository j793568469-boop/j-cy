import os

# Server config
HOST = os.getenv("COMPANY_HUB_HOST", "0.0.0.0")
PORT = int(os.getenv("COMPANY_HUB_PORT", "9876"))

# Auth token — change this before deployment!
AUTH_TOKEN = os.getenv("COMPANY_HUB_TOKEN", "company-hub-secret-2026")

# Heartbeat timeout (seconds) — mark device offline after this
HEARTBEAT_TIMEOUT = 30

# File transfer limits
MAX_FILE_SIZE_MB = 100  # Max single file size for transfer
MAX_FILE_SIZE = MAX_FILE_SIZE_MB * 1024 * 1024
