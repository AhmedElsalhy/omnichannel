// Converts a date string into a readable local time.
//
// Example:
// "2026-11-03T10:30:00" -> "10:30 AM"
export function formatTime(dateString) {

    // Return an empty string if no date was provided.
    if (!dateString) {
        return "";
    }

    const date = new Date(dateString);

    // Check whether the date is valid.
    if (Number.isNaN(date.getTime())) {
        return "";
    }

    // Format the time according to the user's locale.
    return date.toLocaleTimeString([], {
        hour: "2-digit",
        minute: "2-digit",
    });
}


// Converts a file size in bytes into a readable format.
//
// Examples:
// 1024      -> "1.00 KB"
// 1048576   -> "1.00 MB"
export function formatFileSize(bytes) {

    // Handle missing or invalid values.
    if (bytes === null || bytes === undefined || bytes < 0) {
        return "";
    }

    // Special case for empty files.
    if (bytes === 0) {
        return "0 Bytes";
    }

    // Supported file size units.
    const units = ["Bytes", "KB", "MB", "GB"];

    // Calculate which unit should be used.
    const unitIndex = Math.min(
        Math.floor(Math.log(bytes) / Math.log(1024)),
        units.length - 1
    );

    // Convert the size into the selected unit.
    const size = bytes / Math.pow(1024, unitIndex);

    // Return the formatted result.
    return `${size.toFixed(unitIndex === 0 ? 0 : 2)} ${units[unitIndex]}`;
}
