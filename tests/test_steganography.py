"""Comprehensive Unit Tests for LSB Steganography Engine."""

import io
import pytest
from PIL import Image
import numpy as np

from backend.services.steganography import (
    embed_payload,
    extract_payload,
    calculate_capacity,
    get_image_capacity,
    MAGIC_HEADER
)
from backend.utils.errors import (
    StegoCapacityError,
    StegoHeaderError,
    StegoCorruptedPayloadError,
    UnsupportedImageFormatError
)


def create_test_image(width=64, height=64, mode="RGB", color=(100, 150, 200)) -> Image.Image:
    """Helper to generate a clean solid or gradient test image."""
    img = Image.new(mode, (width, height), color if mode == "RGB" else (*color, 255))
    return img


class TestSteganographyEngine:

    def test_calculate_capacity(self):
        """Test mathematical calculation of usable channel capacity."""
        cap = calculate_capacity(100, 100)
        # 100 * 100 * 3 = 30000 bits = 3750 bytes. Header is 10 bytes -> max payload 3740 bytes
        assert cap["total_usable_bytes"] == 3750
        assert cap["header_bytes"] == 10
        assert cap["max_payload_bytes"] == 3740

    def test_empty_payload(self):
        """Test embedding and extracting empty binary payload."""
        cover = create_test_image(32, 32, "RGB")
        stego_img, png_bytes, stats = embed_payload(cover, b"")
        assert stats["payload_bytes"] == 0

        extracted = extract_payload(png_bytes)
        assert extracted == b""

    def test_normal_ascii_text(self):
        """Test standard ASCII text embedding and recovery."""
        cover = create_test_image(50, 50, "RGB")
        message = b"Confidential payload for StegoChain unit test."
        stego_img, png_bytes, stats = embed_payload(cover, message)

        extracted = extract_payload(png_bytes)
        assert extracted == message

    def test_multilingual_unicode_text(self):
        """Test Unicode characters across diverse scripts (Arabic, Cyrillic, Kanji, Devanagari, Emojis)."""
        cover = create_test_image(60, 60, "RGB")
        text = "Hello world! مرحبا بالعالم! Привет мир! こんにちは! नमस्ते दुनिया! 🔐🛡️⚡"
        payload = text.encode("utf-8")
        stego_img, png_bytes, stats = embed_payload(cover, payload)

        extracted = extract_payload(png_bytes)
        assert extracted.decode("utf-8") == text

    def test_binary_payload(self):
        """Test embedding raw pseudo-random binary data containing all byte values [0..255]."""
        cover = create_test_image(40, 40, "RGB")
        raw_bytes = bytes(range(256)) * 2  # 512 bytes
        stego_img, png_bytes, stats = embed_payload(cover, raw_bytes)

        extracted = extract_payload(png_bytes)
        assert extracted == raw_bytes

    def test_rgba_preserves_alpha_channel(self):
        """Verify that RGBA images preserve transparency intact and only touch RGB channels."""
        cover = create_test_image(40, 40, "RGBA", color=(50, 60, 70))
        # Set a patterned alpha channel
        arr = np.array(cover)
        arr[:, :, 3] = 180  # Non-255 custom alpha
        cover_with_alpha = Image.fromarray(arr, mode="RGBA")

        payload = b"Preserve Alpha Integrity Payload"
        stego_img, png_bytes, stats = embed_payload(cover_with_alpha, payload)

        stego_loaded = Image.open(io.BytesIO(png_bytes))
        stego_arr = np.array(stego_loaded)

        # Alpha channel must be completely identical
        assert np.array_equal(stego_arr[:, :, 3], arr[:, :, 3])
        # Payload must extract correctly
        assert extract_payload(png_bytes) == payload

    def test_maximum_permitted_payload(self):
        """Test embedding the exact maximum byte capacity of an image."""
        width, height = 30, 30
        cap = calculate_capacity(width, height)
        max_bytes = cap["max_payload_bytes"]

        cover = create_test_image(width, height, "RGB")
        payload = b"X" * max_bytes
        stego_img, png_bytes, stats = embed_payload(cover, payload)

        extracted = extract_payload(png_bytes)
        assert len(extracted) == max_bytes
        assert extracted == payload

    def test_payload_one_byte_over_capacity_rejected(self):
        """Test that attempting to embed even one byte over capacity raises StegoCapacityError."""
        width, height = 20, 20
        cap = calculate_capacity(width, height)
        max_bytes = cap["max_payload_bytes"]

        cover = create_test_image(width, height, "RGB")
        oversized = b"O" * (max_bytes + 1)

        with pytest.raises(StegoCapacityError) as exc_info:
            embed_payload(cover, oversized)
        assert exc_info.value.required_bytes == max_bytes + 1

    def test_invalid_header_raises_error(self):
        """Test that an unmodified image without StegoChain header raises StegoHeaderError."""
        cover = create_test_image(40, 40, "RGB")
        buf = io.BytesIO()
        cover.save(buf, format="PNG")
        raw_png = buf.getvalue()

        with pytest.raises(StegoHeaderError):
            extract_payload(raw_png)

    def test_tampered_payload_header_raises_error(self):
        """Test that modifying image pixels in the header region corrupts the magic signature."""
        cover = create_test_image(40, 40, "RGB")
        payload = b"Sensitive payload"
        stego_img, png_bytes, stats = embed_payload(cover, payload)

        # Tamper with the first pixel's LSB
        arr = np.array(stego_img)
        arr[0, 0, 0] ^= 1  # Flip 1 bit in the header region
        tampered_img = Image.fromarray(arr)

        tampered_buf = io.BytesIO()
        tampered_img.save(tampered_buf, format="PNG")

        with pytest.raises(StegoHeaderError):
            extract_payload(tampered_buf.getvalue())

    def test_unsupported_mode_handling(self):
        """Test that an unsupported color mode raises UnsupportedImageFormatError."""
        img_cmyk = Image.new("CMYK", (20, 20), (0, 0, 0, 0))
        with pytest.raises(UnsupportedImageFormatError):
            embed_payload(img_cmyk, b"Test")
