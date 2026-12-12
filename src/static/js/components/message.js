
import { createElement } from "../utils/dom.js";
import { formatTime } from "../utils/formatters.js";
import { getAttachmentType } from "../utils/media.js";

import {
    createAudioAttachment,
    createFileAttachment,
    createImageAttachment,
    createVideoAttachment
} from "./attachments.js";

/**
 * Appends message text while converting URLs into clickable links.
 */
function appendLinkedText(container, messageBody) {
    const text = String(messageBody);

    const urlRegex = /https?:\/\/[^\s<>"']+|www\.[^\s<>"']+/gi;

    let lastIndex = 0;
    let match;

    while ((match = urlRegex.exec(text)) !== null) {
        const originalUrl = match[0];

        // Remove punctuation that usually belongs to the sentence.
        const cleanUrl = originalUrl.replace(/[.,!?;:)\]}]+$/g, "");

        if (!cleanUrl) {
            continue;
        }

        // Append text before the URL.
        if (match.index > lastIndex) {
            container.appendChild(
                document.createTextNode(
                    text.slice(lastIndex, match.index)
                )
            );
        }

        // Create a clickable link.
        const link = document.createElement("a");

        link.className = "message-link";
        link.textContent = cleanUrl;
        link.href = cleanUrl.startsWith("www.")
            ? `https://${cleanUrl}`
            : cleanUrl;

        link.target = "_blank";
        link.rel = "noopener noreferrer";

        container.appendChild(link);

        // Append punctuation removed from the URL.
        const trailingText = originalUrl.slice(cleanUrl.length);

        if (trailingText) {
            container.appendChild(
                document.createTextNode(trailingText)
            );
        }

        lastIndex = match.index + originalUrl.length;
    }

    // Append remaining text after the last URL.
    if (lastIndex < text.length) {
        container.appendChild(
            document.createTextNode(text.slice(lastIndex))
        );
    }
}

// Creates the message body based on its content type.
function createMessageContent(message) {
    const container = createElement("div", "message-content");

    // Handle stickers separately.
    if (message.message_type === "sticker") {
        const sticker = createImageAttachment(message);

        sticker.classList.add("sticker-image");

        container.appendChild(sticker);

        return container;
    }

    // Handle media attachments.
    if (message.media_path) {
        const attachmentType = getAttachmentType(
            message.media_mime_type,
            message.media_filename
        );

        let attachment;

        switch (attachmentType) {
            case "image":
                attachment = createImageAttachment(message);
                break;

            case "video":
                attachment = createVideoAttachment(message);
                break;

            case "audio":
                attachment = createAudioAttachment(message);
                break;

            default:
                attachment = createFileAttachment(message);
                break;
        }

        container.appendChild(attachment);
    }

    // Display the text body when available.
    if (message.body) {
        const text = createElement("div", "message-text");

        appendLinkedText(text, message.body);

        container.appendChild(text);
    }

    return container;
}

// Creates one complete chat message element.
export function createMessageElement(message) {
    const isOutgoing = message.direction === "outgoing";
    const isSticker = message.message_type === "sticker";

    const messageElement = createElement(
        "div",
        `message ${isOutgoing ? "outgoing" : "incoming"}`
    );

    // Apply sticker styling.
    if (isSticker) {
        messageElement.classList.add("sticker-message");
    }

    // Create the message content.
    const content = createMessageContent(message);

    // Create the message timestamp.
    const timestamp = createElement(
        "span",
        "time",
        formatTime(message.created_at)
    );

    // Create the message footer.
    const footer = createElement("div", "message-footer");

    footer.appendChild(timestamp);

    // Assemble the complete message.
    messageElement.append(content, footer);

    return messageElement;
}
