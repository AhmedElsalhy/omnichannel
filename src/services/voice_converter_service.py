
"""Convert browser-recorded audio into platform-compatible audio formats."""

import shutil
import subprocess


class VoiceConversionError(Exception):
    """Raised when voice audio cannot be converted."""


def _get_ffmpeg_path() -> str:
    ffmpeg_path = shutil.which("ffmpeg")

    if not ffmpeg_path:
        raise VoiceConversionError(
            "FFmpeg is not installed or is not available in PATH"
        )

    return ffmpeg_path


def _run_ffmpeg(
    ffmpeg_path: str,
    command: list[str],
    audio_data: bytes,
) -> bytes:
    """Run FFmpeg with in-memory input/output and return encoded bytes."""
    try:
        result = subprocess.run(
            [ffmpeg_path, *command],
            input=audio_data,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
            timeout=60,
        )
    except subprocess.TimeoutExpired as error:
        raise VoiceConversionError("Audio conversion timed out") from error
    except OSError as error:
        raise VoiceConversionError("Could not start FFmpeg") from error

    if result.returncode != 0 or not result.stdout:
        details = result.stderr.decode("utf-8", errors="replace").strip()
        raise VoiceConversionError(
            details or "FFmpeg could not convert the voice recording"
        )

    return result.stdout


def _decode_to_wav(
    ffmpeg_path: str,
    audio_data: bytes,
) -> bytes:
    """Decode the source audio into clean mono PCM WAV."""
    command = [
        "-hide_banner",
        "-loglevel", "error",
        "-i", "pipe:0",
        "-map", "0:a:0",
        "-map_metadata", "-1",
        "-vn",
        "-ac", "1",
        "-ar", "48000",
        "-c:a", "pcm_s16le",
        "-f", "wav",
        "pipe:1",
    ]

    return _run_ffmpeg(ffmpeg_path, command, audio_data)


def convert_to_ogg_opus(audio_data: bytes) -> bytes:
    """Convert browser audio into WhatsApp-compatible OGG/Opus."""
    if not audio_data:
        raise ValueError("Voice recording is empty")

    ffmpeg_path = _get_ffmpeg_path()
    wav_data = _decode_to_wav(ffmpeg_path, audio_data)

    command = [
        "-hide_banner",
        "-loglevel", "error",
        "-f", "wav",
        "-i", "pipe:0",
        "-map", "0:a:0",
        "-map_metadata", "-1",
        "-vn",
        "-ac", "1",
        "-ar", "48000",
        "-c:a", "libopus",
        "-b:a", "32k",
        "-vbr", "on",
        "-compression_level", "10",
        "-frame_duration", "20",
        "-application", "voip",
        "-f", "ogg",
        "pipe:1",
    ]

    ogg_data = _run_ffmpeg(ffmpeg_path, command, wav_data)

    if not ogg_data.startswith(b"OggS"):
        raise VoiceConversionError("FFmpeg output is not a valid OGG container")

    return ogg_data


def convert_to_mp3(audio_data: bytes) -> bytes:
    """Convert browser audio into an MP3 audio attachment for Messenger."""
    if not audio_data:
        raise ValueError("Voice recording is empty")

    ffmpeg_path = _get_ffmpeg_path()
    wav_data = _decode_to_wav(ffmpeg_path, audio_data)

    command = [
        "-hide_banner",
        "-loglevel", "error",
        "-f", "wav",
        "-i", "pipe:0",
        "-map", "0:a:0",
        "-map_metadata", "-1",
        "-vn",
        "-ac", "1",
        "-ar", "44100",
        "-c:a", "libmp3lame",
        "-b:a", "64k",
        "-f", "mp3",
        "pipe:1",
    ]

    mp3_data = _run_ffmpeg(ffmpeg_path, command, wav_data)

    if not mp3_data:
        raise VoiceConversionError("FFmpeg produced an empty MP3 file")

    return mp3_data
