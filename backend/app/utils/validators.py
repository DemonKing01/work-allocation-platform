import re
from typing import Optional

from cryptography.fernet import Fernet
from app.core.config import get_settings

settings = get_settings()

# Generate a key from SECRET_KEY (must be 32 bytes base64 encoded)
_fernet_key = Fernet.generate_key()
_fernet = Fernet(_fernet_key)


def validate_gstin(gstin: Optional[str]) -> bool:
    """Validate GSTIN format"""
    if not gstin:
        return True  # Optional field
    pattern = r"^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$"
    return bool(re.match(pattern, gstin.upper()))


def validate_pan(pan: Optional[str]) -> bool:
    """Validate PAN format"""
    if not pan:
        return True  # Optional field
    pattern = r"^[A-Z]{5}[0-9]{4}[A-Z]{1}$"
    return bool(re.match(pattern, pan.upper()))


def encrypt_smtp_password(password: str) -> str:
    """Encrypt SMTP password using Fernet"""
    return _fernet.encrypt(password.encode()).decode()


def decrypt_smtp_password(encrypted: str) -> str:
    """Decrypt SMTP password"""
    return _fernet.decrypt(encrypted.encode()).decode()


def format_gstin(gstin: Optional[str]) -> Optional[str]:
    """Format GSTIN to uppercase"""
    if not gstin:
        return None
    return gstin.upper()


def format_pan(pan: Optional[str]) -> Optional[str]:
    """Format PAN to uppercase"""
    if not pan:
        return None
    return pan.upper()
