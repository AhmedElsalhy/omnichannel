import logging
import mimetypes
import requests
import base64

from pathlib import Path
from urllib.parse import urlparse

from src.helpers.config import get_settings

logger = logging.getLogger(__name__)


# Settings are read when a function runs (not when the file is imported),
# so there is one source of truth: helpers/config.py.
def _base_url() -> str:
    return get_settings().WAHA_BASE_URL.rstrip("/")


def _session() -> str:
    return get_settings().WAHA_SESSION


def get_waha_headers():
    api_key = get_settings().WAHA_API_KEY

    if not api_key:
        raise RuntimeError("WAHA_API_KEY is not configured")

    return {"X-Api-Key": api_key}


def send_text(chat_id, text):
    response = requests.post(
        f"{_base_url()}/api/sendText",
        headers={
            **get_waha_headers(),
            "Content-Type": "application/json",
        },
        json={
            "chatId": chat_id,
            "text": text,
            "session": _session(),
        },
        timeout=30,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()
    return response.json()


def _encode_media_file(file_path):
    path = Path(file_path)

    if not path.is_file():
        raise FileNotFoundError("Attachment file not found")

    encoded_file = base64.b64encode(
        path.read_bytes()
    ).decode("ascii")

    return path, encoded_file


def send_file(chat_id, file_path, caption=None):
    path, encoded_file = _encode_media_file(file_path)

    mime_type, _ = mimetypes.guess_type(path.name)
    mime_type = mime_type or "application/octet-stream"

    payload = {
        "chatId": chat_id,
        "session": _session(),
        "file": {
            "mimetype": mime_type,
            "filename": path.name,
            "data": encoded_file,
        },
    }

    if caption:
        payload["caption"] = caption

    response = requests.post(
        f"{_base_url()}/api/sendFile",
        headers={
            **get_waha_headers(),
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=60,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()
    return response.json()


def send_image(chat_id, file_path, caption=None):
    path, encoded_file = _encode_media_file(file_path)

    mime_type, _ = mimetypes.guess_type(path.name)
    mime_type = mime_type or "application/octet-stream"

    if not mime_type.startswith("image/"):
        raise ValueError("The attachment must be an image")

    payload = {
        "chatId": chat_id,
        "session": _session(),
        "file": {
            "mimetype": mime_type,
            "filename": path.name,
            "data": encoded_file,
        },
    }

    if caption:
        payload["caption"] = caption

    response = requests.post(
        f"{_base_url()}/api/sendImage",
        headers={
            **get_waha_headers(),
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=60,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()
    return response.json()


def send_voice(chat_id, file_path):
    path, encoded_file = _encode_media_file(file_path)

    if path.suffix.lower() != ".ogg":
        raise ValueError(
            "WhatsApp voice notes must be provided as an OGG file"
        )

    payload = {
        "chatId": chat_id,
        "session": _session(),
        "file": {
            "mimetype": "audio/ogg; codecs=opus",
            "filename": path.name,
            "data": encoded_file,
        },
    }

    response = requests.post(
        f"{_base_url()}/api/sendVoice",
        headers={
            **get_waha_headers(),
            "Content-Type": "application/json",
        },
        json=payload,
        timeout=60,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()
    return response.json()


def get_phone_by_lid(lid):
    lid_number = lid.removesuffix("@lid")

    # Current WAHA Lids API: GET /api/{session}/lids/{lid}
    # (the older /contacts/lid-to-pn route returns an empty body).
    response = requests.get(
        f"{_base_url()}/api/{_session()}/lids/{lid}",
        headers=get_waha_headers(),
        timeout=15,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()

    logger.warning("WAHA lids lookup %s -> %s %s", lid, response.status_code, response.text[:500])
    if not response.text.strip():
        return None
    data = response.json()
    phone_jid = data.get("pn")

    if not phone_jid:
        return None

    return phone_jid.removesuffix("@c.us")


def get_contact_name(chat_id):
    response = requests.get(
        f"{_base_url()}/api/contacts",
        headers=get_waha_headers(),
        params={
            "contactId": chat_id,
            "session": _session(),
        },
        timeout=15,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()

    data = response.json()

    return {
        "name": data.get("name"),
        "pushname": data.get("pushname"),
        "shortName": data.get("shortName"),
    }


def download_media(media_url):
    parsed_url = urlparse(media_url)
    media_path = parsed_url.path

    if not media_path.startswith("/api/files/"):
        raise ValueError("Unsupported WAHA media URL")

    response = requests.get(
        f"{_base_url()}{media_path}",
        headers=get_waha_headers(),
        timeout=30,
    )

    if not response.ok:
        logger.error('WAHA request failed: %s %s', response.status_code, response.text[:1000])
    response.raise_for_status()
    return response.content, response.headers.get("Content-Type")
