"""Image Steganography Engine for StegoChain.

Implements robust 1-bit LSB (Least Significant Bit) steganography over RGB channels of lossless PNG images.
Preserves the alpha channel intact in RGBA images to prevent visual transparency artifacts.
Encodes a 10-byte versioned header:
  - 6 bytes magic marker: b'STEG01'
  - 4 bytes unsigned big-endian integer: payload length in bytes
"""

import io
from typing import Tuple, Union
from PIL import Image
import numpy as np

from backend.utils.errors import (
    StegoCapacityError,
    StegoHeaderError,
    StegoCorruptedPayloadError,
    UnsupportedImageFormatError
)

MAGIC_HEADER = b"STEG01"
HEADER_SIZE_BYTES = 10  # 6 bytes magic + 4 bytes uint32 length
HEADER_BITS = HEADER_SIZE_BYTES * 8  # 80 bits


def calculate_capacity(width: int, height: int) -> dict:
    """Calculate total bit and byte capacities for an image of given dimensions.
    
    Usable channels: R, G, B (3 channels per pixel, 1 bit per channel).
    """
    total_usable_bits = width * height * 3
    total_usable_bytes = total_usable_bits // 8
    max_payload_bytes = max(0, total_usable_bytes - HEADER_SIZE_BYTES)
    
    return {
        "width": width,
        "height": height,
        "total_pixels": width * height,
        "usable_channels": 3,
        "total_usable_bytes": total_usable_bytes,
        "header_bytes": HEADER_SIZE_BYTES,
        "max_payload_bytes": max_payload_bytes
    }


def get_image_capacity(image_input: Union[str, io.BytesIO, bytes, Image.Image]) -> dict:
    """Convenience function to inspect capacity of an image input."""
    img = _load_and_normalize_image(image_input)
    return calculate_capacity(img.width, img.height)


def _load_and_normalize_image(image_input: Union[str, io.BytesIO, bytes, Image.Image]) -> Image.Image:
    """Load image and normalize to RGB or RGBA."""
    if isinstance(image_input, Image.Image):
        img = image_input
    elif isinstance(image_input, bytes):
        img = Image.open(io.BytesIO(image_input))
    else:
        img = Image.open(image_input)
    
    # Check format if available
    if img.format and img.format.upper() not in ["PNG", "BMP", "TIFF"]:
        # We accept others if they can be converted cleanly, but enforce lossless PNG for steganography
        pass

    if img.mode in ("RGB", "RGBA"):
        return img.copy()
    elif img.mode in ("L", "P", "LA"):
        # Convert grayscale or palette images to RGB
        return img.convert("RGBA" if "A" in img.mode else "RGB")
    else:
        raise UnsupportedImageFormatError(
            f"Unsupported image color mode '{img.mode}'. Only RGB and RGBA are supported."
        )


def embed_payload(
    cover_input: Union[str, io.BytesIO, bytes, Image.Image],
    payload_bytes: bytes
) -> Tuple[Image.Image, bytes, dict]:
    """Embed arbitrary binary payload into a cover image using LSB steganography.
    
    Args:
        cover_input: Path, bytes, buffer, or PIL Image.
        payload_bytes: Binary data to hide.
        
    Returns:
        Tuple of (stego_image_pil, stego_png_bytes, stats_dict)
    """
    if not isinstance(payload_bytes, (bytes, bytearray)):
        raise TypeError("payload_bytes must be bytes or bytearray")

    cover_img = _load_and_normalize_image(cover_input)
    width, height = cover_img.size
    capacity_info = calculate_capacity(width, height)
    max_payload = capacity_info["max_payload_bytes"]
    payload_len = len(payload_bytes)

    if payload_len > max_payload:
        raise StegoCapacityError(required_bytes=payload_len, available_bytes=max_payload)

    # Construct complete binary stream: [STEG01 (6B)][Length uint32 (4B)][Payload Bytes]
    full_data = MAGIC_HEADER + payload_len.to_bytes(4, byteorder="big") + bytes(payload_bytes)
    total_bits_to_embed = len(full_data) * 8

    # Convert full_data into bit array
    data_bits = np.unpackbits(np.frombuffer(full_data, dtype=np.uint8))

    # Convert image to numpy array
    img_array = np.array(cover_img, dtype=np.uint8)
    has_alpha = cover_img.mode == "RGBA"

    # Flatten RGB channels to 1D array while preserving coordinates
    # For RGBA, slice only [..., :3]
    rgb_channels = img_array[..., :3]
    original_shape = rgb_channels.shape
    flat_channels = rgb_channels.flatten()

    # Modify LSBs in flat_channels
    # Mask out the least significant bit (bitwise AND with 0xFE = 254)
    # Then bitwise OR with target bits
    flat_channels[:total_bits_to_embed] = (
        flat_channels[:total_bits_to_embed] & 254
    ) | data_bits

    # Reshape back to original RGB slice
    img_array[..., :3] = flat_channels.reshape(original_shape)

    # Create stego PIL Image
    stego_img = Image.fromarray(img_array, mode=cover_img.mode)

    # Encode to lossless PNG bytes
    output_buffer = io.BytesIO()
    stego_img.save(output_buffer, format="PNG", optimize=False)
    stego_png_bytes = output_buffer.getvalue()

    stats = {
        "width": width,
        "height": height,
        "mode": cover_img.mode,
        "payload_bytes": payload_len,
        "header_bytes": HEADER_SIZE_BYTES,
        "total_embedded_bytes": len(full_data),
        "max_payload_bytes": max_payload,
        "capacity_utilization_pct": round((payload_len / max_payload * 100), 2) if max_payload > 0 else 0.0,
        "output_png_size_bytes": len(stego_png_bytes)
    }

    return stego_img, stego_png_bytes, stats


def extract_payload(
    stego_input: Union[str, io.BytesIO, bytes, Image.Image]
) -> bytes:
    """Extract embedded binary payload from a stego-image.
    
    Args:
        stego_input: Path, bytes, buffer, or PIL Image.
        
    Returns:
        Extracted payload bytes.
        
    Raises:
        StegoHeaderError: If the magic header is absent or corrupted.
        StegoCorruptedPayloadError: If the payload length exceeds image capacity or is truncated.
    """
    stego_img = _load_and_normalize_image(stego_input)
    width, height = stego_img.size
    capacity_info = calculate_capacity(width, height)
    max_payload = capacity_info["max_payload_bytes"]

    img_array = np.array(stego_img, dtype=np.uint8)
    rgb_channels = img_array[..., :3]
    flat_channels = rgb_channels.flatten()

    total_usable_bits = len(flat_channels)
    if total_usable_bits < HEADER_BITS:
        raise StegoHeaderError("Image is too small to contain a valid StegoChain header.")

    # Extract header bits first (80 bits = 10 bytes)
    header_bits = flat_channels[:HEADER_BITS] & 1
    header_bytes = np.packbits(header_bits).tobytes()

    magic = header_bytes[:6]
    if magic != MAGIC_HEADER:
        raise StegoHeaderError(
            f"Invalid steganography signature. Expected '{MAGIC_HEADER.decode()}', found non-matching header."
        )

    payload_length = int.from_bytes(header_bytes[6:10], byteorder="big")

    if payload_length > max_payload:
        raise StegoCorruptedPayloadError(
            f"Header reports payload length of {payload_length} bytes, which exceeds maximum possible "
            f"image capacity of {max_payload} bytes. Image may be corrupted or not a valid stego-image."
        )

    required_bits = HEADER_BITS + (payload_length * 8)
    if required_bits > total_usable_bits:
        raise StegoCorruptedPayloadError(
            f"Image does not contain enough bits for reported payload length {payload_length} bytes."
        )

    # Extract payload bits
    payload_bits = flat_channels[HEADER_BITS:required_bits] & 1
    payload_bytes = np.packbits(payload_bits).tobytes()

    return payload_bytes
