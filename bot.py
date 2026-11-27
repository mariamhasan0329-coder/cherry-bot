import logging
import os
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)

# أرقام الأدمنز (يتم إضافة باقي الأدمنز هنا لاحقاً)
ADMIN_IDS: set[int] = {
    5031693637,  # رقم حسابكِ
}

START_MESSAGE = (
    "مرحبًا وحُبًا بَوردَتِنا، حللتِ أهلًا بين الثنايا وأنرتِ أرجائنا..\n"
    "نُذكركِ أنّنا نفخرُ بكِ وبجهودكِ وجميع خُطواتك. 💕"
)

RECEIVED_MESSAGE = "تم استلام رسالتك 🍒"

REPLY_SENT_MESSAGE = "تم إرسال ردكِ للمستخدمة ✅"
REPLY_FAILED_MESSAGE = (
    "مش عارف أحدد صاحبة الرسالة؛ اعملي <b>Reply</b> مباشرة على رسالة واردة "
    "تحتوي على المعرّف الرقمي."
)


def format_user_badge(update: Update) -> str:
    """بطاقة تعريف مختصرة للأدمنز."""
    user = update.effective_user
    if not user:
        return "مستخدمة غير معروفة"

    full_name = user.full_name or "بدون اسم"
    username = f"@{user.username}" if user.username else "لا يوجد معرف"
    return (
        f"🍒 <b>تمام / إنجاز جديد</b>\n"
        f"• <b>الاسم:</b> {full_name}\n"
        f"• <b>المعرف:</b> {username}\n"
        f"• <b>المعرّف الرقمي:</b> <code>{user.id}</code>"
    )


def extract_target_user_id(reply_msg) -> int | None:
    """استخراج رقم المستخدمة من الرسالة التي تم عمل Reply عليها."""
    if not reply_msg:
        return None

    source_text = reply_msg.text or reply_msg.caption or ""
    for line in source_text.splitlines():
        if "المعرّف الرقمي:" in line:
            digits = "".join(ch for ch in line if ch.isdigit())
            if digits:
                return int(digits)

    return None


async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """الرد على أمر /start."""
    if not update.message or not update.effective_user:
        return

    if update.effective_user.id in ADMIN_IDS:
        await update.message.reply_text(
            "أهلاً بكِ في لوحة المتابعة 🍒\n"
            "ستصلكِ رسائل البنات هنا، وللرد اعملي <b>Reply</b> مباشرة على الرسالة.",
            parse_mode=ParseMode.HTML,
        )
        return

    await update.message.reply_text(START_MESSAGE)


async def handle_admin_reply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """إرسال رد الأدمن للمستخدمة عند عمل Reply على رسالة البوت."""
    message = update.message
    if not message or not message.reply_to_message:
        return

    target_user_id = extract_target_user_id(message.reply_to_message)
    if not target_user_id:
        await message.reply_text(REPLY_FAILED_MESSAGE, parse_mode=ParseMode.HTML)
        return

    header = "🍒 <b>رد المتابعة:</b>\n\n"

    try:
        if message.text:
            await context.bot.send_message(
                chat_id=target_user_id,
                text=f"{header}{message.text}",
                parse_mode=ParseMode.HTML,
            )
        elif message.photo:
            caption = f"{header}{message.caption}" if message.caption else header.strip()
            await context.bot.send_photo(
                chat_id=target_user_id,
                photo=message.photo[-1].file_id,
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
        elif message.document:
            caption = f"{header}{message.caption}" if message.caption else header.strip()
            await context.bot.send_document(
                chat_id=target_user_id,
                document=message.document.file_id,
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
        elif message.voice:
            await context.bot.send_voice(
                chat_id=target_user_id,
                voice=message.voice.file_id,
                caption=header.strip(),
                parse_mode=ParseMode.HTML,
            )
        else:
            await message.reply_text(
                "يدعم الرد النصوص والصور والملفات والرسائل الصوتية فقط."
            )
            return

        await message.reply_text(REPLY_SENT_MESSAGE)
    except Exception as exc:
        logger.error("فشل إرسال الرد إلى %s: %s", target_user_id, exc)
        await message.reply_text("تعذر إرسال الرد للمستخدمة.")


async def handle_user_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """استقبال رسائل البنات وتوجيهها لجميع الأدمنز."""
    message = update.message
    user = update.effective_user
    if not message or not user:
        return

    if user.id in ADMIN_IDS:
        await message.reply_text(
            "للرد على رسالة، اعملي <b>Reply</b> مباشرة على الرسالة الموجهة.",
            parse_mode=ParseMode.HTML,
        )
        return

    badge_text = format_user_badge(update)

    for admin_id in ADMIN_IDS:
        try:
            await context.bot.send_message(
                chat_id=admin_id,
                text=badge_text,
                parse_mode=ParseMode.HTML,
            )
            await context.bot.copy_message(
                chat_id=admin_id,
                from_chat_id=message.chat_id,
                message_id=message.message_id,
            )
        except Exception as exc:
            logger.warning("تعذر إرسال الرسالة للأدمن %s: %s", admin_id, exc)

    await message.reply_text(RECEIVED_MESSAGE)


def main() -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise ValueError("يرجى ضبط متغير البيئة BOT_TOKEN قبل تشغيل البوت.")

    app = Application.builder().token(token).build()

    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(
        MessageHandler(
            filters.ChatType.PRIVATE & filters.User(user_id=list(ADMIN_IDS)) & filters.REPLY,
            handle_admin_reply,
        )
    )
    app.add_handler(
        MessageHandler(
            filters.ChatType.PRIVATE & ~filters.COMMAND,
            handle_user_message,
        )
    )

    logger.info("تشغيل البوت بنجاح...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
