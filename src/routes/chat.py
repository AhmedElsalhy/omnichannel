
from flask import Blueprint, request, jsonify, current_app
from flask_login import login_required

from src.models.conversation_model import ConversationModel
from src.models.message_model import MessageModel

from src.services.messaging.media_service import (
    MediaAttachment,
    MAX_MEDIA_SIZE,
)

from src.services.voice_converter_service import VoiceConversionError

from src.services.chat_service import (
    send_text,
    send_media,
    send_voice,
)

from src.services.voice_service import create_voice_attachment


chat_bp = Blueprint("chat", __name__)


@chat_bp.before_request
@login_required
def require_login():
    """The inbox exposes customer data, so every route needs a session."""
    return None


@chat_bp.get("/conversations")
def get_conversations():
    conversations = ConversationModel.get_all_with_latest_message()

    return jsonify([
        {
            "id": conversation.id,
            "customer_name": conversation.customer.name,
            "phone": conversation.customer.phone,
            "channel": conversation.channel,
            "last_message": last_message,
            "updated_at": conversation.updated_at.isoformat(),
            "messenger_link": (
                conversation.messenger_link
                if conversation.channel == "messenger"
                else None
            ),
        }
        for conversation, last_message in conversations
    ])


@chat_bp.get("/conversations/<int:conversation_id>/messages")
def get_conversation_messages(conversation_id):
    conversation = ConversationModel.get_by_id(conversation_id)

    if not conversation:
        return jsonify({
            "error": "Conversation not found"
        }), 404

    messages = MessageModel.get_by_conversation(conversation_id)

    return jsonify([
        {
            "id": message.id,
            "body": message.body,
            "direction": message.direction,
            "origin": message.origin,
            "message_type": message.message_type,
            "media_path": message.media_path,
            "media_filename": message.media_filename,
            "media_mime_type": message.media_mime_type,
            "media_size": message.media_size,
            "status": message.status,
            "created_at": message.created_at.isoformat(),
        }
        for message in messages
    ])


@chat_bp.post("/send")
def send_message():
    data = request.get_json(silent=True) or {}

    conversation_id = data.get("conversation_id")
    text = data.get("text")

    if (
        not conversation_id
        or not isinstance(text, str)
        or not text.strip()
    ):
        return jsonify({
            "error": "conversation_id and text are required"
        }), 400

    conversation = ConversationModel.get_by_id(conversation_id)

    if not conversation:
        return jsonify({
            "error": "Conversation not found"
        }), 404

    if not conversation.external_chat_id:
        return jsonify({
            "error": "Conversation has no external chat ID"
        }), 400

    result, status_code = send_text(
        conversation=conversation,
        text=text.strip(),
    )

    return jsonify(result), status_code


@chat_bp.post("/send-file")
def send_file_message():
    conversation_id = request.form.get("conversation_id")
    caption = request.form.get("caption", "").strip()
    uploaded_file = request.files.get("file")

    if not conversation_id or not uploaded_file:
        return jsonify({
            "error": "conversation_id and file are required"
        }), 400

    if not uploaded_file.filename:
        return jsonify({
            "error": "Invalid filename"
        }), 400

    conversation = ConversationModel.get_by_id(conversation_id)

    if not conversation:
        return jsonify({
            "error": "Conversation not found"
        }), 404

    if conversation.channel not in {"whatsapp", "messenger"}:
        return jsonify({
            "error": "File sending is not supported for this channel"
        }), 400

    if not conversation.external_chat_id:
        return jsonify({
            "error": "Conversation has no external chat ID"
        }), 400

    file_data = uploaded_file.read()

    if not file_data:
        return jsonify({
            "error": "Empty file"
        }), 400

    if len(file_data) > MAX_MEDIA_SIZE:
        return jsonify({
            "error": "File exceeds the 20 MB limit"
        }), 413

    attachment = MediaAttachment(
        content=file_data,
        filename=uploaded_file.filename,
        mime_type=uploaded_file.mimetype,
    )

    result, status_code = send_media(
        conversation=conversation,
        attachment=attachment,
        body=caption or None,
    )

    return jsonify(result), status_code


@chat_bp.post("/send-voice")
def send_voice_message():
    conversation_id = request.form.get("conversation_id")
    uploaded_file = request.files.get("file")

    if not conversation_id or not uploaded_file:
        return jsonify({
            "error": "conversation_id and file are required"
        }), 400

    if not uploaded_file.filename:
        return jsonify({
            "error": "Invalid filename"
        }), 400

    conversation = ConversationModel.get_by_id(conversation_id)

    if not conversation:
        return jsonify({
            "error": "Conversation not found"
        }), 404

    if conversation.channel not in {"whatsapp", "messenger"}:
        return jsonify({
            "error": "Voice messages are not supported for this channel"
        }), 400

    if not conversation.external_chat_id:
        return jsonify({
            "error": "Conversation has no external chat ID"
        }), 400

    file_data = uploaded_file.read()

    try:
        attachment = create_voice_attachment(
            file_data=file_data,
            filename=uploaded_file.filename,
            mime_type=uploaded_file.mimetype,
            channel=conversation.channel,
        )

    except VoiceConversionError as error:
        current_app.logger.exception(
            "Could not convert voice recording for %s",
            conversation.channel,
        )

        return jsonify({
            "error": (
                "Could not convert the voice recording. "
                "Make sure FFmpeg is installed on the Flask server."
            ),
            "details": str(error),
        }), 503

    except ValueError as error:
        status_code = (
            413
            if "20 MB limit" in str(error)
            else 400
        )

        return jsonify({
            "error": str(error)
        }), status_code

    result, status_code = send_voice(
        conversation=conversation,
        attachment=attachment,
    )

    return jsonify(result), status_code
