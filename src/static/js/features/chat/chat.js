
import { POLLING } from "../../core/config.js";
import { elements } from "../../core/dom.js";
import { state } from "../../core/state.js";

import {
    fetchConversations,
    fetchMessages,
    sendFileMessage,
    sendTextMessage,
    sendVoiceMessage,
} from "./chatApi.js";

import {
    renderChatHeader,
    renderConversations,
    renderMessages,
    showEmptyMessage,
    updateConversationHighlight,
} from "./chatRenderer.js";

import {
    cancelVoiceRecording,
    clearSelectedFile,
    setupChatEvents,
    updateComposerState,
} from "./chatEvents.js";

// Holds the latest conversations returned by the backend.
let conversations = [];

// Identifies each messages request.
let messagesRequestSequence = 0;

// Extracts an array from an API response.
function extractArray(response, key) {
    if (Array.isArray(response)) {
        return response;
    }

    if (response && Array.isArray(response[key])) {
        return response[key];
    }

    return [];
}

// Checks whether the user is currently near the bottom of the chat.
function isNearBottom(element) {
    const threshold = 100;

    return (
        element.scrollHeight -
        element.scrollTop -
        element.clientHeight
    ) <= threshold;
}

// Scrolls the messages container to its bottom.
function scrollToBottom() {
    elements.messagesBox.scrollTop =
        elements.messagesBox.scrollHeight;
}

// Cancels the currently active messages request.
function cancelMessagesRequest() {
    if (state.messagesRequestController) {
        state.messagesRequestController.abort();
    }

    state.messagesRequestController = null;
    state.messagesRequestConversationId = null;

    messagesRequestSequence++;
}

// Loads all conversations from the backend.
async function loadConversations() {
    if (state.isLoadingConversations) {
        return;
    }

    state.isLoadingConversations = true;

    try {
        const response = await fetchConversations();

        conversations = extractArray(response, "conversations");

        if (conversations.length === 0) {
            cancelMessagesRequest();
            cancelVoiceRecording();

            state.selectedConversationId = null;
            state.selectedConversationChannel = null;

            renderConversations([], null, selectConversation);
            renderChatHeader(null);

            showEmptyMessage("No conversations available.");

            clearSelectedFile();
            updateComposerState();

            return;
        }

        renderConversations(
            conversations,
            state.selectedConversationId,
            selectConversation
        );

        const selectedConversation = conversations.find(
            (conversation) =>
                String(conversation.id) ===
                String(state.selectedConversationId)
        );

        if (!selectedConversation) {
            await selectConversation(conversations[0]);
            return;
        }

        state.selectedConversationChannel =
            selectedConversation.channel;

        renderChatHeader(selectedConversation);

        updateConversationHighlight(
            state.selectedConversationId
        );

        updateComposerState();

    } catch (error) {
        console.error("Failed to load conversations:", error);

    } finally {
        state.isLoadingConversations = false;
    }
}

// Selects a conversation and loads its messages.
async function selectConversation(conversation) {
    if (!conversation || conversation.id === undefined) {
        return;
    }

    cancelMessagesRequest();

    // Prevent an active recording from being sent to another conversation.
    cancelVoiceRecording();

    state.selectedConversationId = conversation.id;
    state.selectedConversationChannel = conversation.channel;

    document.querySelector(".app")?.classList.remove("mobile-list-view");

    clearSelectedFile();

    updateConversationHighlight(conversation.id);
    renderChatHeader(conversation);

    updateComposerState();

    showEmptyMessage("Loading messages...");

    await loadMessages();
}

// Loads messages for the currently selected conversation.
async function loadMessages({ force = false } = {}) {
    const conversationId = state.selectedConversationId;

    if (!conversationId) {
        return;
    }

    if (
        !force &&
        state.messagesRequestController &&
        String(state.messagesRequestConversationId) ===
            String(conversationId)
    ) {
        return;
    }

    cancelMessagesRequest();

    const controller = new AbortController();
    const requestId = ++messagesRequestSequence;

    state.messagesRequestController = controller;
    state.messagesRequestConversationId = conversationId;

    try {
        const response = await fetchMessages(conversationId, {
            signal: controller.signal,
        });

        if (
            controller.signal.aborted ||
            requestId !== messagesRequestSequence ||
            String(state.selectedConversationId) !==
                String(conversationId)
        ) {
            return;
        }

        const messages = extractArray(response, "messages");

        const shouldScroll = isNearBottom(elements.messagesBox);

        // Reconcile existing messages instead of rebuilding the entire chat.
        // This keeps currently playing audio elements alive during polling.
        renderMessages(messages);

        if (shouldScroll) {
            scrollToBottom();
        }

    } catch (error) {
        if (error.name !== "AbortError") {
            console.error("Failed to load messages:", error);
        }

    } finally {
        if (state.messagesRequestController === controller) {
            state.messagesRequestController = null;
            state.messagesRequestConversationId = null;
        }
    }
}

// Sends a text message.
async function handleSendText(message) {
    if (
        !state.selectedConversationId ||
        state.isSendingMessage
    ) {
        return;
    }

    const conversationId = state.selectedConversationId;

    state.isSendingMessage = true;
    updateComposerState();

    try {
        await sendTextMessage(conversationId, message);

        if (
            String(state.selectedConversationId) ===
            String(conversationId)
        ) {
            elements.input.value = "";

            await loadMessages({ force: true });

            scrollToBottom();
        }

        await loadConversations();

    } catch (error) {
        console.error("Failed to send message:", error);

        alert(`Failed to send message: ${error.message}`);

    } finally {
        state.isSendingMessage = false;
        updateComposerState();
    }
}

// Sends a file attachment.
async function handleSendFile(file) {
    if (
        !state.selectedConversationId ||
        state.isSendingMessage
    ) {
        return;
    }

    const conversationId = state.selectedConversationId;

    state.isSendingMessage = true;
    updateComposerState();

    try {
        await sendFileMessage(conversationId, file);

        if (
            String(state.selectedConversationId) ===
            String(conversationId)
        ) {
            clearSelectedFile();

            await loadMessages({ force: true });

            scrollToBottom();
        }

        await loadConversations();

    } catch (error) {
        console.error("Failed to send file:", error);

        alert(`Failed to send message: ${error.message}`);

    } finally {
        state.isSendingMessage = false;
        updateComposerState();
    }
}

// Sends a recorded voice note.
async function handleSendVoice({ file, conversationId }) {
    if (
        !conversationId ||
        String(state.selectedConversationId) !== String(conversationId) ||
        state.isSendingMessage
    ) {
        return;
    }

    state.isSendingMessage = true;
    updateComposerState();

    try {
        await sendVoiceMessage(conversationId, file);

        if (
            String(state.selectedConversationId) ===
            String(conversationId)
        ) {
            cancelVoiceRecording();

            await loadMessages({ force: true });

            scrollToBottom();
        }

        await loadConversations();

    } catch (error) {
        console.error("Failed to send voice note:", error);

        alert(`Failed to send voice note: ${error.message}`);

    } finally {
        state.isSendingMessage = false;
        updateComposerState();
    }
}

// Starts automatic data refresh.
function startPolling() {
    if (state.conversationsPollingId) {
        clearInterval(state.conversationsPollingId);
    }

    if (state.messagesPollingId) {
        clearInterval(state.messagesPollingId);
    }

    state.conversationsPollingId = setInterval(() => {
        if (!document.hidden) {
            loadConversations();
        }
    }, POLLING.conversations);

    state.messagesPollingId = setInterval(() => {
        if (!document.hidden && state.selectedConversationId) {
            loadMessages();
        }
    }, POLLING.messages);
}

// Refreshes data when the user returns to the browser tab.
function handleVisibilityChange() {
    if (document.hidden) {
        return;
    }

    loadConversations();

    if (state.selectedConversationId) {
        loadMessages();
    }
}

// Initializes the Chat feature.
export async function initChat() {
    setupChatEvents({
        onSendText: handleSendText,
        onSendFile: handleSendFile,
        onSendVoice: handleSendVoice,
    });

    document.addEventListener(
        "visibilitychange",
        handleVisibilityChange
    );

    await loadConversations();

    startPolling();
}
