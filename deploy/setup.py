import json
import sys
import os

config_path = os.path.join(os.path.dirname(os.path.abspath(sys.argv[0])), "agent_config.json")

print("=" * 40)
print("  Company Hub Agent Setup")
print("=" * 40)
print()

name = input("Enter your name: ").strip()
server = input("Enter server IP (e.g. 192.168.11.199): ").strip()

config = {
    "server_url": f"ws://{server}:9876/ws",
    "device_name": name,
    "token": "company-hub-secret-2026"
}

with open(config_path, "w", encoding="utf-8") as f:
    json.dump(config, f, indent=2, ensure_ascii=False)

print()
print(f"Config saved to: {config_path}")
print(f"  server_url: {config['server_url']}")
print(f"  device_name: {config['device_name']}")
print()
