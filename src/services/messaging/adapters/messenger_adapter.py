from flask import current_app

from src.services.messenger_service import (
    get_profile,
    get_customer_conversation_info,
    send_message,
    send_attachment,
    download_media as download_messenger_media,
)

from src.services.messaging.adapters.base_adapter import BaseAdapter
from src.services.messaging.base_message import BaseMessage
from src.services.messaging.media_service import MediaAttachment
from src.services.messaging.messenger_message import MessengerMessage


class MessengerAdapter(BaseAdapter):
    """Handles Messenger-specific operations through Meta API."""

    def normalize_incoming_message(self, payload, **context,) -> BaseMessage:

        sender = payload.get("sender") or {}
        psid = sender.get("id")

        if not psid:
            raise ValueError("Messenger event has no sender ID")

        profile = context.get("customer_profile")

        if profile is None:
            try:
                profile = get_profile(psid)
            except Exception:
                # The User Profile API is gated behind Advanced Access;
                # a forbidden profile must never lose the message.
                current_app.logger.warning(
                    "Messenger profile lookup failed for %s", psid
                )
                profile = {}

        first_name = profile.get("first_name", "")
        last_name = profile.get("last_name", "")

        customer_name = " ".join(
            part for part in (first_name, last_name) if part
        ) or profile.get("name") or None

        messenger_link = context.get("messenger_link")

        # Always refresh: a stored link may predate the current format.
        if True:
            try:
                info = get_customer_conversation_info(psid)
            except Exception:
                current_app.logger.warning(
                    "Messenger conversation lookup failed for %s", psid
                )
                info = {}
            messenger_link = info.get("link") or messenger_link
            customer_name = customer_name or info.get("name")

        message = MessengerMessage.from_payload(
            item=payload,
            customer_name=customer_name,
            messenger_link=messenger_link,
        )

        # Download media when the message contains an attachment.
        if message.media_url:
            try:
                content, mime_type = download_messenger_media(
                    message.media_url
                )

                message.attachment = MediaAttachment(
                    content=content,
                    filename=message.media_filename,
                    mime_type=(
                        mime_type or message.media_mime_type
                    ),
                )

            except Exception:
                current_app.logger.exception(
                    "Could not download Messenger media for message %s",
                    message.external_message_id,
                )

        return message

    def send_text(self, chat_id: str, text: str) -> dict:
        return send_message(chat_id, text)

    def send_media(
        self,
        chat_id: str,
        file_path: str,
        caption: str | None = None,
    ) -> dict:
        return send_attachment(
            psid=chat_id,
            file_path=file_path,
            caption=caption,
        )

    def send_file(self, chat_id: str, file_path: str, caption: str | None = None,) -> dict:
        return send_attachment(
            psid=chat_id,
            file_path=file_path,
            caption=caption,
        )

    def download_media(self, media_url: str) -> MediaAttachment:
        content, mime_type = download_messenger_media(media_url)

        return MediaAttachment(
            content=content,
            mime_type=mime_type,
        )

    def get_customer_profile(self, customer_id: str) -> dict:
        return get_profile(customer_id)
