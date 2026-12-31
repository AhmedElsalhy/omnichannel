import json
import logging
import mimetypes

from pathlib import Path
from urllib.parse import urlparse

import requests

from src.helpers.config import get_settings
from src.services.messaging.media_service import MAX_MEDIA_SIZE


META_GRAPH_API = "https://graph.facebook.com/v26.0"
REQUEST_TIMEOUT = 20

logger = logging.getLogger(__name__)


def _get_credentials(require_page_id=False):
    """Returns the configured Page Access Token and optionally the Page ID."""

    settings = get_settings()

    token = settings.META_PAGE_ACCESS_TOKEN
    page_id = settings.META_PAGE_ID

    if not token:
        raise ValueError("Missing Meta Page Access Token")

    if require_page_id and not page_id:
        raise ValueError("Missing Meta Page ID")

    return token, page_id


def _request(method, endpoint, *, params=None, json=None):
    """Sends an authenticated request to the Meta Graph API."""

    token, _ = _get_credentials()

    # Token goes in the Authorization header, never the URL, so it cannot
    # leak into logs or error messages that include the request URL.
    response = requests.request(
        method=method,
        url=f"{META_GRAPH_API}/{endpoint.lstrip('/')}",
        params=params,
        headers={"Authorization": f"Bearer {token}"},
        json=json,
        timeout=REQUEST_TIMEOUT,
    )

    if not response.ok:
        # Meta's error body says why (bad PSID, outside 24h window, ...).
        logger.error(
            "Meta Graph API %s %s failed: %s %s",
            method, endpoint, response.status_code, response.text[:1000],
        )
    response.raise_for_status()

    return response.json()


def get_profile(psid):
    """Fetches the customer's basic profile information using the PSID."""

    return _request(
        "GET",
        psid,
        params={
            "fields": "first_name,last_name",
        },
    )


def send_message(psid, text):
    """Sends a text message to a customer through Facebook Messenger."""

    _, page_id = _get_credentials(require_page_id=True)

    return _request(
        "POST",
        f"{page_id}/messages",
        json={
            "recipient": {
                "id": psid,
            },
            "message": {
                "text": text,
            },
            "messaging_type": "RESPONSE",
        },
    )


def _get_attachment_type(mime_type):
    """Maps a MIME type to a Messenger attachment type."""

    mime_type = (mime_type or "").lower().split(";")[0].strip()

    if mime_type.startswith("image/"):
        return "image"

    if mime_type.startswith("video/"):
        return "video"

    if mime_type.startswith("audio/"):
        return "audio"

    return "file"


def _upload_attachment(file_path, attachment_type, mime_type):
    """
    Uploads a local file to Messenger's attachment store.

    Returns the reusable attachment ID.
    """

    token, _ = _get_credentials()

    file_path = Path(file_path)

    if not file_path.is_file():
        raise FileNotFoundError(
            f"Attachment file not found: {file_path}"
        )

    file_size = file_path.stat().st_size

    if file_size <= 0:
        raise ValueError("Cannot send an empty attachment")

    if file_size > MAX_MEDIA_SIZE:
        raise ValueError(
            "Messenger attachment exceeds the 20 MB limit"
        )

    message_data = {
        "attachment": {
            "type": attachment_type,
            "payload": {
                "is_reusable": True,
            },
        },
    }

    mime_type = (
        mime_type
        or mimetypes.guess_type(file_path.name)[0]
        or "application/octet-stream"
    )

    url = f"{META_GRAPH_API}/me/message_attachments"

    with file_path.open("rb") as file:
        response = requests.post(
            url,
            params={
                "access_token": token,
            },
            data={
                "message": json.dumps(message_data),
            },
            files={
                "filedata": (
                    file_path.name,
                    file,
                    mime_type,
                ),
            },
            timeout=REQUEST_TIMEOUT,
        )

    response.raise_for_status()

    result = response.json()
    attachment_id = result.get("attachment_id")

    if not attachment_id:
        raise ValueError(
            "Meta did not return an attachment ID"
        )

    return attachment_id


def send_attachment(
    psid,
    file_path,
    caption=None,
):
    """
    Uploads a local file and sends it to a Messenger customer.

    A caption is sent as a separate text message after the attachment.
    """

    _, page_id = _get_credentials(require_page_id=True)

    file_path = Path(file_path)

    mime_type = (
        mimetypes.guess_type(file_path.name)[0]
        or "application/octet-stream"
    )

    attachment_type = _get_attachment_type(mime_type)

    # 1. Upload the local file to Meta.
    attachment_id = _upload_attachment(
        file_path=file_path,
        attachment_type=attachment_type,
        mime_type=mime_type,
    )

    # 2. Send the uploaded attachment to the customer.
    result = _request(
        "POST",
        f"{page_id}/messages",
        json={
            "recipient": {
                "id": psid,
            },
            "messaging_type": "RESPONSE",
            "message": {
                "attachment": {
                    "type": attachment_type,
                    "payload": {
                        "attachment_id": attachment_id,
                    },
                },
            },
        },
    )

    # 3. Messenger sends the caption as a separate text message.
    if caption:
        try:
            caption_result = send_message(psid, caption)

            result["caption_message_id"] = (
                caption_result.get("message_id")
            )

        except Exception:
            # The attachment was already accepted by Meta.
            # Do not report the entire attachment operation as failed.
            logger.exception(
                "Attachment was sent, but its caption could not be sent"
            )

    return result


def download_media(media_url):
    """
    Downloads an incoming Messenger attachment.

    The attachment URL is requested without adding the Page Access Token.
    Returns (content, mime_type).
    """

    if not isinstance(media_url, str) or not media_url.strip():
        raise ValueError("Invalid Messenger media URL")

    parsed_url = urlparse(media_url)

    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise ValueError("Messenger media URL must use HTTPS")

    with requests.get(
        media_url,
        stream=True,
        timeout=REQUEST_TIMEOUT,
    ) as response:
        response.raise_for_status()

        content_length = response.headers.get("Content-Length")

        if content_length:
            try:
                if int(content_length) > MAX_MEDIA_SIZE:
                    raise ValueError(
                        "Messenger media exceeds the 20 MB limit"
                    )
            except ValueError as exc:
                if "exceeds" in str(exc):
                    raise

                raise ValueError(
                    "Invalid media Content-Length"
                ) from exc

        content = bytearray()

        for chunk in response.iter_content(
            chunk_size=64 * 1024
        ):
            if not chunk:
                continue

            content.extend(chunk)

            if len(content) > MAX_MEDIA_SIZE:
                raise ValueError(
                    "Messenger media exceeds the 20 MB limit"
                )

        mime_type = response.headers.get("Content-Type")

        if mime_type:
            mime_type = mime_type.split(";")[0].strip().lower()

        return bytes(content), mime_type or None


def get_customer_conversation_info(psid):
    """Finds a customer's conversation by PSID.

    Returns {"name": ..., "link": ...} with either value possibly None.
    The participant name is the fallback for the User Profile API, which
    Meta gates behind Advanced Access and the Business Asset User
    Profile Access feature, so first_name/last_name often come back
    empty or forbidden for apps without that approval.
    """

    _, page_id = _get_credentials(require_page_id=True)

    data = _request(
        "GET",
        f"{page_id}/conversations",
        params={
            "user_id": psid,
            "platform": "messenger",
            "fields": "id,participants,updated_time",
        },
    )

    conversations = data.get("data", [])

    # Do not trust the user_id filter alone: if Meta ignores it, the list
    # is simply the Page's most recent conversations, and taking the
    # first entry links every customer to the latest chat. Only accept a
    # conversation whose participants actually include this PSID.
    for conversation in conversations:
        participants = (
            (conversation.get("participants") or {}).get("data") or []
        )
        for participant in participants:
            if str(participant.get("id")) == str(psid):
                # selected_item_id is the customer's Facebook user id,
                # not the PSID. Meta's conversation "link" carries it;
                # a PSID there is ignored and the inbox opens the most
                # recent chat instead.
                # Conversation ids look like "t_<facebook user id>", and
                # that numeric part is the inbox selected_item_id.
                conversation_id = str(conversation.get("id") or "")
                selected = conversation_id.removeprefix("t_")
                if selected.isdigit():
                    link = (
                        "https://business.facebook.com/latest/inbox/all/"
                        f"?asset_id={page_id}&selected_item_id={selected}"
                        f"&mailbox_id={page_id}&thread_type=FB_MESSAGE"
                    )
                else:
                    link = (
                        get_conversation_link(conversation_id)
                        if conversation_id else None
                    )
                return {
                    "name": participant.get("name") or None,
                    "link": link,
                }

    return {"name": None, "link": None}


def get_customer_conversation_link(psid):
    """Returns the Meta Inbox link for a customer's conversation."""
    return get_customer_conversation_info(psid)["link"]


def get_conversation_link(conversation_id):
    """Fetches the Meta Inbox link for an existing conversation."""

    data = _request(
        "GET",
        conversation_id,
        params={
            "fields": "id,link",
        },
    )
    return data.get("link")
