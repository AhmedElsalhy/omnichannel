// Supported image file extensions.
const IMAGE_EXTENSIONS = [
    "jpg",
    "jpeg",
    "png",
    "gif",
    "webp",
];


// Supported video file extensions.
const VIDEO_EXTENSIONS = [
    "mp4",
    "mov",
    "avi",
    "webm",
];


// Supported audio file extensions.
const AUDIO_EXTENSIONS = [
    "mp3",
    "wav",
    "ogg",
    "m4a",
    "aac",
];


// Icons used for different document types.
const FILE_ICONS = {
    pdf: "📕",
    doc: "📘",
    docx: "📘",
    xls: "📗",
    xlsx: "📗",
    ppt: "📙",
    pptx: "📙",
    zip: "🗜️",
    rar: "🗜️",
    txt: "📄",
};


// Extracts the file extension from a filename.
//
// Example:
// "report.pdf" -> "pdf"
function getExtension(filename = "") {

    return filename
        .split(".")
        .pop()
        .toLowerCase();
}


// Converts a stored media path into a URL.
//
// Example:
// "uploads/image.jpg" -> "/media/image.jpg" (login required)
export function getMediaUrl(path) {

    if (!path) {
        return "";
    }

    // Normalize Windows and Unix path separators.
    const normalizedPath = String(path)
        .replace(/\\/g, "/")
        .replace(/^\/+/, "");

    // Encode each path segment separately.
    const encodedPath = normalizedPath
        .split("/")
        .map((segment) => encodeURIComponent(segment))
        .join("/");

    if (normalizedPath.startsWith("uploads/")) {
        return `/media/${encodedPath.slice("uploads/".length)}`;
    }

    return `/static/${encodedPath}`;
}


// Determines the attachment type using MIME type and extension.
//
// MIME type is preferred when available.
// File extension is used as a fallback.
export function getAttachmentType(mimeType = "", filename = "") {

    const mime = mimeType.toLowerCase();
    const extension = getExtension(filename);


    // Check for images.
    if (
        mime.startsWith("image/") ||
        IMAGE_EXTENSIONS.includes(extension)
    ) {
        return "image";
    }


    // Check for videos.
    if (
        mime.startsWith("video/") ||
        VIDEO_EXTENSIONS.includes(extension)
    ) {
        return "video";
    }


    // Check for audio.
    if (
        mime.startsWith("audio/") ||
        AUDIO_EXTENSIONS.includes(extension)
    ) {
        return "audio";
    }


    // Anything not recognized is treated as a document.
    return "document";
}


// Returns an icon based on the file extension.
//
// Example:
// getFileIcon("report.pdf") -> "📕"
export function getFileIcon(filename = "", mimeType = "") {

    const extension = getExtension(filename);

    // Explicit PDF check.
    if (
        mimeType.toLowerCase() === "application/pdf" ||
        extension === "pdf"
    ) {
        return FILE_ICONS.pdf;
    }

    // Return the matching icon or a generic attachment icon.
    return FILE_ICONS[extension] || "📎";
}
