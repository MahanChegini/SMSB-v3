import base64
import hashlib
from cryptography.fernet import Fernet

from config import ENCRYPTION_SECRET


def _derive_key() -> bytes:
    digest = hashlib.sha256(ENCRYPTION_SECRET.encode()).digest()
    return base64.urlsafe_b64encode(digest)


_fernet = Fernet(_derive_key())


def encrypt(text: str) -> str:
    return _fernet.encrypt(text.encode()).decode()


def decrypt(token: str) -> str:
    return _fernet.decrypt(token.encode()).decode()
