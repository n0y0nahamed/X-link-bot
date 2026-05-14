import logging
import re
import sqlite3
import os

from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes,
)

# ── Logging ────────────────────────────────────────────────────────────────
logging.basicConfig(
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    level=logging.INFO,
)

logger = logging.getLogger(__name__)

# ── Database ───────────────────────────────────────────────────────────────
DB_FILE = "users.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id TEXT PRIMARY KEY,
            username TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()


def set_username_db(user_id: str, username: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT OR REPLACE INTO users (user_id, username)
        VALUES (?, ?)
    """, (user_id, username))

    conn.commit()
    conn.close()


def get_username_db(user_id: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT username FROM users WHERE user_id = ?
    """, (user_id,))

    row = cursor.fetchone()
    conn.close()

    return row[0] if row else None


def delete_username_db(user_id: str):
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    cursor.execute("""
        DELETE FROM users WHERE user_id = ?
    """, (user_id,))

    conn.commit()
    conn.close()


# ── Regex ──────────────────────────────────────────────────────────────────
X_LINK_RE = re.compile(
    r"https?://(?:www\.)?x\.com/i/status/(\d+)",
    re.IGNORECASE,
)


def convert_links(text: str, username: str) -> str:
    return X_LINK_RE.sub(
        lambda m: f"https://x.com/{username}/status/{m.group(1)}",
        text,
    )


# ── Commands ───────────────────────────────────────────────────────────────
async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Welcome to X Link Converter Bot!\n\n"
        "Commands:\n"
        "/setusername <username>\n"
        "/deleteusername\n"
        "/myusername\n\n"
        "Send any x.com/i/status link after setting username."
    )


async def set_username(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)

    if not ctx.args:
        await update.message.reply_text(
            "Usage:\n/setusername YourXUsername"
        )
        return

    username = ctx.args[0].lstrip("@").strip()

    if not re.fullmatch(r"[A-Za-z0-9_]{1,15}", username):
        await update.message.reply_text(
            "Invalid username!"
        )
        return

    set_username_db(user_id, username)

    await update.message.reply_text(
        f"✅ Username saved: @{username}"
    )


async def delete_username(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)

    username = get_username_db(user_id)

    if not username:
        await update.message.reply_text(
            "No username saved."
        )
        return

    delete_username_db(user_id)

    await update.message.reply_text(
        f"🗑 Deleted username: @{username}"
    )


async def my_username(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    user_id = str(update.effective_user.id)

    username = get_username_db(user_id)

    if not username:
        await update.message.reply_text(
            "No username set.\nUse /setusername"
        )
        return

    await update.message.reply_text(
        f"👤 Current username: @{username}"
    )


# ── Message Handler ────────────────────────────────────────────────────────
async def handle_message(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    message = update.message

    if not message or not message.text:
        return

    text = message.text

    if not X_LINK_RE.search(text):
        return

    user_id = str(update.effective_user.id)

    username = get_username_db(user_id)

    if not username:
        await message.reply_text(
            "Set username first:\n/setusername YourXUsername"
        )
        return

    converted = convert_links(text, username)

    await message.reply_text(
        f"🔗 Converted Link:\n\n{converted}",
        disable_web_page_preview=True,
    )


# ── Main ───────────────────────────────────────────────────────────────────
def main():
    BOT_TOKEN = os.environ.get("BOT_TOKEN")

    if not BOT_TOKEN:
        print("BOT_TOKEN missing!")
        return

    init_db()

    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("setusername", set_username))
    app.add_handler(CommandHandler("deleteusername", delete_username))
    app.add_handler(CommandHandler("myusername", my_username))

    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            handle_message,
        )
    )

    logger.info("Bot is running...")

    app.run_polling()


if __name__ == "__main__":
    main()
