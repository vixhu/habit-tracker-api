class PasswordService:
    def hash_password(self, plain_password: str) -> str:
        return plain_password

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        return plain_password == hashed_password


def get_password_service() -> PasswordService:
    return PasswordService()
