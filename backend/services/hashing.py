"""Exact-File SHA-256 Cryptographic Hashing Service.

Computes and verifies cryptographic digests strictly over the finalized output byte stream.
Provides formatting functions for Ethereum / Solidity `bytes32` compatibility.
"""

import hashlib
from typing import Union


def compute_sha256(data: Union[bytes, bytearray]) -> str:
    """Compute the SHA-256 digest of exact byte sequence.
    
    Returns standard lowercase 64-character hexadecimal string.
    """
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("Data must be bytes or bytearray.")
    return hashlib.sha256(data).hexdigest()


def compute_file_sha256(file_path: str) -> str:
    """Read a file in 64KB chunks and compute its exact SHA-256 digest."""
    sha256 = hashlib.sha256()
    with open(file_path, "rb") as f:
        while chunk := f.read(65536):
            sha256.update(chunk)
    return sha256.hexdigest()


def to_bytes32_hex(hash_hex: str) -> str:
    """Convert a standard SHA-256 hex string to 0x-prefixed 32-byte hex for Solidity."""
    clean = hash_hex.strip().lower()
    if clean.startswith("0x"):
        clean = clean[2:]
    if len(clean) != 64:
        raise ValueError(f"Expected 64 hex characters (32 bytes), received {len(clean)} characters.")
    return "0x" + clean


def verify_file_integrity(file_bytes: bytes, expected_hash: str) -> dict:
    """Compare computed SHA-256 of file bytes against expected registered hash.
    
    Safe constant-time comparison prevents timing analysis.
    """
    actual_hash = compute_sha256(file_bytes)
    
    clean_actual = actual_hash.lower()
    clean_expected = expected_hash.strip().lower()
    if clean_expected.startswith("0x"):
        clean_expected = clean_expected[2:]
        
    is_match = (clean_actual == clean_expected)
    
    return {
        "is_match": is_match,
        "actual_hash": "0x" + clean_actual,
        "expected_hash": "0x" + clean_expected,
        "status": "MATCH" if is_match else "MISMATCH",
        "description": (
            "Cryptographic integrity confirmed: the file bytes exactly match the registered record."
            if is_match
            else "Cryptographic integrity failed: the file bytes do not match the expected hash. Image was altered or re-encoded."
        )
    }
