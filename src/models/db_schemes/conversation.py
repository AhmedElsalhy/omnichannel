from datetime import datetime, timezone
from src.extensions import db
from src.models.enums import Channel


class Conversation(db.Model):
    __tablename__ = "conversations"

    id = db.Column(db.Integer, primary_key=True)

    customer_id = db.Column(
        db.Integer,
        db.ForeignKey("customers.id"),
        nullable=False,
        index=True
    )

    channel = db.Column(
        db.String(30),
        nullable=False,
        default=Channel.WHATSAPP.value
    )

    external_chat_id = db.Column(
        db.String(255),
        index=True
    )

    messenger_link = db.Column(db.Text)

    created_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    updated_at = db.Column(
        db.DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc),
        nullable=False
    )

    customer = db.relationship(
        "Customer",
        backref=db.backref("conversations", lazy=True)
    )

    def __repr__(self):
        return f"<Conversation {self.id}>"
