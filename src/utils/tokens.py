import hashlib
import secrets

def generate_token() -> tuple[str, str]:
    raw = secrets.token_urlsafe(32)                      # like crypto.randomBytes(32)
    return raw, hashlib.sha256(raw.encode()).hexdigest()

def hash_token(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()