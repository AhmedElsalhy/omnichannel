// Centralized API endpoints.
export const API = {
    // Get all conversations.
    conversations: "/conversations",

    // Get messages belonging to a specific conversation.
    messages: (conversationId) =>
        `/conversations/${encodeURIComponent(conversationId)}/messages`,

    // Send a text message.
    sendMessage: "/send",

    // Send a file attachment.
    sendFile: "/send-file",

    // Send a WhatsApp voice note.
    sendVoice: "/send-voice",
};

// Polling intervals are defined in milliseconds.
export const POLLING = {
    conversations: 10_000,
    messages: 3_000,
};

// Supported messaging channels.
export const CHANNELS = {
    WHATSAPP: "whatsapp",
    MESSENGER: "messenger",
};

// Supported message types.
export const MESSAGE_TYPES = {
    TEXT: "text",
    IMAGE: "image",
    VIDEO: "video",
    AUDIO: "audio",
    DOCUMENT: "document",
    STICKER: "sticker",
};
