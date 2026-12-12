// Shared application state.
//
// This object stores values that different modules need to access.
// Instead of creating separate copies of the same state,
// all modules import and use this object.
export const state = {

    // Currently selected conversation ID.
    selectedConversationId: null,

    // Channel of the selected conversation.
    // Possible values: "whatsapp" or "messenger".
    selectedConversationChannel: null,


    // Currently selected file in the message composer.
    selectedFile: null,


    // Prevent multiple conversation loading operations.
    isLoadingConversations: false,

    // Prevent sending multiple messages simultaneously.
    isSendingMessage: false,


    // Stores the active messages request controller.
    // This will allow us to cancel an old request when
    // the user switches to another conversation.
    messagesRequestController: null,

    // Conversation ID associated with the active request.
    messagesRequestConversationId: null,


    // IDs returned by setInterval().
    // They can later be used with clearInterval().
    conversationsPollingId: null,
    messagesPollingId: null,
};
