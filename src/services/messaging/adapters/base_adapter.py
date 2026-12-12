
from abc import ABC, abstractmethod

from src.services.messaging.base_message import BaseMessage
from src.services.messaging.media_service import MediaAttachment


class BaseAdapter(ABC):
    """Common contract for all messaging channel adapters."""

    @abstractmethod
    def normalize_incoming_message(self, payload, **context) -> BaseMessage:
        raise NotImplementedError

    @abstractmethod
    def send_text(self, chat_id: str, text: str) -> dict:
        raise NotImplementedError

    @abstractmethod
    def send_media(
        self,
        chat_id: str,
        file_path: str,
        caption: str | None = None,
    ) -> dict:
        raise NotImplementedError

    @abstractmethod
    def send_file(
        self,
        chat_id: str,
        file_path: str,
        caption: str | None = None,
    ) -> dict:
        raise NotImplementedError

    @abstractmethod
    def download_media(self, media_url: str) -> MediaAttachment:
        raise NotImplementedError

    @abstractmethod
    def get_customer_profile(self, customer_id: str) -> dict:
        raise NotImplementedError
