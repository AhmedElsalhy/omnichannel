
from src.services.messaging.adapters.whatsapp_adapter import WhatsAppAdapter
from src.services.messaging.adapters.messenger_adapter import MessengerAdapter


class AdapterRegistry:
    """Provides the adapter associated with a messaging channel."""

    _adapters = {
        "whatsapp": WhatsAppAdapter,
        "messenger": MessengerAdapter,
    }

    @classmethod
    def get_adapter(cls, channel: str):
        normalized_channel = (channel or "").strip().lower()

        adapter_class = cls._adapters.get(normalized_channel)

        if adapter_class is None:
            raise ValueError(
                f"Unsupported messaging channel: {channel}"
            )

        return adapter_class()
