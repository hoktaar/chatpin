import base64, hashlib, hmac, secrets
from cryptography.fernet import Fernet
from .config import settings

def _key() -> bytes:
    if settings.token_encryption_key:
        raw = settings.token_encryption_key.encode()
        try:
            if len(base64.urlsafe_b64decode(raw)) == 32:
                return raw
        except Exception:
            pass
        return base64.urlsafe_b64encode(hashlib.sha256(raw).digest())
    return base64.urlsafe_b64encode(hashlib.sha256(settings.session_secret.encode()).digest())

def encrypt_text(value: str) -> str:
    return Fernet(_key()).encrypt(value.encode()).decode()

def decrypt_text(value: str) -> str:
    return Fernet(_key()).decrypt(value.encode()).decode()

def new_token(nbytes: int = 32) -> str:
    return secrets.token_urlsafe(nbytes)

def token_hash(token: str) -> str:
    return hmac.new(settings.session_secret.encode(), token.encode(), hashlib.sha256).hexdigest()
