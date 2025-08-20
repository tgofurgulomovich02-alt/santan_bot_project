import os
import asyncio
import pytz
from datetime import time
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters
)
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

# --- Configuration ---
BOT_TOKEN = os.getenv("BOT_TOKEN", "7250606643:AAHFnAzFsT8WYrXb5GrcFVW_bDI147FcD4o")
CLIENT_GROUP_ID = int(os.getenv("CLIENT_GROUP_ID", "-1002822741446"))
WORKER_GROUP_ID = int(os.getenv("WORKER_GROUP_ID", "-1002496303369"))
GROUP_IDS = [CLIENT_GROUP_ID, WORKER_GROUP_ID]

# --- Globals ---
order_data = {}
MORNING_TEXT = "Assalomu aleykum! Santan jamoasi xizmatingizda! Kuningiz hayrli va barakali o‘tsin!"
EVENING_TEXT = "Santan jamoasi siz bilan 24/7 birga! Bizni tanlaganingiz uchun minnatdormiz!"

# --- Order Handling ---
async def handle_client_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_chat.id != CLIENT_GROUP_ID:
        return

    user = update.effective_user
    message = update.message.text
    msg_id = update.message.message_id

    order_data[msg_id] = {
        "user_id": user.id,
        "username": user.username or user.full_name,
        "message": message
    }

    keyboard = [
        [InlineKeyboardButton("✅ Ha", callback_data=f"confirm_{msg_id}")],
        [InlineKeyboardButton("❌ Yo‘q", callback_data="cancel")]
    ]

    await update.message.reply_text(
        f"Buyurtmangiz:

{message}

Buyurtma berishni xohlaysizmi?",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def handle_client_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data.startswith("confirm_"):
        msg_id = int(query.data.split("_")[1])
        order = order_data.get(msg_id)

        if not order:
            await query.edit_message_text("Xatolik: buyurtma topilmadi.")
            return

        keyboard = [[InlineKeyboardButton("✅ Ha", callback_data=f"approve_{msg_id}")]]
        await context.bot.send_message(
            chat_id=WORKER_GROUP_ID,
            text=f"🛒 *Yangi buyurtma!*

👤 Mijoz: @{order['username']}
📝 Buyurtma:
{order['message']}",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode="Markdown"
        )
        await query.edit_message_text("Buyurtmangiz qabul qilindi. Iltimos kuting...")

    elif query.data == "cancel":
        await query.edit_message_text("Buyurtma bekor qilindi.")

async def handle_worker_reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()

    if query.data.startswith("approve_"):
        msg_id = int(query.data.split("_")[1])
        order = order_data.get(msg_id)

        if not order:
            await query.edit_message_text("Buyurtma topilmadi.")
            return

        await context.bot.send_message(
            chat_id=CLIENT_GROUP_ID,
            text=f"@{order['username']}, buyurtmangiz *jarayonda*! 🛠️
Tez orada siz bilan bog‘lanamiz.",
            parse_mode="Markdown"
        )
        await query.edit_message_text("✅ Buyurtma 'jarayonda' deb belgilandi.")

# --- Scheduled Messages ---
async def send_message_to_groups(bot, text):
    for group_id in GROUP_IDS:
        try:
            await bot.send_message(chat_id=group_id, text=text)
        except Exception as e:
            print(f"Error sending to {group_id}: {e}")

async def morning_job(context: ContextTypes.DEFAULT_TYPE):
    await send_message_to_groups(context.bot, MORNING_TEXT)

async def evening_job(context: ContextTypes.DEFAULT_TYPE):
    await send_message_to_groups(context.bot, EVENING_TEXT)

# --- Main ---
async def main():
    app = ApplicationBuilder().token(BOT_TOKEN).build()

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_client_message))
    app.add_handler(CallbackQueryHandler(handle_client_reply, pattern="^confirm_"))
    app.add_handler(CallbackQueryHandler(handle_client_reply, pattern="^cancel$"))
    app.add_handler(CallbackQueryHandler(handle_worker_reply, pattern="^approve_"))

    scheduler = AsyncIOScheduler(timezone=pytz.timezone("Asia/Tashkent"))
    scheduler.add_job(morning_job, CronTrigger(hour=9, minute=0), args=[app])
    scheduler.add_job(evening_job, CronTrigger(hour=18, minute=0), args=[app])
    scheduler.start()

    print("✅ Santan bot is running 24/7...")
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await app.updater.idle()

if __name__ == "__main__":
    asyncio.run(main())
