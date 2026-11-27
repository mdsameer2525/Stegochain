"""Authenticated Encryption Service for StegoChain.

Implements AES-256-GCM authenticated encryption with scrypt key derivation.
Ensures confidentiality, integrity, and authenticity of hidden payloads.

Payload Binary Format (Version 1):
  [Offset 0..1]    : 1 byte - Format Version (0x01)
  [Offset 1..17]   : 16 bytes - Cryptographic Salt for scrypt KDF
  [Offset 17..29]  : 12 bytes - Fresh Random Nonce (96-bit AES-GCM IV)
  [Offset 29..end] : Ciphertext + 16-byte GCM Authentication Tag
"""

import os
from typing import Union
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
from cryptography.exceptions import InvalidTag

from backend.utils.errors import DecryptionError

FORMAT_VERSION = 0x01
SALT_SIZE = 16   # 128-bit salt
NONCE_SIZE = 12  # 96-bit nonce for AES-GCM
KEY_SIZE = 32    # 256-bit key for AES-256
TAG_SIZE = 16    # 128-bit GCM authentication tag

# Calibrated scrypt parameters: secure yet fast for responsive web requests
SCRYPT_N = 16384  # CPU/memory cost parameter (2^14)
SCRYPT_R = 8      # Block size parameter
SCRYPT_P = 1      # Parallelization parameter


def _derive_key(passphrase: str, salt: bytes) -> bytes:
    """Derive a 256-bit key from a user passphrase using scrypt."""
    if not isinstance(passphrase, str):
        raise TypeError("Passphrase must be a string.")
    if len(passphrase) == 0:
        raise ValueError("Passphrase cannot be empty.")
        
    kdf = Scrypt(
        salt=salt,
        length=KEY_SIZE,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P
    )
    return kdf.derive(passphrase.encode("utf-8"))


def encrypt_payload(plaintext: Union[str, bytes], passphrase: str) -> bytes:
    """Encrypt a plaintext message or binary data with AES-256-GCM.
    
    Args:
        plaintext: String message (UTF-8) or raw bytes.
        passphrase: User-supplied secret passphrase.
        
    Returns:
        Serialized binary payload including version, salt, nonce, ciphertext, and tag.
    """
    if isinstance(plaintext, str):
        plaintext_bytes = plaintext.encode("utf-8")
    elif isinstance(plaintext, (bytes, bytearray)):
        plaintext_bytes = bytes(plaintext)
    else:
        raise TypeError("Plaintext must be str or bytes.")

    if not passphrase:
        raise ValueError("Passphrase cannot be empty.")

    # Generate fresh cryptographically secure random salt and nonce
    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)

    # Derive AES-256 key
    key = _derive_key(passphrase, salt)

    # Encrypt using AESGCM (appends 16-byte authentication tag automatically)
    aesgcm = AESGCM(key)
    # Associated authenticated data binds format version to prevent downgrade attacks
    aad = bytes([FORMAT_VERSION])
    ciphertext_and_tag = aesgcm.encrypt(nonce, plaintext_bytes, aad)

    # Serialize: [Version (1B)][Salt (16B)][Nonce (12B)][Ciphertext + Tag]
    return bytes([FORMAT_VERSION]) + salt + nonce + ciphertext_and_tag


def decrypt_payload(encrypted_payload: bytes, passphrase: str) -> bytes:
    """Decrypt and authenticate a binary payload using AES-256-GCM.
    
    Args:
        encrypted_payload: Serialized payload containing version, salt, nonce, ciphertext, tag.
        passphrase: User-supplied secret passphrase.
        
    Returns:
        Decrypted plaintext bytes.
        
    Raises:
        DecryptionError: If the passphrase is wrong or the payload has been modified/tampered.
    """
    if not isinstance(encrypted_payload, (bytes, bytearray)):
        raise TypeError("encrypted_payload must be bytes.")

    min_length = 1 + SALT_SIZE + NONCE_SIZE + TAG_SIZE
    if len(encrypted_payload) < min_length:
        raise DecryptionError("Payload is too short to be a valid encrypted payload.")

    version = encrypted_payload[0]
    if version != FORMAT_VERSION:
        raise DecryptionError(f"Unsupported payload format version: {version:#04x}")

    salt = encrypted_payload[1 : 1 + SALT_SIZE]
    nonce_start = 1 + SALT_SIZE
    nonce = encrypted_payload[nonce_start : nonce_start + NONCE_SIZE]
    ciphertext_and_tag = encrypted_payload[nonce_start + NONCE_SIZE :]

    try:
        key = _derive_key(passphrase, salt)
        aesgcm = AESGCM(key)
        aad = bytes([version])
        plaintext_bytes = aesgcm.decrypt(nonce, ciphertext_and_tag, aad)
        return plaintext_bytes
    except InvalidTag:
        # Generic error message to prevent padding oracle or timing leaks
        raise DecryptionError("Decryption failed. The secret passphrase is incorrect or the payload was altered.")
    except Exception as e:
        if isinstance(e, DecryptionError):
            raise
        raise DecryptionError("Decryption failed. Invalid payload structure.")


def decrypt_payload_as_text(encrypted_payload: bytes, passphrase: str) -> str:
    """Decrypt payload and decode as UTF-8 string."""
    decrypted_bytes = decrypt_payload(encrypted_payload, passphrase)
    try:
        return decrypted_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise DecryptionError("Decryption succeeded, but payload is binary and cannot be decoded as UTF-8 text.")
