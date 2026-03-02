# telegram-transcriber

A Telegram user-account client that listens for incoming voice notes, forwards them to an n8n webhook for transcription, and replies to the original message with the transcribed text.

## How it works

1. Listens for incoming private voice messages using your Telegram account (MTProto via Telethon)
2. Downloads the audio in memory
3. POSTs it to an n8n webhook as multipart form data
4. Parses the transcription from the JSON response
5. Replies to the original voice note in the same chat

## Setup

**1. Install dependencies**

```bash
uv sync
```

**2. Configure environment**

Copy `.env.example` to `.env` and fill in all values:

```
API_ID=           # from https://my.telegram.org
API_HASH=         # from https://my.telegram.org
PHONE=            # your phone number, e.g. +1234567890
N8N_WEBHOOK_URL=        # your n8n webhook URL — must be HTTPS
# Optional — if both are set, a custom header {KEY: VALUE} is added to webhook requests:
N8N_AUTH_HEADER_KEY=
N8N_AUTH_HEADER_VALUE=
```

**3. Run**

```bash
uv run main.py
```

On first run you will be prompted for an OTP to authenticate. The session is persisted to `session.session` so subsequent runs start immediately.

## n8n webhook

The webhook receives a `POST` request with the following multipart form fields (plus the optional auth header if `N8N_AUTH_HEADER_KEY`/`N8N_AUTH_HEADER_VALUE` are set):

| Field | Description |
|---|---|
| `file` | Audio file bytes |
| `sender_id` | Telegram user ID of the sender |
| `sender_name` | First name or title of the sender |
| `chat_id` | Telegram chat ID |
| `message_id` | Telegram message ID |
| `date` | ISO 8601 timestamp of the message |
| `duration` | Duration of the voice note in seconds |

Expected response (JSON):

```json
[
  {
    "text": "transcribed text here",
    "usage": {
      "type": "duration",
      "seconds": 39
    }
  }
]
```

## Testing with curl

To simulate a request using a local `.ogg` file:

```bash
curl -X POST "https://your-n8n-webhook-url" \
  -F "file=@/path/to/file.ogg;type=audio/ogg;filename=voice_123.ogg" \
  -F "sender_id=12345" \
  -F "sender_name=John" \
  -F "chat_id=12345" \
  -F "message_id=123" \
  -F "date=2026-03-01T12:00:00+00:00" \
  -F "duration=5"
```

If you have `N8N_AUTH_HEADER_KEY`/`N8N_AUTH_HEADER_VALUE` configured, add the corresponding header:

```bash
  -H "your-key: your-value"
```
