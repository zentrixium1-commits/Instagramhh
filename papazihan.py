# ============================================
# TELEGRAM → INSTAGRAM AUTO POST BOT
# Aap Telegram par video/image bhejo — bot Instagram par post karega
# ============================================
# pip install python-telegram-bot instagrapi schedule
# ============================================

import os
import json
import asyncio
import schedule
import time
import threading
import logging
from datetime import datetime
from telegram import Update
from telegram.ext import Application, MessageHandler, CommandHandler, filters, ContextTypes
from instagrapi import Client

# ============================================
# ✅ APNI SETTINGS YAHAN BHARO
# ============================================
BOT_TOKEN = "8909565102:AAGSJA8PoOBYdg-recM5XN-6L054x0F_fBU"
ALLOWED_USER_ID = 7947009041          # @userinfobot se pata karo
INSTAGRAM_USERNAME = "zentrixpulse"
INSTAGRAM_PASSWORD = "zihan1233"
QUEUE_FILE = "insta_queue.json"
DEFAULT_CAPTION = """🔥 Aaj Ka Sach!

Aisa aur content dekhna hai? 👇
🔔 Follow karo aur notifications on karo!

#shorts #facts #hindi #viral #trending #reels #instagram"""
# ============================================

logging.basicConfig(level=logging.INFO)

# Instagram client
cl = Client()
ig_logged_in = False

def instagram_login():
    global ig_logged_in
    try:
        cl.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
        ig_logged_in = True
        print("✅ Instagram login successful!")
    except Exception as e:
        print(f"❌ Instagram login error: {e}")
        ig_logged_in = False

def load_queue():
    if os.path.exists(QUEUE_FILE):
        with open(QUEUE_FILE, "r") as f:
            return json.load(f)
    return {"pending": [], "posted": []}

def save_queue(q):
    with open(QUEUE_FILE, "w") as f:
        json.dump(q, f, indent=2)

app_ref = None

def post_to_instagram():
    global ig_logged_in
    q = load_queue()
    if not q["pending"]:
        print("⚠️ Queue khali hai!")
        return

    item = q["pending"].pop(0)
    path = item["path"]
    caption = item["caption"]
    media_type = item["type"]

    print(f"📤 Instagram par post ho rahi hai: {item['title']}")

    try:
        if not ig_logged_in:
            instagram_login()

        if media_type == "video":
            cl.clip_upload(path, caption)  # Reel upload
        else:
            cl.photo_upload(path, caption)  # Image upload

        q["posted"].append({
            "title": item["title"],
            "posted_at": datetime.now().strftime("%Y-%m-%d %H:%M")
        })
        save_queue(q)

        print(f"✅ Instagram par post ho gayi!")

        if app_ref:
            asyncio.run(notify_user(
                f"✅ *Instagram par post ho gayi!*\n\n"
                f"📌 {item['title']}\n"
                f"📦 Queue mein baaki: {len(q['pending'])} posts"
            ))

        if os.path.exists(path):
            os.remove(path)

    except Exception as e:
        print(f"❌ Post error: {e}")
        q["pending"].insert(0, item)
        save_queue(q)
        if app_ref:
            asyncio.run(notify_user(f"❌ Post mein error: {str(e)}"))

async def notify_user(message):
    try:
        await app_ref.bot.send_message(
            chat_id=ALLOWED_USER_ID,
            text=message,
            parse_mode="Markdown"
        )
    except Exception as e:
        print(f"Notify error: {e}")

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    q = load_queue()
    await update.message.reply_text(
        "📸 *Instagram Auto Post Bot*\n\n"
        f"📦 Queue mein: *{len(q['pending'])}* posts\n"
        f"✅ Post ho chuke: *{len(q['posted'])}*\n\n"
        "📤 *Kaise use karein:*\n"
        "• Video ya Photo bhejo → queue mein add hoga\n"
        "• Caption mein apna text likho\n"
        "• /queue — pending posts dekho\n"
        "• /postnow — abhi post karo\n"
        "• /status — posted content dekho",
        parse_mode="Markdown"
    )

async def handle_media(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return

    q = load_queue()
    num = len(q["pending"]) + len(q["posted"]) + 1

    await update.message.reply_text(f"📥 Media mil gayi! #{num} queue mein add ho rahi hai...")

    # Video ya Photo check
    if update.message.video or update.message.document:
        media = update.message.video or update.message.document
        media_type = "video"
        ext = ".mp4"
    elif update.message.photo:
        media = update.message.photo[-1]
        media_type = "photo"
        ext = ".jpg"
    else:
        await update.message.reply_text("❌ Video ya Photo bhejo.")
        return

    file = await context.bot.get_file(media.file_id)
    path = f"insta_{media_type}_{num}{ext}"
    await file.download_to_drive(path)

    caption = update.message.caption or DEFAULT_CAPTION
    title = caption.strip().split('\n')[0][:50]

    q["pending"].append({
        "num": num,
        "path": path,
        "title": title,
        "caption": caption,
        "type": media_type,
        "added_at": datetime.now().strftime("%Y-%m-%d %H:%M")
    })
    save_queue(q)

    await update.message.reply_text(
        f"✅ *Queue mein add ho gayi!*\n\n"
        f"📌 {title}\n"
        f"📦 Total pending: {len(q['pending'])} posts\n\n"
        f"⏰ Scheduled time par automatically post hogi!",
        parse_mode="Markdown"
    )

async def show_queue(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    q = load_queue()
    if not q["pending"]:
        await update.message.reply_text("📦 Queue khali hai!")
        return
    msg = "📦 *Pending Posts:*\n\n"
    for i, v in enumerate(q["pending"], 1):
        msg += f"{i}. {v['title']} ({v['type']})\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def post_now(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    await update.message.reply_text("🚀 Abhi post karta hoon...")
    await asyncio.to_thread(post_to_instagram)

async def show_status(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != ALLOWED_USER_ID:
        return
    q = load_queue()
    if not q["posted"]:
        await update.message.reply_text("❌ Abhi tak koi post nahi hui.")
        return
    msg = "✅ *Posted Content:*\n\n"
    for v in q["posted"][-10:]:
        msg += f"• {v['title']} — {v['posted_at']}\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

def run_scheduler():
    # Roz 2 baar post karega — subah aur shaam
    schedule.every().day.at("09:00").do(post_to_instagram)
    schedule.every().day.at("18:00").do(post_to_instagram)
    print("⏰ Scheduler ready — roz 9am aur 6pm post hogi")
    while True:
        schedule.run_pending()
        time.sleep(60)

def main():
    global app_ref
    print("🤖 Instagram Auto Post Bot start ho gaya!")

    instagram_login()

    app = Application.builder().token(BOT_TOKEN).build()
    app_ref = app

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("queue", show_queue))
    app.add_handler(CommandHandler("status", show_status))
    app.add_handler(CommandHandler("postnow", post_now))
    app.add_handler(MessageHandler(
        filters.VIDEO | filters.PHOTO | filters.Document.VIDEO, handle_media
    ))

    t = threading.Thread(target=run_scheduler, daemon=True)
    t.start()

    print("📱 Bot ready! Telegram par media bhejo.")
    app.run_polling()

if __name__ == "__main__":
    main()
