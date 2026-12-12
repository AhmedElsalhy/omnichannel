
/**
 * Message attachments component.
 *
 * Handles images, videos, audio, PDF previews
 * and generic document attachments.
 */

import { createElement } from "../utils/dom.js";
import { formatFileSize } from "../utils/formatters.js";
import { getFileIcon, getMediaUrl } from "../utils/media.js";

import { openImageLightbox } from "./imageLightbox.js";

/**
 * Cache PDF thumbnails by URL.
 */
const pdfPreviewCache = new Map();

/**
 * Checks whether the attachment is a PDF.
 */
function isPdf(message) {
    const mimeType = (message.media_mime_type || "").toLowerCase();
    const filename = (message.media_filename || "").toLowerCase();

    return mimeType === "application/pdf" || filename.endsWith(".pdf");
}

/**
 * Formats seconds as mm:ss.
 */
function formatAudioTime(seconds) {
    if (!Number.isFinite(seconds) || seconds < 0) {
        return "0:00";
    }

    const minutes = Math.floor(seconds / 60);
    const remainingSeconds = Math.floor(seconds % 60);

    return `${minutes}:${String(remainingSeconds).padStart(2, "0")}`;
}

/**
 * Creates an image attachment.
 */
export function createImageAttachment(message) {
    const imageUrl = getMediaUrl(message.media_path);

    const image = createElement("img", "message-image");

    image.src = imageUrl;
    image.alt = message.media_filename || "Image attachment";
    image.loading = "lazy";

    image.addEventListener("click", () => {
        openImageLightbox(imageUrl);
    });

    return image;
}

/**
 * Creates a video attachment.
 */
export function createVideoAttachment(message) {
    const videoUrl = getMediaUrl(message.media_path);

    const video = createElement("video", "message-video");

    video.src = videoUrl;
    video.controls = true;
    video.preload = "metadata";

    return video;
}

/**
 * Creates a WhatsApp-style audio attachment.
 *
 * The native audio element is kept as the playback engine,
 * while custom controls provide the WhatsApp-like interface.
 */
export function createAudioAttachment(message) {
    const audioUrl = getMediaUrl(message.media_path);

    const container = createElement("div", "message-audio-player");

    const audio = createElement("audio", "message-audio");

    audio.src = audioUrl;
    audio.preload = "metadata";
    audio.controls = false;

    const playButton = createElement(
        "button",
        "audio-play-button",
        "▶"
    );

    playButton.type = "button";
    playButton.setAttribute("aria-label", "Play voice message");

    const waveformContainer = createElement(
        "div",
        "audio-waveform-container"
    );

    const waveform = createElement("div", "audio-waveform");

    // Decorative waveform bars.
    // These are visual indicators, not extracted audio samples.
    const waveformHeights = [
        9, 15, 21, 13, 25, 18, 11, 22, 29,
        16, 12, 24, 18, 31, 14, 22, 27, 11,
        18, 25, 14, 30, 19, 12, 23, 16, 28,
        13, 20, 25, 10, 18, 27, 14, 22, 11
    ];

    const bars = waveformHeights.map((height) => {
        const bar = createElement("span", "audio-waveform-bar");

        bar.style.height = `${height}px`;

        waveform.appendChild(bar);

        return bar;
    });

    const progress = createElement(
        "input",
        "audio-progress"
    );

    progress.type = "range";
    progress.min = "0";
    progress.max = "1000";
    progress.value = "0";
    progress.setAttribute("aria-label", "Audio progress");

    const audioInformation = createElement(
        "div",
        "audio-information"
    );

    const currentTime = createElement(
        "span",
        "audio-current-time",
        "0:00"
    );

    const duration = createElement(
        "span",
        "audio-duration",
        "0:00"
    );

    audioInformation.append(currentTime, duration);

    waveformContainer.append(waveform, progress, audioInformation);

    container.append(playButton, waveformContainer, audio);

    /**
     * Updates the play button.
     */
    function updatePlayButton(isPlaying) {
        playButton.textContent = isPlaying ? "Ⅱ" : "▶";

        playButton.setAttribute(
            "aria-label",
            isPlaying ? "Pause voice message" : "Play voice message"
        );

        container.classList.toggle("is-playing", isPlaying);
    }

    /**
     * Updates the progress and waveform.
     */
    function updateProgress() {
        const totalDuration = audio.duration;

        if (!Number.isFinite(totalDuration) || totalDuration <= 0) {
            return;
        }

        const current = audio.currentTime;
        const percentage = current / totalDuration;

        progress.value = String(Math.round(percentage * 1000));

        currentTime.textContent = formatAudioTime(current);

        const activeBars = Math.floor(percentage * bars.length);

        bars.forEach((bar, index) => {
            bar.classList.toggle("played", index < activeBars);
        });
    }

    /**
     * Loads the audio duration.
     */
    audio.addEventListener("loadedmetadata", () => {
        duration.textContent = formatAudioTime(audio.duration);
        updateProgress();

        container.classList.remove("audio-error");
    });

    /**
     * Updates the progress while playing.
     */
    audio.addEventListener("timeupdate", updateProgress);

    /**
     * Updates the interface when playback starts.
     */
    audio.addEventListener("play", () => {
        updatePlayButton(true);
    });

    /**
     * Updates the interface when playback pauses.
     */
    audio.addEventListener("pause", () => {
        updatePlayButton(false);
    });

    /**
     * Resets the player when playback ends.
     */
    audio.addEventListener("ended", () => {
        audio.currentTime = 0;
        updateProgress();
        updatePlayButton(false);
    });

    /**
     * Reports audio loading or decoding errors.
     */
    audio.addEventListener("error", () => {
        updatePlayButton(false);

        container.classList.add("audio-error");

        playButton.disabled = true;
        playButton.textContent = "!";

        playButton.setAttribute(
            "aria-label",
            "Audio could not be loaded"
        );

        console.error("Audio playback error:", {
            url: audioUrl,
            errorCode: audio.error?.code,
            errorMessage: audio.error?.message
        });
    });

    /**
     * Play / pause.
     */
    playButton.addEventListener("click", async () => {
        if (audio.paused) {
            try {
                await audio.play();
            } catch (error) {
                console.error("Audio playback failed:", error);
                updatePlayButton(false);
            }
        } else {
            audio.pause();
        }
    });

    /**
     * Seek when the user changes the progress slider.
     */
    progress.addEventListener("input", () => {
        const totalDuration = audio.duration;

        if (!Number.isFinite(totalDuration) || totalDuration <= 0) {
            return;
        }

        const percentage = Number(progress.value) / 1000;

        audio.currentTime = percentage * totalDuration;
        updateProgress();
    });

    return container;
}

/**
 * Generates a small thumbnail from the first PDF page.
 * The result is cached as a data URL.
 */
function getPdfThumbnail(fileUrl) {
    if (pdfPreviewCache.has(fileUrl)) {
        return pdfPreviewCache.get(fileUrl);
    }

    const thumbnailPromise = (async () => {
        const pdfjs = globalThis.pdfjsLib;

        if (!pdfjs) {
            throw new Error("PDF.js is unavailable.");
        }

        const pdf = await pdfjs.getDocument(fileUrl).promise;
        const page = await pdf.getPage(1);

        const baseViewport = page.getViewport({ scale: 1 });

        // Keep the thumbnail within 360 x 220 pixels.
        const maxWidth = 360;
        const maxHeight = 220;

        const scale = Math.min(
            maxWidth / baseViewport.width,
            maxHeight / baseViewport.height,
            1
        );

        const viewport = page.getViewport({ scale });

        const canvas = document.createElement("canvas");
        const context = canvas.getContext("2d");

        if (!context) {
            throw new Error("Canvas context is unavailable.");
        }

        canvas.width = Math.ceil(viewport.width);
        canvas.height = Math.ceil(viewport.height);

        await page.render({
            canvasContext: context,
            viewport
        }).promise;

        const thumbnail = canvas.toDataURL("image/jpeg", 0.8);

        // Release canvas memory after creating the thumbnail.
        canvas.width = 0;
        canvas.height = 0;

        return thumbnail;
    })();

    pdfPreviewCache.set(fileUrl, thumbnailPromise);

    // Remove failed requests so they can be retried later.
    thumbnailPromise.catch(() => {
        pdfPreviewCache.delete(fileUrl);
    });

    return thumbnailPromise;
}

/**
 * Displays the cached or newly generated PDF thumbnail.
 */
async function renderPdfPreview(previewContainer, fileUrl) {
    try {
        const thumbnailUrl = await getPdfThumbnail(fileUrl);

        // The message may have been removed while rendering.
        if (!previewContainer.isConnected) {
            return;
        }

        const image = createElement("img", "pdf-preview-image");

        image.src = thumbnailUrl;
        image.alt = "PDF first page preview";

        previewContainer.replaceChildren(image);

    } catch (error) {
        console.error("PDF preview failed:", error);

        if (previewContainer.isConnected) {
            previewContainer.textContent =
                "PDF preview could not be loaded.";
        }
    }
}

/**
 * Creates a PDF attachment.
 */
function createPdfAttachment(message) {
    const fileUrl = getMediaUrl(message.media_path);

    const attachment = createElement("div", "pdf-attachment");

    const link = createElement("a", "pdf-open-link");

    link.href = fileUrl;
    link.target = "_blank";
    link.rel = "noopener noreferrer";

    // PDF Preview
    const preview = createElement("div", "pdf-preview");

    const loading = createElement("div", "pdf-preview-loading");

    const spinner = createElement("span", "pdf-loading-spinner");

    const loadingText = createElement(
        "span",
        "",
        "Loading PDF preview..."
    );

    loading.append(spinner, loadingText);
    preview.appendChild(loading);

    // PDF File Information
    const fileCard = createElement("div", "pdf-file-card");

    const icon = createElement("span", "pdf-icon", "PDF");

    const information = createElement("div", "pdf-file-info");

    const filename = createElement(
        "span",
        "pdf-filename",
        message.media_filename || "Document.pdf"
    );

    const metadata = createElement("span", "pdf-metadata");

    const fileSize = formatFileSize(message.media_size);

    metadata.textContent = [
        "PDF document",
        fileSize
    ].filter(Boolean).join(" • ");

    information.append(filename, metadata);

    fileCard.append(icon, information);

    link.append(preview, fileCard);
    attachment.appendChild(link);

    // Render using the cached thumbnail.
    renderPdfPreview(preview, fileUrl);

    return attachment;
}

/**
 * Creates a generic document attachment.
 */
function createGenericFileAttachment(message) {
    const fileUrl = getMediaUrl(message.media_path);

    const attachment = createElement("a", "file-attachment");

    const icon = createElement(
        "span",
        "file-icon",
        getFileIcon(
            message.media_filename,
            message.media_mime_type
        )
    );

    const information = createElement(
        "div",
        "file-information"
    );

    const filename = createElement(
        "span",
        "file-name",
        message.media_filename || "Unknown file"
    );

    const metadata = createElement(
        "span",
        "file-metadata"
    );

    const fileSize = formatFileSize(message.media_size);

    metadata.textContent = [
        message.media_mime_type,
        fileSize
    ].filter(Boolean).join(" • ");

    information.append(filename, metadata);

    attachment.href = fileUrl;
    attachment.target = "_blank";
    attachment.rel = "noopener noreferrer";

    attachment.append(icon, information);

    return attachment;
}

/**
 * Main attachment factory.
 */
export function createFileAttachment(message) {
    if (isPdf(message)) {
        return createPdfAttachment(message);
    }

    return createGenericFileAttachment(message);
}
