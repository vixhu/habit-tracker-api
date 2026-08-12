class PasswordService:
    def hash_password(self, password: str) -> str:
        # TODO: implement with bcrypt/passlib when password auth is added
        return password

    def verify_password(self, plain_password: str, hashed_password: str) -> bool:
        # TODO: implement proper verification when password auth is added
        return plain_password == hashed_password

def get_password_service() -> PasswordService:
    return PasswordService()