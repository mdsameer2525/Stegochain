"""Unit Tests for Exact-File Hashing and Integrity Verification."""

import hashlib
import pytest
from backend.services.hashing import (
    compute_sha256,
    to_bytes32_hex,
    verify_file_integrity
)


class TestHashingService:

    def test_compute_sha256_exact_match(self):
        """Test SHA-256 digest against known standard test vector."""
        data = b"StegoChain Blockchain Image Integrity 2026"
        expected = hashlib.sha256(data).hexdigest()
        assert compute_sha256(data) == expected

    def test_single_byte_alteration_avalanche_effect(self):
        """Modifying even one bit in the image bytes must produce a completely different hash."""
        original_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 200
        modified_bytes = bytearray(original_bytes)
        modified_bytes[50] ^= 0x01  # Flip 1 bit

        h1 = compute_sha256(original_bytes)
        h2 = compute_sha256(bytes(modified_bytes))

        assert h1 != h2
        # Verify significant hamming distance (avalanche effect)
        diff_nibbles = sum(c1 != c2 for c1, c2 in zip(h1, h2))
        assert diff_nibbles > 30

    def test_to_bytes32_hex_formatting(self):
        """Test formatting of standard hex to 0x-prefixed 64-char string."""
        sample_hash = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
        formatted = to_bytes32_hex(sample_hash)
        assert formatted.startswith("0x")
        assert len(formatted) == 66  # "0x" + 64 characters
        assert formatted == "0x" + sample_hash

        # Re-formatting an already prefixed hash should be idempotent
        assert to_bytes32_hex(formatted) == formatted

    def test_to_bytes32_hex_invalid_length(self):
        """Invalid hex length must raise ValueError."""
        with pytest.raises(ValueError):
            to_bytes32_hex("1234abcd")  # Too short

    def test_verify_file_integrity_match_and_mismatch(self):
        """Test file integrity verification helper."""
        file_bytes = b"Sample finalized PNG image bytes payload"
        digest = compute_sha256(file_bytes)

        res_match = verify_file_integrity(file_bytes, digest)
        assert res_match["is_match"] is True
        assert res_match["status"] == "MATCH"

        tampered_bytes = file_bytes + b"tampered"
        res_mismatch = verify_file_integrity(tampered_bytes, digest)
        assert res_mismatch["is_match"] is False
        assert res_mismatch["status"] == "MISMATCH"
