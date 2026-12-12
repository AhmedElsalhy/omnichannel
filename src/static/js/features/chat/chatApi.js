import { get, post } from "../../core/api.js";
import { API } from "../../core/config.js";

// Fetch all conversations.
export async function fetchConversations({ signal } = {}) {
    return get(API.conversations, { signal });
}

// Fetch messages belonging to a conversation.
export async function fetchMessages(conversationId, { signal } = {}) {
    return get(API.messages(conversationId), { signal });
}

// Send a text message.
export async function sendTextMessage(conversationId, text) {
    return post(API.sendMessage, {
        conversation_id: conversationId,
        text,
    });
}

// Send a file attachment.
export async function sendFileMessage(conversationId, file) {
    const formData = new FormData();

    formData.append("conversation_id", conversationId);
    formData.append("file", file);

    return post(API.sendFile, formData);
}

// Send a WhatsApp voice note.
export async function sendVoiceMessage(conversationId, file) {
    const formData = new FormData();

    formData.append("conversation_id", conversationId);
    formData.append("file", file);

    return post(API.sendVoice, formData);
}
