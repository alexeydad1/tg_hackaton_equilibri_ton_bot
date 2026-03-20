"""Input validation utilities"""
import re
from logging import getLogger

logger = getLogger(__name__)

# TON address pattern: EQ... or UQ... followed by base64url chars (total 48 chars)
TON_ADDRESS_PATTERN = re.compile(r"^(EQ|UQ)[A-Za-z0-9_-]{46}$")


def validate_ton_address(address: str) -> bool:
    """
    Validate TON address format

    Args:
        address: Address string to validate

    Returns:
        True if valid TON address, False otherwise
    """
    if not address or not isinstance(address, str):
        return False

    if len(address) != 48:
        return False

    return bool(TON_ADDRESS_PATTERN.match(address))


def sanitize_user_input(text: str, max_length: int = 1000) -> str:
    """
    Sanitize user input to prevent injection attacks

    Args:
        text: User input text
        max_length: Maximum allowed length

    Returns:
        Sanitized text
    """
    if not text or not isinstance(text, str):
        return ""

    # Truncate to max length
    text = text[:max_length]

    # Remove null bytes
    text = text.replace("\x00", "")

    return text.strip()
