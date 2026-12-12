
import requests

from datetime import datetime, timezone
from pathlib import Path

from flask import current_app

from src.extensions import db
from src.services.messaging.adapters import AdapterRegistry
from src.services.messaging.base_message import BaseMessage
from src.services.messaging.message_handler import MessageHandler


def _extract_external_message_id(result):
    """Extract the platform message ID from an API response."""

    if not isinstance(result, dict):
        return None

    message_id = result.get("message_id") or result.get("id")

    if isinstance(message_id, str):
        return message_id

    if isinstance(message_id, dict):
        return (
            message_id.get("_serialized")
            or message_id.get("id")
        )

    messages = result.get("messages")

    if isinstance(messages, list) and messages:
        first_message = messages[0]

        if isinstance(first_message, dict):
            message_id = first_message.get("id")

            if isinstance(message_id, str):
                return message_id

            if isinstance(message_id, dict):
                return (
                    message_id.get("_serialized")
                    or message_id.get("id")
                )

    return None


def _create_outgoing_message(conversation, body, attachment=None):
    """Build a normalized outgoing message."""

    return BaseMessage(
        channel=conversation.channel,
        external_message_id=None,
        external_chat_id=conversation.external_chat_id,
        direction="outgoing",
        origin="agent",
        message_type="text" if not attachment else "file",
        body=body,
        timestamp=datetime.now(timezone.utc),
        attachment=attachment,
    )


def _get_failure_status(error):
    """
    Determine whether the platform definitely rejected the request
    or whether the delivery result is unknown.
    """

    if isinstance(error, requests.exceptions.HTTPError):
        response = error.response

        if response is not None:
            if 400 <= response.status_code < 500:
                return "failed"

            if response.status_code >= 500:
                return "unknown"

    if isinstance(
        error,
        (
            requests.exceptions.Timeout,
            requests.exceptions.ConnectionError,
            requests.exceptions.RequestException,
        ),
    ):
        return "unknown"

    if isinstance(error, (ValueError, FileNotFoundError)):
        return "failed"

    return "unknown"


def _handle_send_error(
    saved_message,
    channel,
    error,
    error_message,
):
    """Update the message status after a sending error."""

    status = _get_failure_status(error)

    current_app.logger.exception(
        "Failed to send %s message. Message ID: %s",
        channel,
        saved_message.id,
    )

    try:
        MessageHandler.update_status(
            message_id=saved_message.id,
            status=status,
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Could not update status for message %s",
            saved_message.id,
        )

    return {
        "success": False,
        "message_id": saved_message.id,
        "status": status,
        "error": error_message,
    }, 502


def _get_adapter(channel):
    """Return the adapter registered for the given channel."""

    try:
        return AdapterRegistry.get_adapter(channel)

    except Exception:
        current_app.logger.exception(
            "Could not get adapter for channel %s",
            channel,
        )

        return None


def _save_pending_message(conversation, body, attachment=None):
    """Create and persist an outgoing message with pending status."""

    normalized_message = _create_outgoing_message(
        conversation=conversation,
        body=body,
        attachment=attachment,
    )

    return MessageHandler.process(
        normalized_message,
        status="pending",
    )


def _save_and_send_media(
    conversation,
    attachment,
    body=None,
    voice=False,
):
    """Persist an outgoing media message and send it through its adapter."""

    channel = conversation.channel

    adapter = _get_adapter(channel)

    if adapter is None:
        return {
            "success": False,
            "error": "Messaging channel is not available",
        }, 400

    # Save the attachment and pending message first.
    try:
        saved_message = _save_pending_message(
            conversation=conversation,
            body=body,
            attachment=attachment,
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Could not save pending %s media message",
            channel,
        )

        return {
            "success": False,
            "error": "Could not save media message",
        }, 500

    # Send the saved media file through the channel adapter.
    try:
        file_path = (
            Path(current_app.static_folder)
            / saved_message.media_path
        )

        mime_type = (
            attachment.mime_type or ""
        ).lower().split(";")[0].strip()

        if voice and channel == "whatsapp":
            result = adapter.send_voice(
                conversation.external_chat_id,
                str(file_path),
            )

        elif voice and channel == "messenger":
            result = adapter.send_media(
                conversation.external_chat_id,
                str(file_path),
                caption=None,
            )

        elif mime_type.startswith("image/"):
            result = adapter.send_media(
                conversation.external_chat_id,
                str(file_path),
                caption=body,
            )

        else:
            result = adapter.send_file(
                conversation.external_chat_id,
                str(file_path),
                caption=body,
            )

        external_message_id = _extract_external_message_id(result)

        MessageHandler.update_status(
            message_id=saved_message.id,
            status="sent",
            external_message_id=external_message_id,
        )

        return {
            "success": True,
            "message_id": saved_message.id,
            "external_message_id": external_message_id,
            "status": "sent",
        }, 200

    except Exception as error:
        return _handle_send_error(
            saved_message=saved_message,
            channel=channel,
            error=error,
            error_message=(
                "Failed to send voice message"
                if voice
                else "Failed to send media"
            ),
        )


def send_text(conversation, text):
    """Persist and send an outgoing text message."""

    adapter = _get_adapter(conversation.channel)

    if adapter is None:
        return {
            "success": False,
            "error": "Messaging channel is not available",
        }, 400

    try:
        saved_message = _save_pending_message(
            conversation=conversation,
            body=text,
        )

    except Exception:
        db.session.rollback()

        current_app.logger.exception(
            "Could not save pending %s message",
            conversation.channel,
        )

        return {
            "success": False,
            "error": "Could not save message",
        }, 500

    try:
        result = adapter.send_text(
            conversation.external_chat_id,
            text,
        )

        external_message_id = _extract_external_message_id(result)

        MessageHandler.update_status(
            message_id=saved_message.id,
            status="sent",
            external_message_id=external_message_id,
        )

        return {
            "success": True,
            "message_id": saved_message.id,
            "external_message_id": external_message_id,
            "status": "sent",
        }, 200

    except Exception as error:
        return _handle_send_error(
            saved_message=saved_message,
            channel=conversation.channel,
            error=error,
            error_message="Failed to send message",
        )


def send_media(conversation, attachment, body=None):
    """Persist and send an outgoing file or media attachment."""

    return _save_and_send_media(
        conversation=conversation,
        attachment=attachment,
        body=body,
    )


def send_voice(conversation, attachment):
    """Persist and send an outgoing voice message."""

    return _save_and_send_media(
        conversation=conversation,
        attachment=attachment,
        voice=True,
    )
