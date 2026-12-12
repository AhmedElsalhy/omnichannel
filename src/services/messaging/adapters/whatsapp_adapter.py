
import mimetypes

from pathlib import Path
from urllib.parse import unquote, urlparse

from flask import current_app

from src.services.waha_service import (
    send_text as waha_send_text,
    send_file as waha_send_file,
    send_image as waha_send_image,
    send_voice as waha_send_voice,
    download_media as waha_download_media,
    get_contact_name,
    get_phone_by_lid,
)

from src.services.messaging.adapters.base_adapter import BaseAdapter
from src.services.messaging.base_message import BaseMessage
from src.services.messaging.media_service import MediaAttachment
from src.services.messaging.whatsapp_message import WhatsAppMessage


class WhatsAppAdapter(BaseAdapter):
    """Handles WhatsApp-specific operations through WAHA."""

    @staticmethod
    def _resolve_customer_phone(chat_id):
        chat_id_lower = chat_id.lower()

        if chat_id_lower.endswith(("@c.us", "@s.whatsapp.net")):
            return chat_id.rsplit("@", 1)[0]

        if chat_id_lower.endswith("@lid"):
            try:
                return get_phone_by_lid(chat_id)

            except Exception:
                current_app.logger.exception(
                    "Could not resolve WhatsApp LID: %s",
                    chat_id,
                )

        return None

    @staticmethod
    def _get_pushname(chat_id):
        try:
            contact_info = get_contact_name(chat_id)

            if not isinstance(contact_info, dict):
                return None

            pushname = contact_info.get("pushname")

            if isinstance(pushname, str):
                return pushname.strip() or None

        except Exception:
            current_app.logger.exception(
                "Could not fetch WhatsApp contact name: %s",
                chat_id,
            )

        return None

    def normalize_incoming_message(
        self,
        payload,
        **context,
    ) -> BaseMessage:

        message = WhatsAppMessage.from_payload(
            payload=payload,
            customer_phone=context.get("customer_phone"),
            customer_name=context.get("customer_name"),
        )

        # Resolve the customer's phone when it is not provided.
        if not message.customer_phone:
            message.customer_phone = self._resolve_customer_phone(
                message.external_chat_id
            )

        # Fetch the contact name for incoming messages.
        if (
            message.direction == "incoming"
            and not message.customer_name
        ):
            message.customer_name = self._get_pushname(
                message.external_chat_id
            )

        # Download media when the message contains an attachment.
        if message.media_url:
            try:
                attachment = self.download_media(message.media_url)

                # Prefer the original filename from WAHA metadata.
                if message.media_filename:
                    attachment.filename = message.media_filename

                # Prefer the MIME type from the original message
                # when the download response has a generic MIME type.
                if (
                    message.media_mime_type
                    and (
                        not attachment.mime_type
                        or attachment.mime_type.lower().split(";")[0].strip()
                        == "application/octet-stream"
                    )
                ):
                    attachment.mime_type = message.media_mime_type

                message.attachment = attachment

            except Exception:
                current_app.logger.exception(
                    "Could not download WhatsApp media for message %s",
                    message.external_message_id,
                )

        return message

    def send_text(self, chat_id: str, text: str) -> dict:
        return waha_send_text(chat_id, text)

    def send_media(
        self,
        chat_id: str,
        file_path: str,
        caption: str | None = None,
    ) -> dict:
        mime_type, _ = mimetypes.guess_type(file_path)

        # Send images as WhatsApp images, not documents.
        if mime_type and mime_type.startswith("image/"):
            return waha_send_image(chat_id, file_path, caption)

        return waha_send_file(chat_id, file_path, caption)

    def send_file(
        self,
        chat_id: str,
        file_path: str,
        caption: str | None = None,
    ) -> dict:
        return waha_send_file(chat_id, file_path, caption)

    def send_voice(
        self,
        chat_id: str,
        file_path: str,
    ) -> dict:
        return waha_send_voice(chat_id, file_path)

    def download_media(self, media_url: str) -> MediaAttachment:
        content, mime_type = waha_download_media(media_url)

        filename = Path(
            unquote(urlparse(media_url).path)
        ).name or None

        return MediaAttachment(
            content=content,
            filename=filename,
            mime_type=mime_type,
        )

    def get_customer_profile(self, customer_id: str) -> dict:
        return get_contact_name(customer_id) or {}
