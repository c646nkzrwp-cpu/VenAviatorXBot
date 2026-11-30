import os
import sqlite3
from datetime import datetime, timezone
from flask import Flask, request, jsonify
import requests

BOT_TOKEN = os.environ.get("BOT_TOKEN", "").strip()
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "").strip()
PORT = int(os.environ.get("PORT", "10000"))
DB_PATH = os.environ.get("DB_PATH", "aviator_rounds.db")

app = Flask(__name__)
TELEGRAM_API = f"https://api.telegram.org/bot{BOT_TOKEN}" if BOT_TOKEN else None

def db():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("""CREATE TABLE IF NOT EXISTS rounds (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        chat_id INTEGER NOT NULL,
        multiplier REAL NOT NULL,
        created_at TEXT NOT NULL
    )""")
    return conn

def send_message(chat_id, text):
    if not TELEGRAM_API:
        app.logger.error("BOT_TOKEN environment variable is missing")
        return
    try:
        requests.post(
            f"{TELEGRAM_API}/sendMessage",
            json={"chat_id": chat_id, "text": text},
            timeout=15,
        )
    except requests.RequestException:
        app.logger.exception("Telegram sendMessage failed")

def save_round(chat_id, multiplier):
    with db() as conn:
        conn.execute(
            "INSERT INTO rounds(chat_id, multiplier, created_at) VALUES (?, ?, ?)",
            (chat_id, multiplier, datetime.now(timezone.utc).isoformat()),
        )

def get_rounds(chat_id, limit=100):
    with db() as conn:
        return conn.execute(
            "SELECT multiplier, created_at FROM rounds WHERE chat_id=? ORDER BY id DESC LIMIT ?",
            (chat_id, limit),
        ).fetchall()

def handle_message(message):
    chat = message.get("chat", {})
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()
    if not chat_id or not text:
        return

    command = text.split()[0].lower().split("@")[0]
    if command in ("/start", "/help"):
        send_message(
            chat_id,
            "Welcome to VenAviatorXBot!\\n\\n"
            "This bot records Aviator multipliers you enter and summarizes past entries. "
            "It cannot know or guarantee the next crash result.\\n\\n"
            "Commands:\\n"
            "/add 1.45 - record a multiplier\\n"
            "/stats - summary of your recorded rounds\\n"
            "/recent - show your latest 10 entries\\n"
            "/risk - reminder about risk\\n"
            "/undo - remove your latest entry\\n"
            "/help - show this help",
        )
    elif command == "/add":
        parts = text.split()
        if len(parts) != 2:
            send_message(chat_id, "Use this format: /add 1.45")
            return
        try:
            value = float(parts[1].lower().replace("x", ""))
            if value < 1.0 or value > 100000:
                raise ValueError
        except ValueError:
            send_message(chat_id, "Please enter a valid multiplier, for example: /add 1.45")
            return
        save_round(chat_id, value)
        send_message(chat_id, f"Saved: {value:.2f}x. Use /stats to review your recorded results.")
    elif command == "/stats":
        rows = get_rounds(chat_id, 10000)
        if not rows:
            send_message(chat_id, "No rounds recorded yet. Add one with /add 1.45")
            return
        values = [r[0] for r in rows]
        average = sum(values) / len(values)
        low = sum(v < 2 for v in values)
        high = sum(v >= 2 for v in values)
        send_message(
            chat_id,
            f"Your recorded sample: {len(values)} rounds\\n"
            f"Average: {average:.2f}x\\n"
            f"Below 2.00x: {low} ({low/len(values)*100:.1f}%)\\n"
            f"2.00x or above: {high} ({high/len(values)*100:.1f}%)\\n\\n"
            "These describe past entries only; they do not predict the next round.",
        )
    elif command == "/recent":
        rows = get_rounds(chat_id, 10)
        if not rows:
            send_message(chat_id, "No rounds recorded yet.")
            return
        lines = [f"{i}. {value:.2f}x" for i, (value, _) in enumerate(rows, 1)]
        send_message(chat_id, "Latest recorded rounds (newest first):\\n" + "\\n".join(lines))
    elif command == "/risk":
        send_message(
            chat_id,
            "Risk reminder: crash-game outcomes are uncertain. Past multipliers do not "
            "reliably predict future rounds. Set a loss limit, never chase losses, and "
            "only risk money you can afford to lose.",
        )
    elif command == "/undo":
        with db() as conn:
            cur = conn.execute(
                "DELETE FROM rounds WHERE id=(SELECT id FROM rounds WHERE chat_id=? ORDER BY id DESC LIMIT 1)",
                (chat_id,),
            )
            removed = cur.rowcount
        send_message(chat_id, "Your latest entry was removed." if removed else "There is no entry to remove.")
    else:
        send_message(chat_id, "I didn't recognize that command. Send /help to see the commands.")

@app.get("/")
def health():
    return jsonify({"status": "ok", "bot": "VenAviatorXBot"})

@app.post("/telegram-webhook")
def telegram_webhook():
    if WEBHOOK_SECRET:
        supplied = request.headers.get("X-Telegram-Bot-Api-Secret-Token", "")
        if supplied != WEBHOOK_SECRET:
            return "unauthorized", 401
    update = request.get_json(silent=True) or {}
    message = update.get("message") or update.get("edited_message")
    if message:
        handle_message(message)
    return "ok", 200

if __name__ == "__main__":
    if not BOT_TOKEN:
        app.logger.warning("BOT_TOKEN is not set. Add it as a private environment variable before using the bot.")
    app.run(host="0.0.0.0", port=PORT)
