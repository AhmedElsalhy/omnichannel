
import mimetypes
import uuid

from dataclasses import dataclass
from pathlib import Path

from flask import current_app
from werkzeug.utils import secure_filename


MAX_MEDIA_SIZE = 20 * 1024 * 1024


@dataclass(slots=True)
class MediaAttachment:
    """Represents media content before local storage."""

    content: bytes
    filename: str | None = None
    mime_type: str | None = None

    @property
    def size(self) -> int:
        return len(self.content)


class MediaService:
    """Validates and stores media attachments."""

    @staticmethod
    def _normalize_mime_type(mime_type):
        if not mime_type:
            return None

        return mime_type.split(";")[0].strip().lower()

    @staticmethod
    def _get_message_type(mime_type):
        if mime_type.startswith("image/"):
            return "image"

        if mime_type.startswith("video/"):
            return "video"

        if mime_type.startswith("audio/"):
            return "voice"

        return "file"

    @classmethod
    def save(cls, attachment, channel):
        """
        Validate and save an attachment.

        Returns metadata compatible with the Message model.
        """

        if not isinstance(attachment, MediaAttachment):
            raise TypeError("attachment must be a MediaAttachment")

        if not attachment.content:
            raise ValueError("Cannot save an empty file")

        if attachment.size > MAX_MEDIA_SIZE:
            raise ValueError("File exceeds the 20 MB limit")

        if not channel:
            raise ValueError("Channel is required")

        original_filename = secure_filename(
            attachment.filename or "attachment"
        )

        if not original_filename:
            original_filename = "attachment"

        mime_type = cls._normalize_mime_type(
            attachment.mime_type
        )

        if not mime_type:
            mime_type = (
                mimetypes.guess_type(original_filename)[0]
                or "application/octet-stream"
            )

        message_type = cls._get_message_type(mime_type)

        folder_category = {
            "image": "images",
            "video": "videos",
            "voice": "audio",
            "file": "files",
        }[message_type]

        extension = Path(original_filename).suffix

        if not extension:
            extension = mimetypes.guess_extension(mime_type) or ""

        stored_filename = f"{uuid.uuid4().hex}{extension}"

        relative_directory = Path(
            "uploads",
            channel,
            folder_category,
        )

        upload_directory = (
            Path(current_app.static_folder) / relative_directory
        )

        upload_directory.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_path = upload_directory / stored_filename

        file_path.write_bytes(attachment.content)

        return {
            "message_type": message_type,
            "media_path": (
                relative_directory / stored_filename
            ).as_posix(),
            "media_filename": original_filename,
            "media_mime_type": mime_type,
            "media_size": attachment.size,
        }
