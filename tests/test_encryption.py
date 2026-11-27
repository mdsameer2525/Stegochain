"""Unit Tests for Authenticated Encryption Service."""

import pytest
from backend.services.encryption import (
    encrypt_payload,
    decrypt_payload,
    decrypt_payload_as_text,
    FORMAT_VERSION
)
from backend.utils.errors import DecryptionError


class TestEncryptionService:

    def test_encrypt_decrypt_roundtrip_text(self):
        """Test encryption and authenticated decryption of string message."""
        passphrase = "CorrectHorseBatteryStaple#2026"
        secret_message = "TOP SECRET: Operational deployment coordinates 45.123, -93.456"

        encrypted = encrypt_payload(secret_message, passphrase)
        assert isinstance(encrypted, bytes)
        assert len(encrypted) > len(secret_message)
        assert encrypted[0] == FORMAT_VERSION

        decrypted = decrypt_payload_as_text(encrypted, passphrase)
        assert decrypted == secret_message

    def test_encrypt_decrypt_roundtrip_binary(self):
        """Test encryption and decryption of raw binary data."""
        passphrase = "MasterKey998811!"
        raw_data = bytes(range(256))

        encrypted = encrypt_payload(raw_data, passphrase)
        decrypted = decrypt_payload(encrypted, passphrase)
        assert decrypted == raw_data

    def test_nonce_and_salt_are_unique_per_operation(self):
        """Ensure two encryptions of the same plaintext with same key produce completely different ciphertexts."""
        passphrase = "StaticPassword123"
        message = "Identical message text"

        c1 = encrypt_payload(message, passphrase)
        c2 = encrypt_payload(message, passphrase)

        assert c1 != c2, "Ciphertexts must be nondeterministic (fresh salt and nonce per call)"
        # Salt is bytes 1..17
        assert c1[1:17] != c2[1:17], "Salts must be randomly generated"
        # Nonce is bytes 17..29
        assert c1[17:29] != c2[17:29], "Nonces must never be reused"

    def test_wrong_passphrase_fails(self):
        """Test that incorrect passphrase raises DecryptionError."""
        correct_pass = "MySecret123"
        wrong_pass = "WrongSecret123"
        encrypted = encrypt_payload("Classified intel", correct_pass)

        with pytest.raises(DecryptionError) as exc_info:
            decrypt_payload(encrypted, wrong_pass)
        assert "Decryption failed" in str(exc_info.value)

    def test_tampered_ciphertext_fails_authentication(self):
        """Single-bit alteration in ciphertext or tag must cause authentication failure."""
        passphrase = "AuthCheckPassword"
        encrypted = bytearray(encrypt_payload("Sensitive report contents", passphrase))

        # Flip a bit in the ciphertext / tag region (end of payload)
        encrypted[-1] ^= 0x01

        with pytest.raises(DecryptionError):
            decrypt_payload(bytes(encrypted), passphrase)

    def test_tampered_version_fails(self):
        """Unsupported format version byte must be rejected."""
        passphrase = "VersionCheckPassword"
        encrypted = bytearray(encrypt_payload("Payload data", passphrase))
        encrypted[0] = 0x99  # Invalid version

        with pytest.raises(DecryptionError):
            decrypt_payload(bytes(encrypted), passphrase)

    def test_empty_passphrase_rejected(self):
        """Empty passphrase must raise ValueError."""
        with pytest.raises(ValueError):
            encrypt_payload("Data", "")
