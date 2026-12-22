"""Create a private local demo configuration once. Never overwrite credentials."""
from pathlib import Path
import os
import secrets

base = Path(__file__).resolve().parents[1]
content = (base / ".env.example").read_text(encoding="utf-8")
content = content.replace("__GENERATE_SECRET_KEY__", secrets.token_hex(48))
content = content.replace("__GENERATE_DB_PASSWORD__", secrets.token_hex(24))
try:
    fd = os.open(base / ".env", os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
except FileExistsError:
    raise SystemExit("Файл .env уже существует. Значения сохранены.")
with os.fdopen(fd, "w", encoding="utf-8") as out:
    out.write(content)
print("Готов локальный .env для демонстрации. Не передавайте его другим людям.")
