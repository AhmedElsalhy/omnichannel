from datetime import datetime, timezone

from src.extensions import db
from src.models.enums import (
    MessageDirection,
    MessageOrigin,
    MessageStatus,
    MessageType,
)


def utc_now():
    return datetime.now(timezone.utc)


class Message(db.Model):
    __tablename__ = "messages"

    id = db.Column(db.Integer, primary_key=True)

    conversation_id = db.Column(
        db.Integer,
        db.ForeignKey("conversations.id"),
        nullable=False,
        index=True
    )

    external_message_id = db.Column(
        db.String(255),
        index=True
    )

    direction = db.Column(db.String(20), nullable=False)

    origin = db.Column(db.String(20), nullable=False)

    message_type = db.Column(
        db.String(30),
        nullable=False,
        default=MessageType.TEXT.value
    )

    body = db.Column(db.Text)

    media_path = db.Column(db.String(500))
    media_filename = db.Column(db.String(255))
    media_mime_type = db.Column(db.String(100))
    media_size = db.Column(db.BigInteger)

    status = db.Column(
        db.String(30),
        nullable=False,
        default=MessageStatus.RECEIVED.value
    )

    is_edited = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    edited_at = db.Column(db.DateTime(timezone=True))

    is_deleted = db.Column(
        db.Boolean,
        nullable=False,
        default=False
    )

    deleted_at = db.Column(db.DateTime(timezone=True))

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=utc_now,
        nullable=False
    )

    conversation = db.relationship(
        "Conversation",
        backref=db.backref(
            "messages",
            lazy=True,
            order_by="Message.created_at"
        )
    )

    def __repr__(self):
        return f"<Message {self.id} {self.direction}>"
