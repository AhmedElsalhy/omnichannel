
import { initChat } from "./features/chat/chat.js";


// Application entry point.
//
// This file starts the frontend application
// after the HTML document has been loaded.

async function startApplication() {
    try {
        await initChat();

        console.log("CRM application initialized successfully.");

    } catch (error) {
        console.error("Failed to initialize CRM application:", error);
    }
}


// ES modules are deferred automatically by the browser.
// Therefore, the HTML document is already parsed here.
startApplication();
