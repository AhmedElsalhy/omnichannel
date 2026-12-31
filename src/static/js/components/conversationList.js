
import { createElement } from "../utils/dom.js";
import { fillAvatar } from "../utils/avatar.js";


// Creates a safe Facebook Messenger Inbox link.
export function createMessengerLink(url) {
    if (!url) {
        return null;
    }

    try {
        const parsedUrl = new URL(url, "https://www.facebook.com");

        const allowedHosts = [
            "facebook.com",
            "www.facebook.com",
            "business.facebook.com",
            "m.me",
        ];

        if (!allowedHosts.includes(parsedUrl.hostname)) {
            return null;
        }

        const link = createElement(
            "a",
            "conversation-inbox-link messenger-inbox-link",
            "Open Inbox"
        );

        link.href = parsedUrl.href;
        link.target = "_blank";
        link.rel = "noopener noreferrer";

        // Prevent selecting the conversation when clicking the link.
        link.addEventListener("click", (event) => {
            event.stopPropagation();
        });

        return link;

    } catch {
        return null;
    }
}


// Creates the channel badge.
function createChannelBadge(channel) {
    const normalizedChannel = (channel || "").toLowerCase();

    const isMessenger = normalizedChannel === "messenger";

    return createElement(
        "span",
        `conversation-channel ${
            isMessenger ? "messenger-channel" : "whatsapp-channel"
        }`,
        isMessenger ? "Messenger" : "WhatsApp"
    );
}


// Creates one conversation item in the sidebar.
export function createConversationItem(
    conversation,
    {
        selected = false,
        onSelect,
    } = {}
) {
    const item = createElement(
        "div",
        `conversation${selected ? " active" : ""}`
    );

    // Store the conversation ID for later selection highlighting.
    item.dataset.conversationId = conversation.id;

    // Make the item keyboard accessible.
    item.setAttribute("role", "button");
    item.setAttribute("tabindex", "0");

    const displayName =
        conversation.customer_name || conversation.phone || "Unknown";

    const avatar = createElement("div", "conversation-avatar");
    fillAvatar(avatar, conversation.customer_name);
    avatar.setAttribute("aria-hidden", "true");

    const body = createElement("div", "conversation-body");

    // Customer name and channel.
    const nameRow = createElement(
        "div",
        "conversation-name-row"
    );

    const name = createElement(
        "span",
        "conversation-name",
        displayName
    );

    const channelBadge = createChannelBadge(conversation.channel);

    nameRow.append(name, channelBadge);

    // Customer phone number.
    const phone = createElement(
        "div",
        "conversation-phone",
        conversation.customer_name ? (conversation.phone || "") : ""
    );

    // Last message preview.
    const lastMessage = createElement(
        "div",
        "conversation-last",
        conversation.last_message || ""
    );

    body.append(nameRow, phone, lastMessage);
    item.append(avatar, body);

    // Add Facebook Inbox link for Messenger conversations.
    if (conversation.channel === "messenger") {
        const inboxLink = createMessengerLink(
            conversation.messenger_link
        );

        if (inboxLink) {
            body.appendChild(inboxLink);
        }
    }

    // Notify the parent module when a conversation is selected.
    const select = () => {
        if (typeof onSelect === "function") {
            onSelect(conversation);
        }
    };

    item.addEventListener("click", select);

    // Support Enter and Space keyboard interaction.
    item.addEventListener("keydown", (event) => {
        if (event.key === "Enter" || event.key === " ") {
            event.preventDefault();
            select();
        }
    });

    return item;
}
