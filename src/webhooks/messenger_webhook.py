
from flask import current_app

from src.services.messaging.adapters import AdapterRegistry
from src.services.messaging.message_handler import MessageHandler


def process_messenger_message(event):
    """Filter and dispatch incoming Messenger webhook events."""

    if not isinstance(event, dict) or event.get("object") != "page":
        return {
            "received": True,
            "ignored": "not_page_event",
        }

    saved_count = 0
    ignored_count = 0

    try:
        adapter = AdapterRegistry.get_adapter("messenger")

        supported_attachment_types = {
            "image",
            "video",
            "audio",
            "file",
        }

        for entry in event.get("entry", []):
            for item in entry.get("messaging", []):
                if not isinstance(item, dict):
                    ignored_count += 1
                    continue

                message_data = item.get("message") or {}

                # Ignore delivery receipts, read events, and other
                # events that do not contain a message.
                if not message_data:
                    ignored_count += 1
                    continue

                # Ignore messages sent by the Page itself.
                if message_data.get("is_echo") is True:
                    ignored_count += 1
                    continue

                sender = item.get("sender") or {}
                message_id = message_data.get("mid")

                if not sender.get("id") or not message_id:
                    ignored_count += 1
                    continue

                text = message_data.get("text")

                has_text = (
                    isinstance(text, str)
                    and bool(text.strip())
                )

                attachments = message_data.get("attachments") or []

                has_supported_attachment = False

                if isinstance(attachments, list):
                    for attachment in attachments:
                        if not isinstance(attachment, dict):
                            continue

                        attachment_type = attachment.get("type")
                        payload = attachment.get("payload") or {}

                        if not isinstance(payload, dict):
                            continue

                        media_url = payload.get("url")

                        if (
                            attachment_type in supported_attachment_types
                            and isinstance(media_url, str)
                            and media_url.strip()
                        ):
                            has_supported_attachment = True
                            break

                # Ignore messages that contain neither text nor
                # a supported attachment.
                if not has_text and not has_supported_attachment:
                    ignored_count += 1
                    continue

                normalized_message = adapter.normalize_incoming_message(
                    item
                )

                MessageHandler.process(normalized_message)
                saved_count += 1

        return {
            "received": True,
            "saved": saved_count,
            "ignored": ignored_count,
        }

    except Exception:
        current_app.logger.exception(
            "Failed to process Messenger webhook"
        )
        raise
