# Omnichannel CRM

A Flask-based customer messaging platform that brings WhatsApp and Facebook Messenger conversations into one application. The project is structured around channel-specific integrations and shared messaging workflows, helping keep common message handling separate from provider-specific behavior.

## Features

- Unified customer and conversation management
- WhatsApp integration through [WAHA](https://waha.devlike.pro/)
- Facebook Messenger integration through the Meta Graph API
- Webhook endpoints for receiving platform events
- Shared message-processing services with channel-specific adapters
- Real-time communication using Flask-SocketIO
- Message and media handling for text, images, audio, and other supported attachments
- Media validation and upload-size handling
- Voice-message format conversion with FFmpeg
- Database migrations with Flask-Migrate and Alembic

## Technology Stack

- **Backend:** Python, Flask
- **Real-time:** Flask-SocketIO
- **Database and ORM:** PostgreSQL, SQLAlchemy, Flask-SQLAlchemy
- **Migrations:** Flask-Migrate, Alembic
- **Messaging integrations:** WAHA, Meta Graph API
- **Configuration:** Pydantic Settings, python-dotenv
- **Media processing:** FFmpeg

## Architecture

The application separates its main responsibilities into Flask blueprints, data models, and messaging services.

- **Routes and webhooks** handle application requests and incoming provider events.
- **Channel integrations** communicate with WhatsApp and Messenger APIs.
- **Shared messaging services** centralize message processing and media operations.
- **Database models** represent users, customers, conversations, and messages.

This structure allows channel-specific integration code to coexist with reusable application logic.

## Configuration

The example environment file is located at `src/.env.example`.

Create a local environment file:

```bash
cp src/.env.example src/.env
```

Configure the required values for:

- Flask application secret
- PostgreSQL connection string
- Meta Page access token, Page ID, and webhook verification token
- WAHA API key, base URL, and session settings

Do not commit real credentials or populated environment files.

## Run Locally

Create and activate a Python virtual environment, then install the dependencies:

```bash
python -m venv .venv

# Linux / macOS
source .venv/bin/activate

# Windows PowerShell
.venv\Scripts\Activate.ps1

pip install -r src/requirements.txt
```

After configuring `src/.env` and ensuring the required PostgreSQL and messaging integrations are available, start the Flask application from the repository root:

```bash
python run.py
```

The development server runs on:

```
http://localhost:5000
```

## Integrations

- **WhatsApp:** The application communicates with a WAHA instance. Configure its base URL, API key, and session in the environment.
- **Facebook Messenger:** Configure a Meta app/page and provide the page access token and webhook verification settings. Set the webhook URL in the Meta developer configuration to the route exposed by the application.

## Author

**Ahmed Salem** — [GitHub](https://github.com/AhmedElsalhy)
