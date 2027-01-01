
from datetime import datetime, timezone
from pathlib import Path

from flask import current_app

from src.extensions import db
from src.models.customer_model import CustomerModel
from src.models.conversation_model import ConversationModel
from src.models.message_model import MessageModel

from src.services.messaging.base_message import BaseMessage
from src.services.messaging.media_service import MediaService


MESSAGE_STATUSES = {
    "received",
    "pending",
    "sent",
    "failed",
    "unknown",
}


class MessageHandler:
    """Handles shared messaging business logic and persistence."""

    @staticmethod
    def _find_existing_message(message):
        if not message.external_message_id:
            return None

        return MessageModel.get_existing(
            channel=message.channel,
            external_message_id=message.external_message_id,
        )

    @staticmethod
    def _find_conversation(message):
        conversation = ConversationModel.get_by_channel_and_external_id(
            channel=message.channel,
            external_chat_id=message.external_chat_id,
        )

        if conversation:
            return conversation

        if message.customer_phone:
            customer = CustomerModel.get_by_phone(
                message.customer_phone
            )

            if customer:
                conversation = (
                    ConversationModel.get_latest_by_customer_and_channel(
                        customer_id=customer.id,
                        channel=message.channel,
                    )
                )

                if conversation:
                    ConversationModel.update(
                        conversation,
                        external_chat_id=message.external_chat_id,
                    )
                    return conversation

        return None

    @staticmethod
    def _get_or_create_customer(message, conversation):
        if conversation:
            customer = conversation.customer

        else:
            customer = None

            if message.customer_phone:
                customer = CustomerModel.get_by_phone(
                    message.customer_phone
                )

            if not customer:
                customer = CustomerModel.create(
                    name=message.customer_name,
                    phone=message.customer_phone,
                    source=message.channel,
                )

        updates = {}
        if not customer.name and message.customer_name:
            updates["name"] = message.customer_name
        if not customer.phone and message.customer_phone:
            updates["phone"] = message.customer_phone
        if updates:
            CustomerModel.update(customer, **updates)

        return customer

    @staticmethod
    def _save_attachment(message):
        if not message.attachment:
            return {}

        return MediaService.save(
            attachment=message.attachment,
            channel=message.channel,
        )

    @staticmethod
    def _remove_saved_media(media_data):
        media_path = media_data.get("media_path")

        if not media_path:
            return

        try:
            file_path = (
                Path(current_app.static_folder) / media_path
            )

            file_path.unlink(missing_ok=True)

        except OSError:
            current_app.logger.exception(
                "Could not remove media file: %s",
                media_path,
            )

    @classmethod
    def process(cls, message: BaseMessage, status=None):
        if not isinstance(message, BaseMessage):
            raise TypeError("message must be a BaseMessage")

        if status is None:
            status = (
                "received"
                if message.direction == "incoming"
                else "sent"
            )

        if status not in MESSAGE_STATUSES:
            raise ValueError(f"Unsupported message status: {status}")

        if message.direction == "incoming" and status != "received":
            raise ValueError("Incoming messages must have received status")

        media_data = {}

        try:
            # 1. Prevent duplicate messages within the same channel.
            existing_message = cls._find_existing_message(message)

            if existing_message:
                return existing_message

            message_time = message.timestamp or datetime.now(timezone.utc)

            # 2. Find or create the conversation.
            conversation = cls._find_conversation(message)

            customer = cls._get_or_create_customer(
                message,
                conversation,
            )

            # 3. Create a conversation when necessary.
            if not conversation:
                conversation = ConversationModel.create(
                    customer_id=customer.id,
                    channel=message.channel,
                    external_chat_id=message.external_chat_id,
                    messenger_link=message.messenger_link,
                )

            # 4. Keep the Messenger link current. An earlier wrong link
            # (for example to the Page's latest conversation) must not
            # stick forever once a correct one is resolved.
            if (
                message.messenger_link
                and message.messenger_link != conversation.messenger_link
            ):
                ConversationModel.update(
                    conversation,
                    messenger_link=message.messenger_link,
                )

            # 5. Save media locally.
            media_data = cls._save_attachment(message)

            if message.message_type != "text" and not media_data:
                raise ValueError(
                    "Media message cannot be saved without its attachment"
                )

            # 6. Normalize message body.
            body = message.body

            if isinstance(body, str):
                body = body.strip() or None

            if (
                media_data
                and body
                and body == media_data.get("media_filename")
            ):
                body = None

            # 7. Determine message type.
            message_type = (
                media_data.get("message_type")
                or message.message_type
            )

            # 8. Persist the message.
            saved_message = MessageModel.create(
                conversation_id=conversation.id,
                external_message_id=message.external_message_id,
                direction=message.direction,
                origin=message.origin,
                message_type=message_type,
                body=body,
                media_path=media_data.get("media_path"),
                media_filename=media_data.get("media_filename"),
                media_mime_type=media_data.get("media_mime_type"),
                media_size=media_data.get("media_size"),
                status=status,
                created_at=message_time,
            )

            # Never move the conversation timestamp backwards.
            if (
                conversation.updated_at is None
                or message_time > conversation.updated_at
            ):
                conversation.updated_at = message_time

            db.session.commit()

            return saved_message

        except Exception:
            db.session.rollback()

            # Remove a saved file if database persistence failed.
            cls._remove_saved_media(media_data)

            current_app.logger.exception(
                "Failed to process %s message %s",
                getattr(message, "channel", "unknown"),
                getattr(message, "external_message_id", "unknown"),
            )

            raise

    @staticmethod
    def update_status(message_id, status, external_message_id=None):
        if status not in MESSAGE_STATUSES:
            raise ValueError(f"Unsupported message status: {status}")

        message = MessageModel.get_by_id(message_id)

        if not message:
            raise ValueError("Message not found")

        MessageModel.update_status(
            message=message,
            status=status,
            external_message_id=external_message_id,
        )

        db.session.commit()

        return message
