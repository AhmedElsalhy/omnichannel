
from datetime import datetime, timezone

from src.services.messaging.media_service import (
    MediaAttachment,
    MAX_MEDIA_SIZE,
)

from src.services.voice_converter_service import (
    convert_to_ogg_opus,
    convert_to_mp3,
)


def create_voice_attachment(
    file_data,
    filename,
    mime_type,
    channel,
):
    """Validate and convert a voice recording for its target channel."""

    if not file_data:
        raise ValueError("Empty voice recording")

    if len(file_data) > MAX_MEDIA_SIZE:
        raise ValueError(
            "Voice recording exceeds the 20 MB limit"
        )

    filename = filename.lower()

    mime_type = (
        mime_type or ""
    ).lower().split(";")[0].strip()

    is_ogg = (
        filename.endswith((".ogg", ".oga"))
        or mime_type in {
            "audio/ogg",
            "audio/opus",
        }
    )

    is_webm = (
        filename.endswith(".webm")
        or mime_type in {
            "audio/webm",
            "video/webm",
        }
    )

    if not (is_ogg or is_webm):
        raise ValueError(
            "Voice recording must be OGG or WebM audio"
        )

    if channel == "whatsapp":
        # WhatsApp voice notes require OGG/Opus.
        if is_webm:
            file_data = convert_to_ogg_opus(file_data)

        output_extension = "ogg"
        output_mime_type = "audio/ogg"

    elif channel == "messenger":
        # Messenger receives an MP3 audio attachment.
        file_data = convert_to_mp3(file_data)

        output_extension = "mp3"
        output_mime_type = "audio/mpeg"

    else:
        raise ValueError(
            "Voice messages are not supported for this channel"
        )

    if not file_data:
        raise ValueError(
            "Voice conversion produced an empty file"
        )

    if len(file_data) > MAX_MEDIA_SIZE:
        raise ValueError(
            "Converted voice recording exceeds the 20 MB limit"
        )

    timestamp = datetime.now(timezone.utc).timestamp()

    output_filename = (
        f"voice-note-{timestamp:.0f}.{output_extension}"
    )

    return MediaAttachment(
        content=file_data,
        filename=output_filename,
        mime_type=output_mime_type,
    )
