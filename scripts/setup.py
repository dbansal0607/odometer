"""Initialize local secrets once. Preserve all existing settings."""
import secrets
from pathlib import Path

root = Path(__file__).resolve().parents[1]
path = root / ".env"
lines = (path if path.exists() else root / ".env.example").read_text().splitlines()
for key in ("POSTGRES_PASSWORD","ODO_DB_PASSWORD","ODO_TOKEN"):
    match = next((i for i, s in enumerate(lines) if s.startswith(key+"=")), None)
    if match is None:
        lines.append(key+"="+secrets.token_hex(32))
    elif not lines[match].partition("=")[2].strip():
        lines[match] = key+"="+secrets.token_hex(32)
path.write_text("\n".join(lines)+"\n")
print("Local configuration ready.")
