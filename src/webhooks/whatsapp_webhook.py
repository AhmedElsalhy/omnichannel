
from flask import current_app

from src.services.messaging.adapters import AdapterRegistry
from src.services.messaging.message_handler import MessageHandler


def process_whatsapp_message(event):
    """Filter and dispatch WhatsApp webhook messages."""

    if event.get("event") != "message.any":
        return {"received": True, "ignored": True}

    payload = event.get("payload") or {}

    if not isinstance(payload, dict):
        return {"received": True, "ignored": "invalid_payload"}

    raw_data = payload.get("_data") or {}

    if not isinstance(raw_data, dict):
        raw_data = {}

    message_id = payload.get("id")

    if not isinstance(message_id, str) or not message_id:
        return {"received": True, "ignored": "missing_message_id"}

    from_me = bool(payload.get("fromMe", False))

    chat_id = payload.get("to") if from_me else payload.get("from")

    if not isinstance(chat_id, str) or not chat_id:
        return {"received": True, "ignored": "missing_chat_id"}

    chat_id_lower = chat_id.lower()

    # Ignore WhatsApp status updates.
    if (
        payload.get("isStatus") is True
        or raw_data.get("isStatus") is True
        or "status@broadcast" in chat_id_lower
        or chat_id_lower.endswith("@broadcast")
    ):
        return {"received": True, "ignored": "status"}

    # Ignore group conversations.
    if chat_id_lower.endswith("@g.us"):
        return {"received": True, "ignored": "group"}

    # Ignore WhatsApp channels.
    if chat_id_lower.endswith("@newsletter"):
        return {"received": True, "ignored": "channel"}

    # Accept individual WhatsApp chats only.
    allowed_suffixes = ("@c.us", "@lid", "@s.whatsapp.net")

    if not chat_id_lower.endswith(allowed_suffixes):
        return {"received": True, "ignored": "not_individual_chat"}

    # Ignore messages sent to the same account.
    if from_me and payload.get("from") == payload.get("to"):
        return {"received": True, "ignored": "self_chat"}

    try:
        adapter = AdapterRegistry.get_adapter("whatsapp")
        normalized_message = adapter.normalize_incoming_message(payload)

        MessageHandler.process(normalized_message)

        return {"received": True, "saved": True}

    except Exception:
        current_app.logger.exception(
            "Failed to process WhatsApp webhook message %s",
            message_id,
        )
        raise
