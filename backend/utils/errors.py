"""Custom error classes for StegoChain."""

class StegoChainError(Exception):
    """Base exception for all StegoChain errors."""
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class StegoCapacityError(StegoChainError):
    """Raised when the message payload exceeds image carrying capacity."""
    def __init__(self, required_bytes: int, available_bytes: int):
        message = (
            f"Payload size ({required_bytes} bytes) exceeds maximum available capacity "
            f"({available_bytes} bytes) for this image."
        )
        super().__init__(message, status_code=400)
        self.required_bytes = required_bytes
        self.available_bytes = available_bytes


class StegoHeaderError(StegoChainError):
    """Raised when the steganographic header is missing, corrupted, or invalid."""
    def __init__(self, message: str = "Invalid, missing, or corrupted steganographic header."):
        super().__init__(message, status_code=400)


class StegoCorruptedPayloadError(StegoChainError):
    """Raised when the extracted payload is truncated or corrupted."""
    def __init__(self, message: str = "Steganographic payload data is truncated or corrupted."):
        super().__init__(message, status_code=400)


class UnsupportedImageFormatError(StegoChainError):
    """Raised when an uploaded image format or mode is unsupported."""
    def __init__(self, message: str = "Unsupported image format. Lossless PNG with RGB or RGBA channels is required."):
        super().__init__(message, status_code=400)


class DecryptionError(StegoChainError):
    """Raised when authentication fails during decryption (wrong key or tampered ciphertext)."""
    def __init__(self, message: str = "Decryption failed. The secret passphrase is incorrect or the payload was altered."):
        super().__init__(message, status_code=400)


class BlockchainError(StegoChainError):
    """Raised when a blockchain operation fails or network is unreachable."""
    def __init__(self, message: str = "Blockchain operation failed."):
        super().__init__(message, status_code=502)
