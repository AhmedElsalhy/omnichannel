// Creates an HTML element with an optional class and text.
//
// Example:
// createElement("p", "message-text", "Hello");
export function createElement(tagName, className = "", text = "") {

    const element = document.createElement(tagName);

    // Add CSS class when provided.
    if (className) {
        element.className = className;
    }

    // Use textContent instead of innerHTML.
    // This prevents HTML injection when displaying user content.
    if (text !== null && text !== undefined) {
        element.textContent = String(text);
    }

    return element;
}


// Removes all child elements from a container.
//
// Example:
// clearElement(elements.messagesBox);
export function clearElement(element) {
    element.replaceChildren();
}


// Updates the text content of an existing element.
//
// Example:
// setText(elements.selectedFileName, "report.pdf");
export function setText(element, text) {
    element.textContent = text ?? "";
}
