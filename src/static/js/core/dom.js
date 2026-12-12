// Returns an HTML element by its ID.
//
// Throws an error if the element does not exist.
// This helps us detect missing HTML elements early.
function getElement(id) {
    const element = document.getElementById(id);

    if (!element) {
        throw new Error(`Required DOM element not found: #${id}`);
    }

    return element;
}


// References to the main HTML elements used by the application.
//
// These elements are retrieved once when this module is loaded.
export const elements = {
    conversationList: getElement("conversationList"),
    messagesBox: getElement("messagesBox"),
    form: getElement("form"),
    input: getElement("input"),
    sendButton: getElement("sendButton"),
    fileInput: getElement("fileInput"),
    attachButton: getElement("attachButton"),
    selectedFileName: getElement("selectedFileName"),
};


// Creates the chat header if it does not already exist.
//
// The header is inserted immediately before the messages container.
// This keeps the header creation logic in one place.
export function createChatHeader() {

    // Reuse the existing header if it was already created.
    let header = document.getElementById("chatHeader");

    if (header) {
        return header;
    }

    // Create a new header element.
    header = document.createElement("div");

    header.id = "chatHeader";
    header.className = "chat-header";

    // Insert the header before the messages container.
    elements.messagesBox.before(header);

    return header;
}


// Create the header once and export its reference.
// Other modules can use it to display conversation information.
export const chatHeader = createChatHeader();
