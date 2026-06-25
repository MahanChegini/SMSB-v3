import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
ENCRYPTION_SECRET = os.getenv("ENCRYPTION_SECRET", "default-dev-secret-change-me")
SMS_API_BASE = "https://api.sms.ir/v1"
DATABASE_PATH = os.getenv("DATABASE_PATH", "bot_data.db")

# webhook: برای Render رایگان | polling: برای تست روی کامپیوتر
BOT_MODE = os.getenv("BOT_MODE", "webhook").lower()
PORT = int(os.getenv("PORT", "8000"))
WEBHOOK_PATH = os.getenv("WEBHOOK_PATH", "telegram-webhook")

# آدرس عمومی سرویس (Render خودکار RENDER_EXTERNAL_URL را می‌دهد)
_raw_webhook_url = os.getenv("WEBHOOK_URL") or os.getenv("RENDER_EXTERNAL_URL", "")
WEBHOOK_URL = _raw_webhook_url.rstrip("/")

