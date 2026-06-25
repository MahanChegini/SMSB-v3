# SMS.ir Telegram Bot

بات تلگرام برای مدیریت و مشاهده اطلاعات پنل پیامک SMS.ir (بدون ارسال پیامک).

## امکانات

- تنظیم API Key شخصی هر کاربر (با اعتبارسنجی از طریق موجودی)
- مشاهده موجودی پیامکی، خطوط، گزارش ارسال و دریافت
- راهنمای API Key، Sandbox، پشتیبانی

## Deploy روی Render (رایگان)

بات با **Webhook** روی **Web Service رایگان** Render اجرا می‌شود (نه Background Worker).

1. کد را روی GitHub بگذارید (بدون `.env`)
2. Render → **New → Web Service** (نه Worker)
3. repo را connect کنید
4. Build: `pip install -r requirements.txt`
5. Start: `python bot.py`
6. Plan: **Free**
7. Environment Variables:
   - `TELEGRAM_BOT_TOKEN`
   - `ENCRYPTION_SECRET`
   - `BOT_MODE` = `webhook`

`WEBHOOK_URL` روی Render خودکار از `RENDER_EXTERNAL_URL` پر می‌شود.

**نکته:** پلن رایگان بعد از ۱۵ دقیقه بی‌فعالیتی sleep می‌شود؛ اولین پیام بعد از sleep ممکن است ۳۰–۶۰ ثانیه تأخیر داشته باشد.

## تست روی کامپیوتر (polling)

در `.env` بگذارید: `BOT_MODE=polling` سپس `python bot.py`

## هاست اشتراکی (cPanel و مشابه)

معمولاً **مناسب نیست** — بات Python نیاز به اجرای مداوم یا Webhook با HTTPS دارد؛ هاست اشتراکی اغلب فقط PHP/سایت استاتیک است.

## امنیت

- API Key کاربران رمزنگاری‌شده در SQLite ذخیره می‌شود
- `.env` را commit نکنید

## مستندات API

https://apidocs.sms.ir/
