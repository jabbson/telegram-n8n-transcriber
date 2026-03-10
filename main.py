import asyncio
import os
import sqlite3
import sys

import aiohttp
from dotenv import load_dotenv
from telethon import TelegramClient, events

load_dotenv()

_required = ["API_ID", "API_HASH", "PHONE", "N8N_WEBHOOK_URL"]
_missing = [k for k in _required if not os.environ.get(k)]
if _missing:
    print(f"Missing required environment variables: {', '.join(_missing)}")
    sys.exit(1)

API_ID = int(os.environ["API_ID"])
API_HASH = os.environ["API_HASH"]
PHONE = os.environ["PHONE"]
N8N_WEBHOOK_URL = os.environ["N8N_WEBHOOK_URL"]
if not N8N_WEBHOOK_URL.startswith("https://"):
    print("N8N_WEBHOOK_URL must use HTTPS")
    sys.exit(1)

_auth_key = os.environ.get("N8N_AUTH_HEADER_KEY")
_auth_value = os.environ.get("N8N_AUTH_HEADER_VALUE")
N8N_AUTH_HEADERS = {_auth_key: _auth_value} if _auth_key and _auth_value else {}


async def main():
    async with TelegramClient("session", API_ID, API_HASH) as client:
        await client.start(phone=PHONE)
        me = await client.get_me()
        print(f"Logged in as {me.first_name} (@{me.username})")
        print("Waiting for messages... (Ctrl+C to quit)")

        @client.on(events.NewMessage(incoming=True, func=lambda e: e.is_private))
        async def handle_new_message(event):
            sender = await event.get_sender()
            name = getattr(sender, "first_name", None) or getattr(
                sender, "title", "Unknown"
            )
            print(f"New message from {name}: {event.message.text}")

        @client.on(
            events.NewMessage(
                incoming=True, func=lambda e: e.is_private and bool(e.message.voice)
            )
        )
        async def handle_voice_message(event):
            msg = event.message
            sender = await event.get_sender()

            if sender is None:
                print("Voice note from unknown/deleted sender, skipping.")
                return

            name = getattr(sender, "first_name", None) or getattr(
                sender, "title", "Unknown"
            )
            print(f"Voice note from {name}, downloading...")

            audio_bytes = await client.download_media(msg, bytes)

            if audio_bytes is None:
                print(f"Failed to download voice note from {name}, skipping.")
                return

            mime = msg.file.mime_type if msg.file else "audio/ogg"
            ext = mime.split("/")[-1].split(";")[0]
            filename = f"voice_{msg.id}.{ext}"

            form = aiohttp.FormData()
            form.add_field("file", audio_bytes, filename=filename, content_type=mime)
            form.add_field("sender_id", str(sender.id))
            form.add_field("sender_name", name)
            form.add_field("chat_id", str(event.chat_id))
            form.add_field("message_id", str(msg.id))
            form.add_field("date", msg.date.isoformat())
            form.add_field("duration", str(msg.file.duration if msg.file else ""))

            try:
                async with aiohttp.ClientSession() as session:
                    async with session.post(
                        N8N_WEBHOOK_URL, data=form, headers=N8N_AUTH_HEADERS
                    ) as resp:
                        if resp.status >= 300:
                            print(
                                f"n8n webhook error {resp.status}: {await resp.text()}"
                            )
                            return
                        try:
                            data = await resp.json()
                            transcription = data[0]["text"]
                        except (
                            aiohttp.ContentTypeError,
                            IndexError,
                            KeyError,
                            TypeError,
                        ) as e:
                            print(f"Unexpected response from n8n: {e}")
                            return
            except aiohttp.ClientError as e:
                print(f"Failed to reach n8n webhook: {e}")
                return

            print(f"Transcription received: {transcription}")
            await client.send_message(
                event.chat_id, f'{name} said:\n"{transcription}"', reply_to=msg.id
            )

        try:
            await client.run_until_disconnected()
        except (KeyboardInterrupt, asyncio.CancelledError, sqlite3.OperationalError):
            print("\nShutting down...")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, asyncio.CancelledError):
        pass
