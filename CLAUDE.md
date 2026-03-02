# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Package Manager

This project uses `uv`. Use `uv` for all dependency and environment management — do not use `pip` directly.

```bash
uv sync          # install dependencies
uv run main.py   # run the app
uv add <pkg>     # add a dependency
```

## Runtime

Python 3.14 (pinned in `.python-version`). The virtual environment is at `.venv/`.

## Configuration

Credentials are loaded from a `.env` file (copy `.env.example` to get started):

```
API_ID=           # from https://my.telegram.org
API_HASH=
PHONE=            # e.g. +1234567890
N8N_WEBHOOK_URL=        # n8n webhook endpoint — must be HTTPS
# Optional — if both are set, adds {KEY: VALUE} as a request header:
N8N_AUTH_HEADER_KEY=
N8N_AUTH_HEADER_VALUE=
```

`API_ID`, `API_HASH`, `PHONE`, and `N8N_WEBHOOK_URL` are required. The script exits immediately with an error listing any missing ones, and also exits if `N8N_WEBHOOK_URL` does not start with `https://`.

`.env`, `*.session`, and `*.session-journal` are gitignored.

## Project Overview

A Telegram user-account client built with [Telethon](https://codeberg.org/Lonami/Telethon) (MTProto). `main.py` starts an async client, authenticates via phone + OTP (interactive on first run), and persists the session to `session.session`.

Two event handlers run concurrently:
- `handle_new_message` — logs all incoming messages to the terminal
- `handle_voice_message` — fires on incoming private voice notes; downloads the audio in memory, POSTs it as multipart form data to the n8n webhook, and replies to the original voice message with the transcribed text

### Webhook request format

`POST N8N_WEBHOOK_URL` (HTTPS enforced at startup) with optional auth header and multipart fields:

| Field | Value |
|---|---|
| `file` | audio bytes (filename `voice_<id>.<ext>`, correct MIME type) |
| `sender_id` | Telegram user ID |
| `sender_name` | sender's first name or title |
| `chat_id` | Telegram chat ID |
| `message_id` | Telegram message ID |
| `date` | ISO 8601 timestamp |
| `duration` | duration in seconds |

Expected response: JSON array where `[0].text` contains the transcription.

Entry point: `main()` in `main.py` — run with `uv run main.py`.
