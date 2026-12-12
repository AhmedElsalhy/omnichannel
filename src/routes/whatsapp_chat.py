
import json
from datetime import datetime, timezone
from pathlib import Path

from flask import Blueprint, request, jsonify, current_app

from src.webhooks.whatsapp_webhook import process_whatsapp_message


whatsapp_chat_bp = Blueprint("whatsapp_chat", __name__)


@whatsapp_chat_bp.post("/webhook")
def whatsapp_webhook():
    """Receives WhatsApp webhook events and logs their structure."""

    event = request.get_json(silent=True) or {}

    try:
        # Log webhook events for media debugging.
        if event.get("event") == "message.any":
            log_dir = Path(current_app.root_path) / "logs"
            log_dir.mkdir(parents=True, exist_ok=True)

            log_file = log_dir / "whatsapp_webhooks.jsonl"

            log_entry = {
                "received_at": datetime.now(timezone.utc).isoformat(),
                "event": event
            }

            with log_file.open("a", encoding="utf-8") as file:
                file.write(
                    json.dumps(log_entry, ensure_ascii=False, default=str)
                    + "\n"
                )

        result = process_whatsapp_message(event)
        return jsonify(result), 200

    except Exception:
        current_app.logger.exception(
            "WhatsApp webhook route failed"
        )

        return jsonify({
            "received": False,
            "error": "Failed to process WhatsApp webhook"
        }), 500
