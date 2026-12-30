"""Signature checks for inbound provider webhooks."""

import hashlib
import hmac


def verify_meta_signature(body: bytes, signature_header: str | None, app_secret: str) -> bool:
    """Verify Meta's X-Hub-Signature-256 header against the raw body."""
    if not signature_header or not signature_header.startswith("sha256="):
        return False
    expected = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature_header.removeprefix("sha256="), expected)


def verify_waha_signature(
    body: bytes,
    hmac_header: str | None,
    secret_header: str | None,
    secret: str,
) -> bool:
    """Verify a WAHA webhook.

    WAHA can sign webhooks with HMAC-SHA512 (X-Webhook-Hmac). A plain
    shared-secret header (X-Webhook-Secret) is also accepted for proxies
    that add one.
    """
    if secret_header:
        return hmac.compare_digest(secret_header, secret)
    if not hmac_header:
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha512).hexdigest()
    return hmac.compare_digest(hmac_header, expected)
