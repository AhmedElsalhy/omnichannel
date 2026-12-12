// Sends an HTTP request and handles the response.
//
// This function:
// 1. Sends the request using fetch().
// 2. Handles network errors.
// 3. Reads JSON or text responses.
// 4. Throws an error when the server returns an unsuccessful status.
export async function request(url, options = {}) {

    let response;

    // Send the HTTP request.
    try {
        response = await fetch(url, options);

    } catch (error) {

        // This usually means the server is unavailable
        // or the browser could not establish a connection.
        throw new Error(
            `Network error: ${error.message || "Unable to connect to server."}`
        );
    }


    // Determine the response content type.
    const contentType = response.headers.get("content-type") || "";

    let data = null;


    // Parse JSON responses.
    if (contentType.includes("application/json")) {

        try {
            data = await response.json();

        } catch {
            throw new Error("Server returned invalid JSON.");
        }

    } else {

        // Read non-JSON responses as plain text.
        data = await response.text();
    }


    // HTTP errors include statuses such as 400, 404 and 500.
    if (!response.ok) {

        // Try to extract a useful error message from the server.
        const message =
            typeof data === "object" && data !== null
                ? data.error || data.message
                : data;

        throw new Error(
            message || `Request failed with status ${response.status}.`
        );
    }


    // Return the parsed response to the caller.
    return data;
}


// Helper function for GET requests.
//
// Example:
// get("/conversations")
export function get(url, options = {}) {

    return request(url, {
        ...options,
        method: "GET",
    });
}


// Helper function for POST requests.
//
// Supports both JSON objects and FormData.
//
// JSON is used for text messages.
// FormData is used for file uploads.
export function post(url, body, options = {}) {

    const isFormData = body instanceof FormData;

    return request(url, {

        ...options,

        method: "POST",

        // FormData must be sent directly.
        // Other objects are converted to JSON.
        body: isFormData
            ? body
            : JSON.stringify(body),

        headers: {
            ...(isFormData
                ? {}
                : { "Content-Type": "application/json" }),

            ...options.headers,
        },
    });
}
