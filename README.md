# Omnichannel CRM

A customer messaging platform that brings **WhatsApp** and **Facebook Messenger** conversations into one shared inbox. Incoming messages from both channels are normalized into a single customer / conversation / message model, so support teams can read and reply to every customer from one interface instead of switching between apps.

Built with Flask and PostgreSQL, with channel-specific adapters keeping provider details (WAHA for WhatsApp, Meta Graph API for Messenger) separate from the shared messaging logic.

![Omnichannel inbox](docs/screenshots/inbox.png)

## Features

- **Unified inbox** — WhatsApp and Messenger conversations side by side, with customer and conversation management in one place.
- **Two channel integrations**
  - WhatsApp through [WAHA](https://waha.devlike.pro/) (self-hosted WhatsApp HTTP API)
  - Facebook Messenger through the [Meta Graph API](https://developers.facebook.com/docs/messenger-platform/)
- **Shared message processing** — webhook events from both providers are normalized by channel adapters into one internal message format, with duplicate detection and persistence.
- **Rich media** — send and receive text, images, files, and voice notes. Uploads are MIME-validated with a 20 MB limit, and voice messages are converted with FFmpeg into channel-compatible formats.
- **Live-updating UI** — the chat interface polls for new conversations and messages, preserving playing audio while it refreshes.
- **Database migrations** — schema managed with Flask-Migrate / Alembic.

## Architecture

```mermaid
flowchart LR
    WA[WhatsApp] --> WAHA[WAHA container]
    FB[Facebook Messenger] --> META[Meta Graph API]
    WAHA -- webhook POST /webhook --> APP[Flask app]
    META -- webhook POST /messenger/webhook --> APP
    APP --> ADAPT[Channel adapters<br/>normalize events]
    ADAPT --> HANDLER[Shared message handler<br/>customers · conversations · dedupe]
    HANDLER --> DB[(PostgreSQL)]
    APP --> UI[Web inbox UI]
    UI -- send text / file / voice --> APP
    APP -- WAHA API / Graph API --> WAHA
    APP -- WAHA API / Graph API --> META
```

The key design decision is the adapter layer: each channel has its own adapter and webhook handler that translate provider payloads into a common internal message, while everything after that point — customer matching, conversation threading, duplicate detection, media handling, storage — is shared code. Adding a third channel means writing one adapter, not touching the core.

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python, Flask |
| Database / ORM | PostgreSQL 17, SQLAlchemy, Flask-SQLAlchemy |
| Migrations | Flask-Migrate, Alembic |
| WhatsApp | WAHA (Docker) |
| Messenger | Meta Graph API |
| Configuration | Pydantic Settings, python-dotenv |
| Media | FFmpeg (voice conversion) |
| Frontend | Server-rendered templates, vanilla JavaScript, CSS |
| Infrastructure | Docker Compose (PostgreSQL + WAHA) |

## Project Structure

```text
omnichannel/
├── run.py                  # Application entry point (port 5000)
├── docker/
│   ├── docker-compose.yml  # PostgreSQL + WAHA services
│   └── env/                # Example env files for Docker services
├── migrations/             # Alembic migrations
└── src/
    ├── main.py             # App factory, blueprint registration
    ├── helpers/config.py   # Typed settings loaded from src/.env
    ├── models/             # SQLAlchemy models and enums
    ├── routes/             # Inbox UI routes and webhook endpoints
    ├── webhooks/           # Provider webhook payload processing
    ├── services/
    │   ├── messaging/      # Shared handler, media service, channel adapters
    │   ├── waha_service.py
    │   └── messenger_service.py
    ├── templates/          # Inbox pages
    └── static/             # CSS, JavaScript, uploaded media
```

## Prerequisites

- Python 3.11+
- Docker and Docker Compose (for PostgreSQL and WAHA)
- FFmpeg on your `PATH` (voice-message conversion)
- A WhatsApp number to link through WAHA
- A Meta app with a Facebook Page, for Messenger (optional if you only run WhatsApp)

## Getting Started

### 1. Clone and install

```bash
git clone https://github.com/AhmedElsalhy/omnichannel.git
cd omnichannel

python -m venv .venv
source .venv/bin/activate        # Windows PowerShell: .venv\Scripts\Activate.ps1
pip install -r src/requirements.txt
```

### 2. Configure environment variables

```bash
cp src/.env.example src/.env
cp docker/env/.env.example.postgres docker/env/.env.postgres
cp docker/env/.env.example.waha docker/env/.env.waha
```

Then fill in the values described in [Environment Variables](#environment-variables) below. Never commit a filled `.env` file.

### 3. Start PostgreSQL and WAHA

```bash
docker compose -f docker/docker-compose.yml up -d
```

This starts PostgreSQL on `127.0.0.1:5433` and WAHA on `http://localhost:3000`. Open the WAHA dashboard, start a session, and scan the QR code with WhatsApp to link your number. WhatsApp login and downloaded media persist in Docker volumes.

### 4. Create the database schema

```bash
flask --app run db upgrade
```

### 5. Create your inbox user

```bash
flask --app run create-admin
```

### 6. Run the app

```bash
python run.py
```

Open [http://localhost:5000](http://localhost:5000) and sign in to use the inbox. Debug mode is off unless `FLASK_DEBUG=True` is set for local development.

### 7. Connect the webhooks

Webhooks need a publicly reachable HTTPS URL in production. For local development, expose port 5000 with a tunnel such as ngrok or Cloudflare Tunnel, then register:

| Channel | Webhook URL | Notes |
|---|---|---|
| WhatsApp (WAHA) | `https://<your-host>/webhook` | Set this as the webhook URL in your WAHA session configuration, subscribed to the `message.any` event (the plain `message` event does not deliver incoming chats to the app). |
| Messenger (Meta) | `https://<your-host>/messenger/webhook` | Set this in your Meta app's Messenger webhook settings, with the same verify token as `META_VERIFY_TOKEN`, and subscribe to message events for your Page. |

## Environment Variables

The app reads `src/.env` (see `src/.env.example`). The Docker services read their own files under `docker/env/`.

### Application and database

| Variable | Required | Description |
|---|---|---|
| `SECRET_KEY` | Yes | Flask secret key. Use a long random value. |
| `APP_HOST` / `APP_PORT` | No | Bind address and port. Default `127.0.0.1:5000`. |
| `FLASK_DEBUG` | No | Enables the Flask debugger. Default `False`; never enable in production. |
| `SESSION_COOKIE_SECURE` | No | Set to `True` when serving over HTTPS so the session cookie is HTTPS-only. |
| `DATABASE_URL` | Yes | PostgreSQL connection string, e.g. `postgresql+psycopg://user:password@localhost:5433/omnichannel`. Must match `docker/env/.env.postgres`. |

### WhatsApp (WAHA)

| Variable | Required | Description |
|---|---|---|
| `WAHA_BASE_URL` | No | WAHA API base URL. Defaults to `http://localhost:3000`. |
| `WAHA_API_KEY` | Yes | API key configured on your WAHA instance. Must match `docker/env/.env.waha`. |
| `WAHA_SESSION` | No | WAHA session name. Defaults to `default`; if WAHA generated a session name (for example `session_01...`), set this to that exact name or sending fails with HTTP 422. |
| `WAHA_NAMESPACE` | No | WAHA namespace. Defaults to `all`. |
| `WAHA_CHAT_ID` | No | Optional default chat ID for testing. |
| `WAHA_WEBHOOK_SECRET` | Recommended | Shared secret for verifying WAHA webhooks. When set, requests must carry a valid `X-Webhook-Hmac` (HMAC-SHA512) or `X-Webhook-Secret` header. Configure the same key as the webhook HMAC key in WAHA. |

The remaining `WAHA_*` and `WHATSAPP_*` variables in the example files (dashboard and Swagger credentials, engine, media storage, logging) configure the WAHA container itself. Set strong dashboard/Swagger passwords before exposing WAHA beyond localhost.

### Facebook Messenger (Meta)

| Variable | Required | Description |
|---|---|---|
| `META_PAGE_ACCESS_TOKEN` | Yes, for Messenger | Page access token from your Meta app. |
| `META_PAGE_ID` | No | Facebook Page ID. |
| `META_VERIFY_TOKEN` | Yes, for Messenger | Token you choose and enter in Meta's webhook verification settings. The app compares it in constant time before accepting the webhook. |
| `META_APP_SECRET` | Recommended | Your Meta app secret. When set, every Messenger webhook POST must carry a valid `X-Hub-Signature-256` signature. |

## How It Works

1. A customer messages your WhatsApp number or Facebook Page.
2. WAHA or Meta sends a webhook event to the app (`/webhook` or `/messenger/webhook`).
3. The channel adapter normalizes the payload into the shared internal message format, downloading and validating any media.
4. The shared handler matches or creates the customer and conversation, drops duplicates, and stores the message in PostgreSQL.
5. The inbox UI polls for updates and shows the new message in the unified conversation list.
6. For WhatsApp chats that arrive with a privacy LID instead of a phone number, the app resolves the number through WAHA's LIDs endpoint and backfills it on the customer record, so the inbox shows name and number together.
7. Replies sent from the inbox (text, file, or voice) are routed back through the correct channel adapter, with FFmpeg converting voice notes when a channel needs a different audio format.

## Security Notes

- Keep real credentials only in local `.env` files. The repository ships example files with empty values.
- The inbox requires sign-in. Create users with `flask --app run create-admin`; there is no public registration.
- Debug mode is off by default (`FLASK_DEBUG`). Use a production WSGI server behind HTTPS before deploying publicly, and set `SESSION_COOKIE_SECURE=True` there.
- Set `META_APP_SECRET` and `WAHA_WEBHOOK_SECRET` so inbound webhooks are signature-verified. Without them the app logs a warning and accepts unsigned events, which is only acceptable for local development.
- The WAHA dashboard and Swagger UI are disabled by default. If you enable them, set strong passwords first and never expose WAHA directly to the internet.
- Uploaded customer media is stored under `src/static/uploads/` and served only to signed-in users through `/media/...`. Treat that directory as private customer data: back it up, restrict access, and do not commit its contents (it is git-ignored).

## Author

**Ahmed Salem** — AI Engineer, Alexandria, Egypt
[GitHub](https://github.com/AhmedElsalhy)
