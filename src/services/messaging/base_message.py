
from dataclasses import dataclass
from datetime import datetime
from typing import Literal

from src.services.messaging.media_service import MediaAttachment


Channel = Literal["whatsapp", "messenger"]
Direction = Literal["incoming", "outgoing"]
Origin = Literal["contact", "agent", "phone", "web"]
MessageType = Literal["text", "image", "voice", "video", "file"]


@dataclass(slots=True)
class BaseMessage:
    channel: Channel

    external_message_id: str
    external_chat_id: str

    direction: Direction
    origin: Origin

    message_type: MessageType = "text"
    body: str | None = None
    timestamp: datetime | None = None

    customer_phone: str | None = None
    customer_name: str | None = None

    messenger_link: str | None = None

    # Media information before downloading
    media_url: str | None = None
    media_filename: str | None = None
    media_mime_type: str | None = None

    # Downloaded attachment
    attachment: MediaAttachment | None = None
