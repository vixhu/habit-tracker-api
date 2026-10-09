import hashlib
import secrets

_PBKDF2_ITERATIONS = 600_000


class PasswordService:
    def hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode(),
            salt.encode(),
            _PBKDF2_ITERATIONS,
        )
        return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${digest.hex()}"
