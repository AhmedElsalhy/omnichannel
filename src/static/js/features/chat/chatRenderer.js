import { chatHeader, elements } from "../../core/dom.js";
import { fillAvatar } from "../../utils/avatar.js";

import {
    clearElement,
    createElement,
} from "../../utils/dom.js";

import {
    createConversationItem,
    createMessengerLink,
} from "../../components/conversationList.js";

import {
    createMessageElement,
} from "../../components/message.js";

// Returns a stable identifier for each message.
function getMessageKey(message) {
    const id =
        message.id ??
        message.message_id ??
        message.external_message_id;

    if (id !== undefined && id !== null && id !== "") {
        return String(id);
    }

    // Fallback for messages without an identifier.
    return [
        message.direction ?? "",
        message.timestamp ?? message.created_at ?? "",
        message.body ?? "",
        message.media_url ?? "",
    ].join(":");
}

// Renders the complete conversation list.
export function renderConversations(
    conversations,
    selectedConversationId,
    onSelect
) {
    clearElement(elements.conversationList);

    // Display an empty state when there are no conversations.
    if (!conversations || conversations.length === 0) {
        const emptyState = createElement(
            "div",
            "no-conversations",
            "No conversations yet."
        );

        elements.conversationList.appendChild(emptyState);

        return;
    }

    const fragment = document.createDocumentFragment();

    conversations.forEach((conversation) => {
        const isSelected =
            String(conversation.id) === String(selectedConversationId);

        const item = createConversationItem(conversation, {
            selected: isSelected,
            onSelect,
        });

        fragment.appendChild(item);
    });

    elements.conversationList.appendChild(fragment);
}

// Renders messages without recreating existing message elements.
// This preserves active audio/video elements during polling.
export function renderMessages(messages) {
    const messagesBox = elements.messagesBox;

    if (!messages || messages.length === 0) {
        const hasEmptyState =
            messagesBox.querySelector(".empty-state");

        const hasMessages =
            messagesBox.querySelector(".message");

        if (!hasEmptyState || hasMessages) {
            showEmptyMessage("No messages in this conversation.");
        }

        return;
    }

    // Keep existing message DOM elements indexed by their stable key.
    const existingMessages = new Map();

    messagesBox
        .querySelectorAll(".message[data-message-key]")
        .forEach((element) => {
            existingMessages.set(
                element.dataset.messageKey,
                element
            );
        });

    // Remove loading or empty-state elements when messages arrive.
    messagesBox
        .querySelectorAll(".empty-state")
        .forEach((element) => element.remove());

    const retainedKeys = new Set();

    let currentPosition = messagesBox.firstElementChild;

    messages.forEach((message) => {
        const key = getMessageKey(message);

        let messageElement = existingMessages.get(key);

        if (messageElement) {
            // Reuse the existing element.
            // Do not recreate it: its audio player may be playing.
            existingMessages.delete(key);
        } else {
            // Create only genuinely new messages.
            messageElement = createMessageElement(message);
            messageElement.dataset.messageKey = key;
        }

        retainedKeys.add(key);

        // Keep the messages in the order returned by the backend.
        // Moving an existing node preserves the node itself.
        if (messageElement !== currentPosition) {
            messagesBox.insertBefore(
                messageElement,
                currentPosition
            );
        }

        currentPosition = messageElement.nextElementSibling;
    });

    // Remove messages that are no longer returned by the backend.
    existingMessages.forEach((element) => {
        element.remove();
    });
}

// Updates the chat header using the selected conversation.
export function renderChatHeader(conversation) {
    clearElement(chatHeader);

    if (!conversation) {
        chatHeader.style.display = "none";
        return;
    }

    chatHeader.style.display = "";

    const information = createElement(
        "div",
        "chat-header-info"
    );

    const backButton = createElement(
        "button",
        "chat-header-back",
        "‹"
    );

    backButton.type = "button";
    backButton.setAttribute("aria-label", "Back to conversations");
    backButton.title = "Back to conversations";
    backButton.addEventListener("click", () => {
        document.querySelector(".app")?.classList.add("mobile-list-view");
    });

    const displayName =
        conversation.customer_name ||
        conversation.phone ||
        "Unknown";

    const avatar = createElement("div", "chat-header-avatar");
    fillAvatar(avatar, conversation.customer_name);
    avatar.setAttribute("aria-hidden", "true");

    const name = createElement(
        "div",
        "chat-header-name",
        displayName
    );

    const isMessenger = conversation.channel === "messenger";

    const channel = createElement(
        "span",
        `chat-header-channel ${
            isMessenger ? "messenger-channel" : "whatsapp-channel"
        }`,
        isMessenger ? "Messenger" : "WhatsApp"
    );

    information.append(backButton, avatar, name, channel);

    if (isMessenger) {
        const inboxLink = createMessengerLink(conversation.messenger_link);
        if (inboxLink) {
            inboxLink.classList.remove("conversation-inbox-link");
            information.appendChild(inboxLink);
        }
    }

    chatHeader.appendChild(information);
}

// Displays an empty state inside the messages container.
export function showEmptyMessage(message) {
    const messagesBox = elements.messagesBox;

    // Avoid repeatedly rebuilding the same empty state.
    const existingEmptyState =
        messagesBox.querySelector(".empty-state");

    if (
        existingEmptyState &&
        existingEmptyState.textContent === message &&
        messagesBox.children.length === 1
    ) {
        return;
    }

    clearElement(messagesBox);

    const emptyState = createElement(
        "div",
        "empty-state",
        message
    );

    messagesBox.appendChild(emptyState);
}

// Updates the selected conversation highlight in the sidebar.
export function updateConversationHighlight(conversationId) {
    const items = elements.conversationList.querySelectorAll(
        ".conversation"
    );

    items.forEach((item) => {
        const isSelected =
            String(item.dataset.conversationId) ===
            String(conversationId);

        item.classList.toggle("active", isSelected);
    });
}
