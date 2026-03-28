from __future__ import annotations

import mimetypes

from django.conf import settings
from django.core.exceptions import ValidationError


DEFAULT_EVIDENCE_MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25MB per file
DEFAULT_SUSPECT_IMAGE_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10MB per file

EVIDENCE_ALLOWED_MIME_PREFIXES = (
    'image/',
    'video/',
    'audio/',
)
EVIDENCE_ALLOWED_MIME_TYPES = {
    'application/pdf',
    'text/plain',
    'application/msword',
    'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
    'application/vnd.ms-excel',
    'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    'application/vnd.ms-powerpoint',
    'application/vnd.openxmlformats-officedocument.presentationml.presentation',
}


def _detect_mime_type(uploaded_file) -> str | None:
    content_type = getattr(uploaded_file, 'content_type', None)
    if content_type and content_type != 'application/octet-stream':
        return content_type

    guessed, _ = mimetypes.guess_type(getattr(uploaded_file, 'name', '') or '')
    if guessed:
        return guessed

    try:
        import magic  # type: ignore
    except Exception:
        magic = None

    if magic is None:
        return content_type

    try:
        pos = uploaded_file.tell() if hasattr(uploaded_file, 'tell') else None
        head = uploaded_file.read(2048)
        if pos is not None and hasattr(uploaded_file, 'seek'):
            uploaded_file.seek(pos)
        return magic.from_buffer(head, mime=True)
    except Exception:
        return content_type


def _max_bytes(name: str, default: int) -> int:
    return int(getattr(settings, name, default))


def validate_evidence_uploaded_file(uploaded_file) -> None:
    max_bytes = _max_bytes('CRIME_EVIDENCE_MAX_UPLOAD_BYTES', DEFAULT_EVIDENCE_MAX_UPLOAD_BYTES)
    size = getattr(uploaded_file, 'size', None)
    if size is not None and size > max_bytes:
        raise ValidationError(
            f'File "{uploaded_file.name}" is too large. Max size is {max_bytes // (1024 * 1024)}MB.',
        )

    mime = _detect_mime_type(uploaded_file)
    if not mime:
        raise ValidationError(f'File "{uploaded_file.name}" has an unknown file type.')

    if mime in EVIDENCE_ALLOWED_MIME_TYPES:
        return
    if any(mime.startswith(prefix) for prefix in EVIDENCE_ALLOWED_MIME_PREFIXES):
        return

    raise ValidationError(f'File "{uploaded_file.name}" is not an allowed file type ({mime}).')


def validate_suspect_image_uploaded_file(uploaded_file) -> None:
    max_bytes = _max_bytes('CRIME_SUSPECT_IMAGE_MAX_UPLOAD_BYTES', DEFAULT_SUSPECT_IMAGE_MAX_UPLOAD_BYTES)
    size = getattr(uploaded_file, 'size', None)
    if size is not None and size > max_bytes:
        raise ValidationError(
            f'Image "{uploaded_file.name}" is too large. Max size is {max_bytes // (1024 * 1024)}MB.',
        )

    mime = _detect_mime_type(uploaded_file)
    if not mime or not mime.startswith('image/'):
        raise ValidationError(f'Image "{uploaded_file.name}" must be an image file.')

