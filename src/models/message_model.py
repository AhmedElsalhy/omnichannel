
from sqlalchemy import select

from src.extensions import db
from src.models.db_schemes.message import Message
from src.models.db_schemes.conversation import Conversation


class MessageModel:

    @staticmethod
    def create(**kwargs) -> Message:
        message = Message(**kwargs)

        db.session.add(message)
        db.session.flush()

        return message

    @staticmethod
    def get_by_id(message_id: int) -> Message | None:
        return db.session.get(Message, message_id)

    @staticmethod
    def get_by_conversation(
        conversation_id: int,
    ) -> list[Message]:
        return (
            Message.query
            .filter_by(conversation_id=conversation_id)
            .order_by(Message.created_at.asc(), Message.id.asc())
            .all()
        )

    @staticmethod
    def get_existing(
        channel: str,
        external_message_id: str,
    ) -> Message | None:
        statement = (
            select(Message)
            .join(Conversation)
            .where(
                Conversation.channel == channel,
                Message.external_message_id == external_message_id,
            )
        )

        return db.session.execute(statement).scalars().first()

    @staticmethod
    def update_status(
        message: Message,
        status: str,
        external_message_id: str | None = None,
    ) -> Message:
        message.status = status

        if external_message_id:
            message.external_message_id = external_message_id

        db.session.flush()

        return message

    @staticmethod
    def delete(message: Message) -> None:
        db.session.delete(message)
        db.session.flush()
