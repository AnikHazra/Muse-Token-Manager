import json
import os
import urllib.request
from http.server import BaseHTTPRequestHandler

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
WEBHOOK_SECRET = os.environ.get("WEBHOOK_SECRET", "")

def telegram(method, payload):
    if not BOT_TOKEN:
        return
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{BOT_TOKEN}/{method}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=10) as response:
        response.read()

def send_message(chat_id, text, reply_markup=None):
    payload = {"chat_id": chat_id, "text": text}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    telegram("sendMessage", payload)

def menu():
    return {
        "keyboard": [
            [{"text": "🎁 Daily Reward"}, {"text": "🎟️ Redeem Code"}],
            [{"text": "📜 Claim History"}, {"text": "ℹ️ Help"}],
        ],
        "resize_keyboard": True,
    }

class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(b'{"ok":true,"service":"Muse Token Manager"}')

    def do_POST(self):
        expected = WEBHOOK_SECRET
        received = self.headers.get("x-telegram-bot-api-secret-token", "")
        if not expected or received != expected:
            self.send_response(401)
            self.end_headers()
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
            update = json.loads(self.rfile.read(length) or b"{}")
            message = update.get("message") or update.get("edited_message") or {}
            chat = message.get("chat") or {}
            chat_id = chat.get("id")
            text = (message.get("text") or "").strip()

            if chat_id and text:
                if text == "/start":
                    send_message(
                        chat_id,
                        "✨ Welcome to Muse Token Manager!\n\nChoose an option below.\n\nNote: Muse's official redemption service is not connected yet. I will never show a fake success or claim tokens were credited without confirmation from Muse.",
                        menu(),
                    )
                elif text in ("🎁 Daily Reward", "🎟️ Redeem Code"):
                    send_message(
                        chat_id,
                        "🔒 Actual token redemption is not enabled yet. Muse's official redemption API or an authorized integration is required. This bot will not claim a reward was added until Muse confirms it.",
                        menu(),
                    )
                elif text == "📜 Claim History":
                    send_message(chat_id, "No verified claims yet.", menu())
                elif text == "ℹ️ Help":
                    send_message(
                        chat_id,
                        "Send /start to open the menu.\n\nFor real token credit, the official Muse redemption method must be confirmed and integrated. Never share your Muse password or login code here.",
                        menu(),
                    )
                else:
                    send_message(
                        chat_id,
                        "I received your message, but code redemption is not active until Muse's official verification method is integrated. No tokens have been claimed.",
                        menu(),
                    )

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')
        except Exception:
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok":true}')

    def log_message(self, format, *args):
        return
