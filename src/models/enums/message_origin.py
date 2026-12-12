from enum import Enum


class MessageOrigin(Enum):
    AGENT = "agent"
    CONTACT = "contact"
    WEB = "web"
    PHONE = "phone"
