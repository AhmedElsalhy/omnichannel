// Builds avatar content for a contact.
//
// Platforms do not always provide a display name (a WhatsApp pushname can
// be missing, a Messenger profile lookup can fail). In that case the
// avatar falls back to a generic person icon instead of a meaningless
// character such as "+" from a phone number.
export function avatarInitials(name) {
    const words = String(name || "")
        .trim()
        .split(/\s+/)
        .filter((word) => /\p{L}/u.test(word));

    if (!words.length) {
        return null;
    }

    const first = [...words[0]].find((ch) => /\p{L}/u.test(ch));
    const last = words.length > 1
        ? [...words[words.length - 1]].find((ch) => /\p{L}/u.test(ch))
        : "";

    return (first + (last || "")).toUpperCase();
}

export function fillAvatar(element, name) {
    const initials = avatarInitials(name);

    if (initials) {
        element.textContent = initials;
        return;
    }

    element.innerHTML =
        '<svg viewBox="0 0 24 24" width="55%" height="55%" fill="none" ' +
        'stroke="currentColor" stroke-width="1.8" stroke-linecap="round" ' +
        'aria-hidden="true"><circle cx="12" cy="8" r="4"/>' +
        '<path d="M4.5 20.5c1.2-3.4 4-5 7.5-5s6.3 1.6 7.5 5"/></svg>';
}
