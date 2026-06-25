import asyncio
import logging

from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    ConversationHandler,
    MessageHandler,
    filters,
)

from config import (
    BOT_MODE,
    PORT,
    TELEGRAM_BOT_TOKEN,
    WEBHOOK_PATH,
    WEBHOOK_URL,
)
from database import get_api_key, has_api_key, init_db, save_api_key
from formatters import (
    format_pack_list,
    format_receive_list,
    format_send_item,
    format_send_list,
    split_message,
)
from sms_client import SmsIrClient, SmsIrError

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# Conversation states
WAITING_API_KEY = 1
WAITING_MESSAGE_ID = 2
WAITING_PACK_ID = 3

BTN_CREDIT = "📊 موجودی پیامکی"
BTN_LINES = "📞 خطوط من"
BTN_SEND_REPORTS = "📤 گزارش ارسال"
BTN_RECEIVE_REPORTS = "📥 گزارش دریافت"
BTN_API_KEY = "🔑 تنظیم API Key"
BTN_GUIDE = "❓ راهنمای API Key"
BTN_SANDBOX = "🧪 Sandbox چیست؟"
BTN_SUPPORT = "📞 پشتیبانی"
BTN_BACK = "◀️ بازگشت"

BTN_SEND_LIVE = "ارسال‌های امروز"
BTN_SEND_ARCHIVE = "ارسال‌های آرشیو"
BTN_SEND_PACKS = "مجموعه‌های روز"
BTN_SEND_BY_ID = "جستجوی پیام"
BTN_PACK_BY_ID = "جستجوی مجموعه"

BTN_RECV_LATEST = "تازه‌ترین دریافتی"
BTN_RECV_LIVE = "دریافتی‌های امروز"
BTN_RECV_ARCHIVE = "آرشیو دریافت"

WELCOME_TEXT = (
    "سلام! 👋\n"
    "به بات SMS.ir خوش آمدید.\n\n"
    "با این بات می‌توانید موجودی، خطوط و گزارش‌های پنل پیامک خود را "
    "مستقیماً از تلگرام بررسی کنید.\n\n"
    "برای شروع، API Key خود را وارد کنید."
)

API_KEY_PROMPT = (
    "🔑 لطفاً API Key خود را ارسال کنید:\n\n"
    "⚠️ این پیام را در گروه‌ها فوروارد نکنید."
)

API_KEY_SUCCESS = (
    "ارتباط شما با پنل پیامک برقرار شد ✅\n\n"
    "از منوی پایین می‌توانید امکانات بات را استفاده کنید."
)

GUIDE_TEXT = (
    "❓ راهنمای دریافت API Key\n\n"
    "۱. وارد پنل کاربری SMS.ir شوید\n"
    "۲. از منوی «برنامه‌نویسان» → «لیست کلیدهای API» بروید\n"
    "۳. روی «ایجاد کلید جدید» کلیک کنید\n"
    "۴. نوع کلید را «عملیاتی» (Production) انتخاب کنید\n\n"
    "⚠️ نکته مهم:\n"
    "برای استفاده واقعی از بات، کلید باید در حالت «عملیاتی» باشد "
    "و نه «Sandbox». کلید Sandbox فقط برای تست توسعه‌دهندگان است "
    "و داده‌های واقعی پنل را نشان نمی‌دهد.\n\n"
    "۵. کلید ایجاد شده را در بات از «تنظیم API Key» وارد کنید."
)

SANDBOX_TEXT = (
    "🧪 Sandbox چیست؟\n\n"
    "Sandbox محیط تستی SMS.ir است که برای توسعه‌دهندگان طراحی شده.\n\n"
    "ویژگی‌ها:\n"
    "• پیامک واقعی ارسال نمی‌شود\n"
    "• اعتبار واقعی کسر نمی‌شود\n"
    "• پاسخ‌ها شبیه‌سازی‌شده هستند\n"
    "• گزارش‌ها در سامانه ثبت نمی‌شوند\n\n"
    "برای استفاده روزمره از بات، کلید «عملیاتی» (Production) بسازید.\n"
    "کلید Sandbox فقط برای آزمایش API در محیط توسعه مناسب است."
)

SUPPORT_TEXT = (
    "📞 ارتباط با پشتیبانی SMS.ir\n\n"
    "☎️ شماره پشتیبانی: 0212853\n\n"
    "همچنین می‌توانید از داخل پنل کاربری، "
    "از بخش «تیکت پشتیبانی» تیکت ثبت کنید.\n\n"
    "🌐 https://sms.ir"
)


def main_menu_keyboard() -> ReplyKeyboardMarkup:
    rows = [
        [BTN_CREDIT, BTN_LINES],
        [BTN_SEND_REPORTS, BTN_RECEIVE_REPORTS],
        [BTN_API_KEY, BTN_GUIDE],
        [BTN_SANDBOX, BTN_SUPPORT],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def send_menu_keyboard() -> ReplyKeyboardMarkup:
    rows = [
        [BTN_SEND_LIVE, BTN_SEND_ARCHIVE],
        [BTN_SEND_PACKS, BTN_SEND_BY_ID],
        [BTN_PACK_BY_ID, BTN_BACK],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def receive_menu_keyboard() -> ReplyKeyboardMarkup:
    rows = [
        [BTN_RECV_LATEST, BTN_RECV_LIVE],
        [BTN_RECV_ARCHIVE, BTN_BACK],
    ]
    return ReplyKeyboardMarkup(rows, resize_keyboard=True)


def client_for_user(user_id: int) -> SmsIrClient | None:
    key = get_api_key(user_id)
    if not key:
        return None
    return SmsIrClient(key)


async def send_long(update: Update, text: str, reply_markup=None) -> None:
    chunks = split_message(text)
    for i, chunk in enumerate(chunks):
        markup = reply_markup if i == len(chunks) - 1 else None
        await update.message.reply_text(chunk, reply_markup=markup)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    user_id = update.effective_user.id
    if has_api_key(user_id):
        await update.message.reply_text(
            "سلام! 👋 به بات SMS.ir خوش آمدید.\nاز منوی پایین یک گزینه را انتخاب کنید.",
            reply_markup=main_menu_keyboard(),
        )
        return ConversationHandler.END
    await update.message.reply_text(WELCOME_TEXT)
    await update.message.reply_text(API_KEY_PROMPT)
    return WAITING_API_KEY


async def receive_api_key(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    user_id = update.effective_user.id
    api_key = update.message.text.strip()

    if len(api_key) < 10:
        await update.message.reply_text("❌ API Key نامعتبر به نظر می‌رسد. دوباره تلاش کنید.")
        return WAITING_API_KEY

    client = SmsIrClient(api_key)
    try:
        await client.get_credit()
    except SmsIrError as e:
        await update.message.reply_text(f"❌ خطا در اتصال:\n{e.message}")
        return WAITING_API_KEY
    except Exception:
        await update.message.reply_text("❌ خطا در ارتباط با سرور SMS.ir. بعداً تلاش کنید.")
        return WAITING_API_KEY

    save_api_key(user_id, api_key)
    await update.message.reply_text(API_KEY_SUCCESS, reply_markup=main_menu_keyboard())
    return ConversationHandler.END


async def setup_api_key(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text(API_KEY_PROMPT)
    return WAITING_API_KEY


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    await update.message.reply_text("عملیات لغو شد.", reply_markup=main_menu_keyboard())
    return ConversationHandler.END


async def require_key_message(update: Update) -> SmsIrClient | None:
    client = client_for_user(update.effective_user.id)
    if not client:
        await update.message.reply_text(
            "ابتدا API Key خود را از «تنظیم API Key» وارد کنید.",
        )
    return client


async def show_credit(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        credit = await client.get_credit()
        await update.message.reply_text(
            f"📊 موجودی پیامکی شما:\n\n💰 {credit} پیامک",
            reply_markup=main_menu_keyboard(),
        )
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=main_menu_keyboard())


async def show_lines(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        lines = await client.get_lines()
        if not lines:
            text = "📞 خطی برای ارسال یافت نشد."
        else:
            numbered = "\n".join(f"  {i}. {line}" for i, line in enumerate(lines, 1))
            text = f"📞 خطوط شما:\n\n{numbered}"
        await update.message.reply_text(text, reply_markup=main_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=main_menu_keyboard())


async def open_send_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    await update.message.reply_text(
        "📤 گزارش ارسال — یک گزینه را انتخاب کنید:",
        reply_markup=send_menu_keyboard(),
    )


async def open_receive_menu(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    await update.message.reply_text(
        "📥 گزارش دریافت — یک گزینه را انتخاب کنید:",
        reply_markup=receive_menu_keyboard(),
    )


async def show_send_live(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        data = await client.get_send_live(page_size=10)
        text = format_send_list(data, "📤 ارسال‌های امروز:")
        await send_long(update, text, reply_markup=send_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=send_menu_keyboard())


async def show_send_archive(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        data = await client.get_send_archive(page_size=10)
        text = format_send_list(data, "📤 ارسال‌های آرشیو:")
        await send_long(update, text, reply_markup=send_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=send_menu_keyboard())


async def show_send_packs(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        data = await client.get_send_packs(page_size=10)
        text = format_pack_list(data)
        await send_long(update, text, reply_markup=send_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=send_menu_keyboard())


async def prompt_message_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    client = await require_key_message(update)
    if not client:
        return ConversationHandler.END
    await update.message.reply_text(
        "شناسه پیامک (messageId) را ارسال کنید:\nمثال: 89545112",
        reply_markup=send_menu_keyboard(),
    )
    return WAITING_MESSAGE_ID


async def receive_message_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    client = await require_key_message(update)
    if not client:
        return ConversationHandler.END

    raw = update.message.text.strip()
    if raw in MENU_BUTTONS:
        await menu_handler(update, context)
        return ConversationHandler.END
    if not raw.isdigit():
        await update.message.reply_text("❌ شناسه باید عدد باشد. دوباره ارسال کنید.")
        return WAITING_MESSAGE_ID

    try:
        data = await client.get_send_report(int(raw))
        text = "📨 گزارش پیامک:\n\n" + format_send_item(data)
        await send_long(update, text, reply_markup=send_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=send_menu_keyboard())
    return ConversationHandler.END


async def prompt_pack_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    client = await require_key_message(update)
    if not client:
        return ConversationHandler.END
    await update.message.reply_text(
        "شناسه مجموعه (packId) را ارسال کنید:\n"
        "مثال: bdec19c9-2736-4095-8ef1-ea21afe3771f",
        reply_markup=send_menu_keyboard(),
    )
    return WAITING_PACK_ID


async def receive_pack_id(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int:
    client = await require_key_message(update)
    if not client:
        return ConversationHandler.END

    pack_id = update.message.text.strip()
    if pack_id in MENU_BUTTONS:
        await menu_handler(update, context)
        return ConversationHandler.END
    if len(pack_id) < 10:
        await update.message.reply_text("❌ شناسه مجموعه نامعتبر است. دوباره ارسال کنید.")
        return WAITING_PACK_ID

    try:
        data = await client.get_send_pack(pack_id)
        text = format_send_list(data, f"📦 گزارش مجموعه {pack_id}:")
        await send_long(update, text, reply_markup=send_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=send_menu_keyboard())
    return ConversationHandler.END


async def show_receive_latest(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        data = await client.get_receive_latest(count=10)
        text = format_receive_list(data, "📥 تازه‌ترین پیام‌های دریافتی:")
        await send_long(update, text, reply_markup=receive_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=receive_menu_keyboard())


async def show_receive_live(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        data = await client.get_receive_live(page_size=10)
        text = format_receive_list(data, "📥 دریافتی‌های امروز:")
        await send_long(update, text, reply_markup=receive_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=receive_menu_keyboard())


async def show_receive_archive(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    client = await require_key_message(update)
    if not client:
        return
    try:
        data = await client.get_receive_archive(page_size=10)
        text = format_receive_list(data, "📥 آرشیو دریافت:")
        await send_long(update, text, reply_markup=receive_menu_keyboard())
    except SmsIrError as e:
        await update.message.reply_text(f"❌ {e.message}", reply_markup=receive_menu_keyboard())


async def show_guide(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(GUIDE_TEXT, reply_markup=main_menu_keyboard())


async def show_sandbox(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(SANDBOX_TEXT, reply_markup=main_menu_keyboard())


async def show_support(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(SUPPORT_TEXT, reply_markup=main_menu_keyboard())


async def back_to_main(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("منوی اصلی:", reply_markup=main_menu_keyboard())


MENU_BUTTONS = {
    BTN_CREDIT,
    BTN_LINES,
    BTN_SEND_REPORTS,
    BTN_RECEIVE_REPORTS,
    BTN_API_KEY,
    BTN_GUIDE,
    BTN_SANDBOX,
    BTN_SUPPORT,
    BTN_BACK,
    BTN_SEND_LIVE,
    BTN_SEND_ARCHIVE,
    BTN_SEND_PACKS,
    BTN_SEND_BY_ID,
    BTN_PACK_BY_ID,
    BTN_RECV_LATEST,
    BTN_RECV_LIVE,
    BTN_RECV_ARCHIVE,
}


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> int | None:
    text = update.message.text
    if text not in MENU_BUTTONS:
        return None

    mapping = {
        BTN_CREDIT: show_credit,
        BTN_LINES: show_lines,
        BTN_SEND_REPORTS: open_send_menu,
        BTN_RECEIVE_REPORTS: open_receive_menu,
        BTN_GUIDE: show_guide,
        BTN_SANDBOX: show_sandbox,
        BTN_SUPPORT: show_support,
        BTN_BACK: back_to_main,
        BTN_SEND_LIVE: show_send_live,
        BTN_SEND_ARCHIVE: show_send_archive,
        BTN_SEND_PACKS: show_send_packs,
        BTN_RECV_LATEST: show_receive_latest,
        BTN_RECV_LIVE: show_receive_live,
        BTN_RECV_ARCHIVE: show_receive_archive,
    }

    if text == BTN_API_KEY:
        return await setup_api_key(update, context)
    if text == BTN_SEND_BY_ID:
        return await prompt_message_id(update, context)
    if text == BTN_PACK_BY_ID:
        return await prompt_pack_id(update, context)

    handler = mapping.get(text)
    if handler:
        await handler(update, context)
    return None


def build_application() -> Application:
    init_db()

    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()

    conv_handler = ConversationHandler(
        entry_points=[
            CommandHandler("start", start),
            MessageHandler(filters.Regex(f"^{BTN_API_KEY}$"), setup_api_key),
            MessageHandler(filters.Regex(f"^{BTN_SEND_BY_ID}$"), prompt_message_id),
            MessageHandler(filters.Regex(f"^{BTN_PACK_BY_ID}$"), prompt_pack_id),
        ],
        states={
            WAITING_API_KEY: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_api_key),
            ],
            WAITING_MESSAGE_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_message_id),
            ],
            WAITING_PACK_ID: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_pack_id),
            ],
        },
        fallbacks=[
            CommandHandler("cancel", cancel),
            MessageHandler(filters.Regex(f"^{BTN_BACK}$"), back_to_main),
        ],
        allow_reentry=True,
    )

    app.add_handler(conv_handler)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, menu_handler))

    return app


def _ensure_event_loop() -> None:
    try:
        asyncio.get_event_loop()
    except RuntimeError:
        asyncio.set_event_loop(asyncio.new_event_loop())


def main() -> None:
    if not TELEGRAM_BOT_TOKEN:
        raise SystemExit("TELEGRAM_BOT_TOKEN is not set. Copy .env.example to .env")

    _ensure_event_loop()
    app = build_application()

    if BOT_MODE == "polling":
        logger.info("Bot starting in polling mode...")
        app.run_polling(allowed_updates=Update.ALL_TYPES)
        return

    if not WEBHOOK_URL:
        raise SystemExit(
            "WEBHOOK_URL is not set. On Render it is automatic (RENDER_EXTERNAL_URL). "
            "Or set WEBHOOK_URL=https://your-app.onrender.com"
        )

    full_webhook_url = f"{WEBHOOK_URL}/{WEBHOOK_PATH}"
    logger.info("Bot starting in webhook mode: %s", full_webhook_url)
    app.run_webhook(
        listen="0.0.0.0",
        port=PORT,
        url_path=WEBHOOK_PATH,
        webhook_url=full_webhook_url,
        allowed_updates=Update.ALL_TYPES,
    )


if __name__ == "__main__":
    main()
