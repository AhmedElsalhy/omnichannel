
from datetime import datetime, timezone
from mimetypes import guess_type
from pathlib import Path
from urllib.parse import unquote, urlparse

from src.services.messaging.base_message import BaseMessage


class MessengerMessage:

    @staticmethod
    def _parse_timestamp(timestamp):
        if not timestamp:
            return None

        try:
            # Messenger timestamps are in milliseconds.
            timestamp = float(timestamp) / 1000

            return datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc,
            )

        except (ValueError, TypeError, OSError, OverflowError):
            return None

    @staticmethod
    def _get_attachment_metadata(message_data):
        attachments = message_data.get("attachments") or []

        if not isinstance(attachments, list) or not attachments:
            return {}

        # Current implementation supports one attachment per message.
        attachment = attachments[0]

        if not isinstance(attachment, dict):
            return {}

        attachment_type = attachment.get("type")
        payload = attachment.get("payload") or {}

        if not isinstance(payload, dict):
            return {}

        media_url = payload.get("url")

        if not isinstance(media_url, str) or not media_url.strip():
            return {}

        type_mapping = {
            "image": "image",
            "video": "video",
            "audio": "voice",
            "file": "file",
        }

        message_type = type_mapping.get(attachment_type)

        if not message_type:
            return {}

        filename = (
            payload.get("name")
            or payload.get("filename")
        )

        if not filename:
            filename = Path(
                unquote(urlparse(media_url).path)
            ).name or None

        mime_type = None

        if filename:
            mime_type = guess_type(filename)[0]

        return {
            "message_type": message_type,
            "media_url": media_url,
            "media_filename": filename,
            "media_mime_type": mime_type,
        }

    @classmethod
    def from_payload(
        cls,
        item,
        customer_name=None,
        messenger_link=None,
    ):
        sender = item.get("sender") or {}
        message_data = item.get("message") or {}

        psid = sender.get("id")
        message_id = message_data.get("mid")

        if not psid:
            raise ValueError("Messenger event has no sender ID")

        if not message_id:
            raise ValueError("Messenger event has no message ID")

        if message_data.get("is_echo"):
            raise ValueError("Echo messages are not supported here")

        attachment_data = cls._get_attachment_metadata(
            message_data
        )

        return BaseMessage(
            channel="messenger",
            external_message_id=message_id,
            external_chat_id=psid,
            direction="incoming",
            origin="contact",
            message_type=attachment_data.get(
                "message_type",
                "text",
            ),
            body=message_data.get("text"),
            timestamp=cls._parse_timestamp(
                item.get("timestamp")
            ),
            customer_phone=None,
            customer_name=customer_name,
            messenger_link=messenger_link,
            media_url=attachment_data.get("media_url"),
            media_filename=attachment_data.get("media_filename"),
            media_mime_type=attachment_data.get("media_mime_type"),
        )
