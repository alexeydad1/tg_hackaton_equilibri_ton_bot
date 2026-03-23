"""Input validation utilities"""
import re
from logging import getLogger

logger = getLogger(__name__)

# TON address pattern: EQ... or UQ... followed by base64url chars (total 48 chars)
TON_ADDRESS_PATTERN = re.compile(r"^(EQ|UQ)[A-Za-z0-9_-]{46}$")


def validate_ton_address(address: str) -> tuple[bool, str | None]:
    """
    Validate TON address format

    Args:
        address: Address string to validate

    Returns:
        Tuple of (is_valid, error_message)
        error_message is None if valid
    """
    if not address or not isinstance(address, str):
        return False, "Адрес не может быть пустым"

    address = address.strip()

    if len(address) != 48:
        return False, f"Адрес должен быть 48 символов, получено {len(address)}"

    if not address.startswith(("EQ", "UQ")):
        return False, "Адрес должен начинаться с EQ или UQ"

    if not TON_ADDRESS_PATTERN.match(address):
        return False, "Адрес содержит недопустимые символы"

    return True, None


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
