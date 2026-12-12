import { createElement } from "../utils/dom.js";


// Stores the currently active lightbox element.
let lightbox = null;


// Creates the lightbox only once.
function createLightbox() {
    if (lightbox) {
        return lightbox;
    }

    // Main overlay.
    lightbox = createElement("div", "image-lightbox");

    // Image displayed inside the overlay.
    const image = createElement("img");

    image.alt = "Full-size attachment";

    // Close button.
    const closeButton = createElement(
        "button",
        "lightbox-close",
        "×"
    );

    closeButton.type = "button";
    closeButton.setAttribute("aria-label", "Close image preview");

    // Clicking the close button closes the lightbox.
    closeButton.addEventListener("click", closeLightbox);

    // Clicking the dark overlay closes the lightbox.
    // Clicking the image itself does not close it.
    lightbox.addEventListener("click", (event) => {
        if (event.target === lightbox) {
            closeLightbox();
        }
    });

    lightbox.append(closeButton, image);

    document.body.appendChild(lightbox);

    return lightbox;
}


// Opens the lightbox with the selected image URL.
export function openImageLightbox(imageUrl) {
    const overlay = createLightbox();

    const image = overlay.querySelector("img");

    image.src = imageUrl;

    overlay.classList.add("active");

    document.addEventListener("keydown", handleEscapeKey);
}


// Closes the lightbox.
export function closeLightbox() {
    if (!lightbox) {
        return;
    }

    lightbox.classList.remove("active");

    const image = lightbox.querySelector("img");

    // Remove the image source after closing.
    // This prevents the browser from keeping an unnecessary image active.
    image.removeAttribute("src");

    document.removeEventListener("keydown", handleEscapeKey);
}


// Handles the Escape key.
function handleEscapeKey(event) {
    if (event.key === "Escape") {
        closeLightbox();
    }
}
