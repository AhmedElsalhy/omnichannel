
from datetime import datetime, timezone
from pathlib import Path

from src.services.messaging.base_message import BaseMessage


class WhatsAppMessage:
    """Normalizes WAHA webhook payloads into BaseMessage."""

    @staticmethod
    def _get_value(data, key, default=None):
        """Read a value from either a dictionary or an object."""
        if isinstance(data, dict):
            return data.get(key, default)

        return getattr(data, key, default)

    @staticmethod
    def _parse_timestamp(timestamp):
        """Parse seconds or milliseconds into a UTC datetime."""
        if timestamp is None:
            return None

        try:
            timestamp = float(timestamp)

            if timestamp <= 0:
                return None

            if timestamp > 10_000_000_000:
                timestamp /= 1000

            return datetime.fromtimestamp(
                timestamp,
                tz=timezone.utc,
            )

        except (ValueError, TypeError, OverflowError, OSError):
            return None

    @staticmethod
    def _normalize_mime_type(mime_type):
        if not isinstance(mime_type, str):
            return None

        mime_type = mime_type.split(";")[0].strip().lower()

        return mime_type or None

    @classmethod
    def _get_media_filename(cls, media, raw_data):
        """Extract the original filename from WAHA metadata."""
        filename = (
            cls._get_value(media, "filename")
            or cls._get_value(media, "fileName")
            or cls._get_value(raw_data, "filename")
            or cls._get_value(raw_data, "fileName")
        )

        if not isinstance(filename, str) or not filename.strip():
            return None

        # Remove directory information.
        return filename.replace("\\", "/").rsplit("/", 1)[-1].strip()

    @classmethod
    def _get_media_type(cls, payload, media, raw_data, filename):
        """Determine the normalized message type and MIME type."""

        mime_type = cls._normalize_mime_type(
            cls._get_value(media, "mimetype")
            or cls._get_value(media, "mimeType")
            or cls._get_value(raw_data, "mimetype")
            or cls._get_value(raw_data, "mimeType")
        )

        raw_type = (
            cls._get_value(payload, "type")
            or cls._get_value(raw_data, "type")
        )

        # Stickers are represented as images in our database.
        if raw_type == "sticker":
            return "image", mime_type or "image/webp"

        if mime_type:
            if mime_type.startswith("image/"):
                return "image", mime_type

            if mime_type.startswith("video/"):
                return "video", mime_type

            if mime_type.startswith("audio/"):
                return "voice", mime_type

        # Fall back to the original filename extension.
        extension = Path(filename or "").suffix.lower()

        if extension in {
            ".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"
        }:
            return "image", mime_type or "image"

        if extension in {
            ".mp4", ".mov", ".avi", ".webm", ".mkv"
        }:
            return "video", mime_type or "video"

        if extension in {
            ".mp3", ".wav", ".ogg", ".m4a", ".opus", ".aac"
        }:
            return "voice", mime_type or "audio"

        return "file", mime_type

    @classmethod
    def from_payload(
        cls,
        payload,
        customer_phone=None,
        customer_name=None,
    ):
        """Convert a WAHA message payload into BaseMessage."""

        raw_data = cls._get_value(payload, "_data", {}) or {}

        from_me = bool(
            cls._get_value(payload, "fromMe", False)
        )

        chat_id = (
            cls._get_value(payload, "to")
            if from_me
            else cls._get_value(payload, "from")
        )

        if not isinstance(chat_id, str) or not chat_id:
            raise ValueError("WhatsApp message has no chat ID")

        message_id = cls._get_value(payload, "id")

        if not isinstance(message_id, str) or not message_id:
            raise ValueError("WhatsApp message has no message ID")

        source = (
            cls._get_value(payload, "source")
            or cls._get_value(raw_data, "source")
        )

        if from_me:
            direction = "outgoing"
            origin = "web" if source == "api" else "phone"
        else:
            direction = "incoming"
            origin = "contact"

        body = cls._get_value(payload, "body")

        if isinstance(body, str):
            body = body.strip() or None
        else:
            body = None

        timestamp = cls._get_value(payload, "timestamp")

        media = cls._get_value(payload, "media", {}) or {}

        if not isinstance(media, dict):
            media = {}

        media_url = (
            cls._get_value(media, "url")
            or cls._get_value(raw_data, "mediaUrl")
        )

        has_media = bool(
            cls._get_value(payload, "hasMedia", False)
            or media_url
        )

        message_type = "text"
        media_filename = None
        media_mime_type = None

        if has_media:
            media_filename = cls._get_media_filename(
                media,
                raw_data,
            )

            message_type, media_mime_type = cls._get_media_type(
                payload,
                media,
                raw_data,
                media_filename,
            )

        if not customer_name and not from_me:
            for candidate in (
                cls._get_value(payload, "notifyName"),
                cls._get_value(raw_data, "notifyName"),
                cls._get_value(payload, "pushName"),
                cls._get_value(raw_data, "pushName"),
            ):
                if isinstance(candidate, str) and candidate.strip():
                    customer_name = candidate.strip()
                    break

        message = BaseMessage(
            channel="whatsapp",
            external_message_id=message_id,
            external_chat_id=chat_id,
            direction=direction,
            origin=origin,
            message_type=message_type,
            body=body,
            timestamp=cls._parse_timestamp(timestamp),
            customer_phone=customer_phone,
            customer_name=customer_name,
        )

        # Temporary metadata until the adapter downloads the file.
        message.media_url = media_url
        message.media_filename = media_filename
        message.media_mime_type = media_mime_type

        return message
