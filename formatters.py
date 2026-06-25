from datetime import datetime

DELIVERY_STATES = {
    1: "رسیده به گوشی",
    2: "نرسیده به گوشی",
    3: "پردازش در مخابرات",
    4: "نرسیده به مخابرات",
    5: "رسیده به مخابرات",
    6: "خطا",
    7: "لیست سیاه",
}


def format_unix(ts: int | None) -> str:
    if not ts:
        return "—"
    try:
        return datetime.fromtimestamp(ts).strftime("%Y/%m/%d %H:%M")
    except (OSError, ValueError):
        return str(ts)


def format_mobile(mobile: int | str | None) -> str:
    if mobile is None:
        return "—"
    s = str(mobile)
    if len(s) == 10 and s.startswith("9"):
        return "0" + s
    return s


def truncate(text: str, max_len: int = 80) -> str:
    if not text:
        return "—"
    text = text.replace("\n", " ")
    if len(text) <= max_len:
        return text
    return text[:max_len - 3] + "..."


def format_send_item(item: dict, index: int | None = None) -> str:
    prefix = f"#{index} " if index is not None else ""
    delivery = item.get("deliveryState")
    delivery_text = DELIVERY_STATES.get(delivery, "نامشخص") if delivery else "—"

    lines = [
        f"{prefix}📨 شناسه: {item.get('messageId', '—')}",
        f"📱 موبایل: {format_mobile(item.get('mobile'))}",
        f"📝 متن: {truncate(item.get('messageText', ''))}",
        f"📅 زمان ارسال: {format_unix(item.get('sendDateTime'))}",
        f"📞 خط: {item.get('lineNumber', '—')}",
        f"💰 هزینه: {item.get('cost', '—')}",
        f"📬 وضعیت: {delivery_text}",
        f"🕐 زمان دلیوری: {format_unix(item.get('deliveryDateTime'))}",
    ]
    return "\n".join(lines)


def format_send_list(items: list, title: str) -> str:
    if not items:
        return f"{title}\n\n📭 موردی یافت نشد."

    parts = [title, ""]
    for i, item in enumerate(items, 1):
        parts.append(format_send_item(item, i))
        parts.append("")
    return "\n".join(parts).strip()


def format_pack_list(items: list) -> str:
    if not items:
        return "📭 مجموعه ارسالی یافت نشد."

    parts = ["📦 مجموعه‌های ارسال روز:", ""]
    for i, item in enumerate(items, 1):
        parts.append(
            f"#{i}\n"
            f"🔑 شناسه: {item.get('packId', '—')}\n"
            f"👥 مخاطبان: {item.get('recipientCount', '—')}\n"
            f"📅 زمان: {format_unix(item.get('creationDateTime'))}"
        )
        parts.append("")
    return "\n".join(parts).strip()


def format_receive_item(item: dict, index: int | None = None) -> str:
    prefix = f"#{index} " if index is not None else ""
    lines = [
        f"{prefix}📱 از: {format_mobile(item.get('mobile'))}",
        f"📝 متن: {truncate(item.get('messageText', ''))}",
        f"📞 خط: {item.get('number', '—')}",
        f"📅 زمان: {format_unix(item.get('receivedDateTime'))}",
    ]
    if item.get("receiveReturnId"):
        lines.append(f"🔑 شناسه: {item.get('receiveReturnId')}")
    return "\n".join(lines)


def format_receive_list(items: list, title: str) -> str:
    if not items:
        return f"{title}\n\n📭 موردی یافت نشد."

    parts = [title, ""]
    for i, item in enumerate(items, 1):
        parts.append(format_receive_item(item, i))
        parts.append("")
    return "\n".join(parts).strip()


def split_message(text: str, max_len: int = 4000) -> list[str]:
    if len(text) <= max_len:
        return [text]

    chunks: list[str] = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break
        split_at = text.rfind("\n", 0, max_len)
        if split_at < max_len // 2:
            split_at = max_len
        chunks.append(text[:split_at])
        text = text[split_at:].lstrip("\n")
    return chunks
