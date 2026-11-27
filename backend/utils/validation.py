"""Input Validation and Security Sanitization Utilities."""

import re
import io
from typing import Tuple
from PIL import Image
from werkzeug.utils import secure_filename

from backend.utils.errors import UnsupportedImageFormatError

MAX_UPLOAD_SIZE_BYTES = 16 * 1024 * 1024  # 16 MB limit


def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent directory traversal and injection attacks."""
    cleaned = secure_filename(filename)
    if not cleaned:
        return "uploaded_image.png"
    return cleaned


def validate_image_bytes(file_bytes: bytes) -> Image.Image:
    """Validate that byte stream is a legitimate, parseable image.
    
    Verifies actual image content rather than trusting client MIME types.
    """
    if len(file_bytes) > MAX_UPLOAD_SIZE_BYTES:
        raise ValueError(f"Uploaded file exceeds maximum size of {MAX_UPLOAD_SIZE_BYTES // (1024 * 1024)} MB.")

    if len(file_bytes) < 8:
        raise ValueError("Uploaded file is too small to be a valid image.")

    try:
        # Load and verify structure
        img = Image.open(io.BytesIO(file_bytes))
        img.verify()  # Verifies file integrity
        # Re-open because verify() closes or alters internal state
        img = Image.open(io.BytesIO(file_bytes))
        img.load()
        return img
    except Exception as e:
        raise UnsupportedImageFormatError(f"Corrupted or invalid image file: {str(e)}")


def validate_hex_32bytes(hex_str: str) -> str:
    """Validate 32-byte hexadecimal identifier (64 chars, optional 0x prefix)."""
    clean = hex_str.strip().lower()
    if clean.startswith("0x"):
        clean = clean[2:]
    if len(clean) != 64 or not re.fullmatch(r"[0-9a-f]{64}", clean):
        raise ValueError("Invalid identifier: expected a 64-character hexadecimal string (32 bytes).")
    return "0x" + clean
