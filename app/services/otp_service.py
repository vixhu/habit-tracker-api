import random
from datetime import datetime, timedelta, timezone

from fastapi import Depends

from app.database import Database, get_db


class OTPService:
    def __init__(self, db):
        self.db = db

    def generate_otp(self, length: int = 6) -> str:
        return "".join(str(random.randint(0, 9)) for _ in range(length))

    async def create_and_store_otp(self, user_id: int, otp_type: str = "EMAIL") -> str:
        otp_code = self.generate_otp()
        expires_at = (datetime.now(timezone.utc) + timedelta(minutes=15)).strftime("%Y-%m-%d %H:%M:%S")
        await self.db.execute(
            """
            INSERT INTO otp_codes (user_id, otp_code, otp_type, expires_at, is_used, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            [user_id, otp_code, otp_type, expires_at, False, user_id],
        )
        return otp_code

    async def verify_otp(self, user_id: int, otp_code: str, otp_type: str = "EMAIL") -> bool:
        results = await self.db.execute(
            """
            SELECT id, expires_at, is_used FROM otp_codes
            WHERE user_id = ? AND otp_code = ? AND otp_type = ?
            ORDER BY created_at DESC LIMIT 1
            """,
            [user_id, otp_code, otp_type],
        )
        if not results:
            return False

        otp_record = results[0]
        if str(otp_record.get("is_used")).lower() in ["true", "1"]:
            return False

        expires_at_str = otp_record.get("expires_at")
        if expires_at_str:
            expires_at = datetime.strptime(expires_at_str, "%Y-%m-%d %H:%M:%S").replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > expires_at:
                return False

        await self.db.execute(
            "UPDATE otp_codes SET is_used = ? WHERE id = ?",
            [True, otp_record["id"]],
        )
        return True


def get_otp_service(db: Database = Depends(get_db)) -> OTPService:
    return OTPService(db)
