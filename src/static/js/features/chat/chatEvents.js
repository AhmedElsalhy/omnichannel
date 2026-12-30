
import { elements } from "../../core/dom.js";
import { state } from "../../core/state.js";

// Voice recording state.
let mediaRecorder = null;
let mediaStream = null;
let recordedChunks = [];
let previewUrl = null;
let previewFile = null;
let recordingConversationId = null;
let recordingTimer = null;

let voiceButton = null;
let stopRecordingButton = null;
let recordingIndicator = null;
let voicePreview = null;
let voiceAudio = null;
let sendVoiceButton = null;
let cancelVoiceButton = null;

// Browser-supported recording formats.
const VOICE_MIME_TYPES = [
    {
        mimeType: "audio/webm;codecs=opus",
        extension: "webm",
    },
    {
        mimeType: "audio/ogg;codecs=opus",
        extension: "ogg",
    },
];

// Callback provided by chat.js.
let sendVoiceCallback = null;

// Returns the first supported recording format.
function getSupportedVoiceFormat() {
    if (!window.MediaRecorder) {
        return null;
    }

    return VOICE_MIME_TYPES.find((format) =>
        MediaRecorder.isTypeSupported(format.mimeType)
    ) || null;
}

// Clears the currently selected file.
export function clearSelectedFile() {
    state.selectedFile = null;
    elements.fileInput.value = "";
    elements.selectedFileName.textContent = "";

    updateComposerState();
}

// Creates the clear-file button.
function createClearFileButton() {
    const existingButton = document.getElementById("clearFileButton");

    if (existingButton) {
        return existingButton;
    }

    const button = document.createElement("button");

    button.id = "clearFileButton";
    button.type = "button";
    button.textContent = "×";
    button.title = "Remove selected file";
    button.setAttribute("aria-label", "Remove selected file");

    button.addEventListener("click", clearSelectedFile);

    elements.selectedFileName.insertAdjacentElement("afterend", button);

    return button;
}

// Opens or closes the emoji picker.
function setEmojiPickerVisibility(isVisible) {
    const emojiButton = document.getElementById("emojiButton");
    const emojiPicker = document.getElementById("emojiPicker");

    if (!emojiButton || !emojiPicker) {
        return;
    }

    emojiPicker.hidden = !isVisible;
    emojiButton.setAttribute("aria-expanded", String(isVisible));
}

// Handles emoji picker events.
function setupEmojiPicker() {
    const emojiButton = document.getElementById("emojiButton");
    const emojiPicker = document.getElementById("emojiPicker");

    if (!emojiButton || !emojiPicker) {
        return;
    }

    emojiButton.addEventListener("click", () => {
        if (!state.selectedConversationId || state.isSendingMessage) {
            return;
        }

        setEmojiPickerVisibility(emojiPicker.hidden);
    });

    emojiPicker.addEventListener("emoji-click", (event) => {
        const emoji = event.detail.unicode;
        const input = elements.input;

        if (!emoji || input.disabled) {
            return;
        }

        const start = input.selectionStart ?? input.value.length;
        const end = input.selectionEnd ?? input.value.length;

        input.setRangeText(emoji, start, end, "end");
        input.focus();
    });

    document.addEventListener("keydown", (event) => {
        if (event.key === "Escape" && !emojiPicker.hidden) {
            setEmojiPickerVisibility(false);
            emojiButton.focus();
        }
    });

    document.addEventListener("click", (event) => {
        if (
            !emojiPicker.hidden &&
            !emojiPicker.contains(event.target) &&
            !emojiButton.contains(event.target)
        ) {
            setEmojiPickerVisibility(false);
        }
    });
}

// Creates the voice recording controls.
function createVoiceControls() {
    voiceButton = document.createElement("button");

    voiceButton.id = "voiceButton";
    voiceButton.type = "button";
    voiceButton.title = "Record voice note";
    voiceButton.setAttribute("aria-label", "Record voice note");

    // Microphone SVG icon.
    const microphoneIcon = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "svg"
    );

    microphoneIcon.setAttribute("viewBox", "0 0 24 24");
    microphoneIcon.setAttribute("aria-hidden", "true");
    microphoneIcon.classList.add("voice-mic-icon");

    const microphonePath = document.createElementNS(
        "http://www.w3.org/2000/svg",
        "path"
    );

    microphonePath.setAttribute(
        "d",
        "M12 14a3 3 0 0 0 3-3V5a3 3 0 0 0-6 0v6a3 3 0 0 0 3 3Zm5-3a5 5 0 0 1-10 0H5a7 7 0 0 0 6 6.93V21h2v-3.07A7 7 0 0 0 19 11h-2Z"
    );

    microphoneIcon.appendChild(microphonePath);
    voiceButton.appendChild(microphoneIcon);

    stopRecordingButton = document.createElement("button");

    stopRecordingButton.id = "stopRecordingButton";
    stopRecordingButton.type = "button";
    stopRecordingButton.textContent = "■";
    stopRecordingButton.title = "Stop recording";
    stopRecordingButton.hidden = true;

    recordingIndicator = document.createElement("span");

    recordingIndicator.id = "recordingIndicator";
    recordingIndicator.textContent = "Recording...";
    recordingIndicator.hidden = true;

    voicePreview = document.createElement("div");

    voicePreview.id = "voicePreview";
    voicePreview.className = "voice-preview";
    voicePreview.hidden = true;

    voiceAudio = document.createElement("audio");

    voiceAudio.id = "voiceAudioPreview";
    voiceAudio.controls = true;
    voiceAudio.preload = "metadata";

    sendVoiceButton = document.createElement("button");

    sendVoiceButton.id = "sendVoiceButton";
    sendVoiceButton.type = "button";
    sendVoiceButton.textContent = "Send";
    sendVoiceButton.disabled = true;

    cancelVoiceButton = document.createElement("button");

    cancelVoiceButton.id = "cancelVoiceButton";
    cancelVoiceButton.type = "button";
    cancelVoiceButton.textContent = "×";
    cancelVoiceButton.title = "Discard voice note";

    voicePreview.append(
        voiceAudio,
        sendVoiceButton,
        cancelVoiceButton
    );

    elements.form.insertBefore(voiceButton, elements.input);
    elements.form.insertBefore(stopRecordingButton, elements.input);
    elements.form.insertBefore(recordingIndicator, elements.input);
    elements.form.insertBefore(voicePreview, elements.input);

    voiceButton.addEventListener("click", startVoiceRecording);
    stopRecordingButton.addEventListener("click", stopVoiceRecording);
    cancelVoiceButton.addEventListener("click", cancelVoiceRecording);

    sendVoiceButton.addEventListener("click", async () => {
        if (
            !previewFile ||
            !recordingConversationId ||
            String(recordingConversationId) !==
                String(state.selectedConversationId)
        ) {
            cancelVoiceRecording();
            return;
        }

        if (typeof sendVoiceCallback === "function") {
            sendVoiceButton.disabled = true;

            try {
                await sendVoiceCallback({
                    file: previewFile,
                    conversationId: recordingConversationId,
                });
            } finally {
                if (previewFile) {
                    updateComposerState();
                }
            }
        }
    });
}

// Starts voice recording.
async function startVoiceRecording() {
    if (
        !state.selectedConversationId ||
        state.isSendingMessage ||
        state.selectedFile ||
        mediaRecorder
    ) {
        return;
    }

    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) {
        alert(
            "Your browser does not support audio recording. " +
            "Please use a recent version of Chrome or Edge over HTTPS."
        );
        return;
    }

    const supportedFormat = getSupportedVoiceFormat();

    if (!supportedFormat) {
        alert(
            "Your browser does not support WebM/Opus or OGG/Opus recording."
        );
        return;
    }

    try {
        recordingConversationId = state.selectedConversationId;

        mediaStream = await navigator.mediaDevices.getUserMedia({
            audio: true,
        });

        // The user may have switched conversations while permission was pending.
        if (
            String(recordingConversationId) !==
            String(state.selectedConversationId)
        ) {
            cancelVoiceRecording();
            return;
        }

        recordedChunks = [];

        mediaRecorder = new MediaRecorder(mediaStream, {
            mimeType: supportedFormat.mimeType,
        });

        mediaRecorder.addEventListener("dataavailable", (event) => {
            if (event.data && event.data.size > 0) {
                recordedChunks.push(event.data);
            }
        });

        mediaRecorder.addEventListener(
            "stop",
            () => {
                handleRecordingStopped(supportedFormat);
            },
            {
                once: true,
            }
        );

        mediaRecorder.start();

        voiceButton.hidden = true;
        stopRecordingButton.hidden = false;
        recordingIndicator.hidden = false;

        setEmojiPickerVisibility(false);

        updateComposerState();

    } catch (error) {
        console.error("Could not start voice recording:", error);

        cancelVoiceRecording();

        alert(`Could not access microphone: ${error.message}`);
    }
}

// Stops the current recording.
function stopVoiceRecording() {
    if (!mediaRecorder || mediaRecorder.state === "inactive") {
        return;
    }

    mediaRecorder.stop();

    stopRecordingButton.hidden = true;
    recordingIndicator.hidden = true;
}

// Handles the completed recording.
function handleRecordingStopped(supportedFormat) {
    if (
        !recordingConversationId ||
        String(recordingConversationId) !==
            String(state.selectedConversationId)
    ) {
        cancelVoiceRecording();
        return;
    }

    const blob = new Blob(recordedChunks, {
        type: supportedFormat.mimeType,
    });

    if (!blob.size) {
        cancelVoiceRecording();
        alert("The recording is empty.");
        return;
    }

    previewFile = new File(
        [blob],
        `voice-note-${Date.now()}.${supportedFormat.extension}`,
        {
            type: blob.type,
        }
    );

    releaseMediaStream();

    mediaRecorder = null;
    recordedChunks = [];

    previewUrl = URL.createObjectURL(previewFile);

    voiceAudio.src = previewUrl;
    voicePreview.hidden = false;
    voiceButton.hidden = true;

    sendVoiceButton.disabled = false;

    updateComposerState();
}

// Releases the microphone.
function releaseMediaStream() {
    if (mediaStream) {
        mediaStream.getTracks().forEach((track) => track.stop());
        mediaStream = null;
    }
}

// Discards recording or preview.
export function cancelVoiceRecording() {
    if (mediaRecorder && mediaRecorder.state !== "inactive") {
        mediaRecorder.stop();
    }

    releaseMediaStream();

    if (recordingTimer) {
        clearInterval(recordingTimer);
        recordingTimer = null;
    }

    if (previewUrl) {
        URL.revokeObjectURL(previewUrl);
        previewUrl = null;
    }

    if (voiceAudio) {
        voiceAudio.pause();
        voiceAudio.removeAttribute("src");
        voiceAudio.load();
    }

    mediaRecorder = null;
    recordedChunks = [];
    previewFile = null;
    recordingConversationId = null;

    if (voiceButton) {
        voiceButton.hidden = false;
    }

    if (stopRecordingButton) {
        stopRecordingButton.hidden = true;
    }

    if (recordingIndicator) {
        recordingIndicator.hidden = true;
    }

    if (voicePreview) {
        voicePreview.hidden = true;
    }

    if (sendVoiceButton) {
        sendVoiceButton.disabled = true;
    }

    updateComposerState();
}

// Updates the composer controls according to the current state.
export function updateComposerState() {
    const hasConversation = Boolean(state.selectedConversationId);

    const attachmentsAllowed =
        hasConversation &&
        !state.isSendingMessage;

    const isRecording = Boolean(
        mediaRecorder && mediaRecorder.state === "recording"
    );

    const hasVoicePreview = Boolean(previewFile);

    elements.input.disabled =
        !hasConversation ||
        state.isSendingMessage ||
        isRecording ||
        hasVoicePreview;

    elements.input.placeholder = hasConversation
        ? "Type a message..."
        : "Select a conversation first...";

    elements.sendButton.disabled =
        !hasConversation ||
        state.isSendingMessage ||
        isRecording ||
        hasVoicePreview;

    elements.attachButton.disabled =
        !attachmentsAllowed ||
        isRecording ||
        hasVoicePreview;

    elements.fileInput.disabled =
        !attachmentsAllowed ||
        isRecording ||
        hasVoicePreview;

    elements.selectedFileName.textContent =
        state.selectedFile?.name || "";

    const emojiButton = document.getElementById("emojiButton");

    if (emojiButton) {
        emojiButton.disabled =
            !hasConversation ||
            state.isSendingMessage ||
            isRecording ||
            hasVoicePreview;
    }

    const clearButton = document.getElementById("clearFileButton");

    if (clearButton) {
        clearButton.hidden = !state.selectedFile;
        clearButton.disabled = !attachmentsAllowed;
    }

    if (voiceButton) {
        voiceButton.hidden =
            !hasConversation ||
            isRecording ||
            hasVoicePreview;

        voiceButton.disabled =
            !attachmentsAllowed ||
            Boolean(state.selectedFile);
    }

    if (stopRecordingButton) {
        stopRecordingButton.disabled = !isRecording;
    }

    if (sendVoiceButton) {
        sendVoiceButton.disabled =
            !hasVoicePreview ||
            state.isSendingMessage ||
            String(recordingConversationId) !==
                String(state.selectedConversationId);
    }

    if (cancelVoiceButton) {
        cancelVoiceButton.disabled = state.isSendingMessage;
    }

    if (!hasConversation || state.isSendingMessage) {
        setEmojiPickerVisibility(false);
    }
}

// Registers all composer-related events.
export function setupChatEvents({
    onSendText,
    onSendFile,
    onSendVoice,
}) {
    sendVoiceCallback = onSendVoice;

    createClearFileButton();
    createVoiceControls();
    setupEmojiPicker();

    elements.attachButton.addEventListener("click", () => {
        if (
            !state.selectedConversationId ||
            state.isSendingMessage
        ) {
            return;
        }

        elements.fileInput.click();
    });

    elements.fileInput.addEventListener("change", () => {
        if (previewFile || mediaRecorder) {
            cancelVoiceRecording();
        }

        const file = elements.fileInput.files?.[0] || null;

        state.selectedFile = file;
        updateComposerState();
    });

    elements.form.addEventListener("submit", async (event) => {
        event.preventDefault();

        if (
            !state.selectedConversationId ||
            state.isSendingMessage
        ) {
            return;
        }

        if (state.selectedFile) {
            if (typeof onSendFile === "function") {
                await onSendFile(state.selectedFile);
            }

            return;
        }

        const message = elements.input.value.trim();

        if (!message) {
            return;
        }

        if (typeof onSendText === "function") {
            await onSendText(message);
        }
    });

    updateComposerState();
}
