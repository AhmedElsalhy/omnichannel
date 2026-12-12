
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from src.extensions import db
from src.models.db_schemes.conversation import Conversation
from src.models.db_schemes.message import Message


class ConversationModel:

    @staticmethod
    def create(
        customer_id: int,
        channel: str,
        external_chat_id: str | None = None,
        messenger_link: str | None = None,
    ) -> Conversation:
        conversation = Conversation(
            customer_id=customer_id,
            channel=channel,
            external_chat_id=external_chat_id,
            messenger_link=messenger_link,
        )

        db.session.add(conversation)
        db.session.flush()

        return conversation

    @staticmethod
    def get_by_id(conversation_id: int) -> Conversation | None:
        return db.session.get(Conversation, conversation_id)

    @staticmethod
    def get_by_channel_and_external_id(
        channel: str,
        external_chat_id: str,
    ) -> Conversation | None:
        statement = select(Conversation).where(
            Conversation.channel == channel,
            Conversation.external_chat_id == external_chat_id,
        )

        return db.session.execute(statement).scalars().first()

    @staticmethod
    def get_latest_by_customer_and_channel(
        customer_id: int,
        channel: str,
    ) -> Conversation | None:
        statement = (
            select(Conversation)
            .where(
                Conversation.customer_id == customer_id,
                Conversation.channel == channel,
            )
            .order_by(Conversation.updated_at.desc())
        )

        return db.session.execute(statement).scalars().first()

    @staticmethod
    def get_all_with_latest_message():
        latest_message = (
            select(Message.body)
            .where(Message.conversation_id == Conversation.id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(1)
            .scalar_subquery()
        )

        return (
            Conversation.query
            .options(joinedload(Conversation.customer))
            .add_columns(latest_message.label("last_message"))
            .order_by(Conversation.updated_at.desc())
            .all()
        )

    @staticmethod
    def update(conversation: Conversation, **kwargs) -> Conversation:
        allowed_fields = {
            "customer_id",
            "channel",
            "external_chat_id",
            "messenger_link",
        }

        for field, value in kwargs.items():
            if field in allowed_fields:
                setattr(conversation, field, value)

        db.session.flush()
        return conversation

    @staticmethod
    def delete(conversation: Conversation) -> None:
        db.session.delete(conversation)
        db.session.flush()
