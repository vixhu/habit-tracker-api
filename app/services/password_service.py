import hashlib
import hmac
import secrets

# bcrypt's C extension does not load in the Python Workers runtime.
# New passwords use PBKDF2-HMAC-SHA256 from hashlib, which is available there.
# The prefix is intentionally not the legacy passlib pbkdf2_sha256 format.
_PREFIX = "d1pbkdf2"
_ITERATIONS = 210_000


class PasswordService:
    def hash_password(self, password: str) -> str:
        salt = secrets.token_hex(16)
        digest = hashlib.pbkdf2_hmac(
            "sha256",
            password.encode("utf-8"),
            salt.encode("utf-8"),
            _ITERATIONS,
        ).hex()
        return f"{_PREFIX}${_ITERATIONS}${salt}${digest}"

    def verify_password(self, plain_password: str, hashed_password: str | None) -> bool:
        if (
            not plain_password
            or not isinstance(hashed_password, str)
            or not hashed_password
        ):
            return False
        if hashed_password.startswith("$2"):
            return _verify_bcrypt(plain_password, hashed_password)
        return _verify_pbkdf2(plain_password, hashed_password)


def _verify_pbkdf2(plain_password: str, hashed_password: str) -> bool:
    try:
        prefix, iterations, salt, digest = hashed_password.split("$", 3)
    except ValueError:
        return False
    if prefix != _PREFIX:
        return False
    try:
        rounds = int(iterations)
    except ValueError:
        return False
    if rounds < 1 or rounds > 1_000_000:
        return False
    check = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        rounds,
    ).hex()
    return hmac.compare_digest(check, digest)


def _verify_bcrypt(plain_password: str, hashed_password: str) -> bool:
    try:
        import bcrypt
    except Exception:
        return False
    try:
        return bcrypt.checkpw(
            plain_password.encode("utf-8"),
            hashed_password.encode("utf-8"),
        )
    except (ValueError, TypeError):
        return False


async def get_password_service() -> PasswordService:
    return PasswordService()
