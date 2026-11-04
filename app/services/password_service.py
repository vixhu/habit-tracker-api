import hmac

import bcrypt
from fastapi import Depends
from sqlalchemy.orm import Session

from database import get_db


class PasswordService:
    def __init__(self, db: Session):
        self.db = db

    def hash_password(self, password: str):
        salt = bcrypt.gensalt()
        hashed = bcrypt.hashpw(
            password.encode("utf-8"),
            salt,
        )
        return hashed.decode("utf-8")

    def verify_password(self, plain_password: str, hashed_password: str | None):
        if not plain_password or not isinstance(hashed_password, str) or not hashed_password:
            return False
        # Old D1 rows stored the password as plain text. A bad bcrypt salt used to 500 the login.
        if not hashed_password.startswith("$2"):
            return hmac.compare_digest(hashed_password, plain_password)
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                hashed_password.encode("utf-8"),
            )
        except (ValueError, TypeError):
            return False


def get_password_service(db: Session = Depends(get_db)) -> PasswordService:
    return PasswordService(db)
