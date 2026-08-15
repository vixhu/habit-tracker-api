import random
import datetime
from fastapi import HTTPException, Depends
from app.database.db import Database
from app.dependencies import get_db

class OTPService:
    def __init__(self, db: Database):
        self.db = db

    def generate_otp(self, length: int = 6) -> str:
        return "".join([str(random.randint(0, 9)) for _ in range(length)])

    async def create_and_store_otp(self, user_id: int) -> str:
        otp_code = self.generate_otp()
        # Expires in 15 minutes
        expires_at = (datetime.datetime.utcnow() + datetime.timedelta(minutes=15)).strftime('%Y-%m-%d %H:%M:%S')
        
        query = """
            INSERT INTO otp_codes (user_id, otp_code, otp_type, expires_at, is_used, created_by)
            VALUES (?, ?, ?, ?, ?, ?)
        """
        params = [user_id, otp_code, "EMAIL", expires_at, False, user_id]
        
        await self.db.execute(query, params)
        return otp_code

    async def verify_otp(self, user_id: int, otp_code: str) -> bool:
        query = """
            SELECT id, expires_at, is_used FROM otp_codes 
            WHERE user_id = ? AND otp_code = ? AND otp_type = 'EMAIL'
            ORDER BY created_at DESC LIMIT 1
        """
        results = await self.db.execute(query, [user_id, otp_code])
        
        if not results:
            return False
            
        otp_record = results[0]
        
        is_used = otp_record.get('is_used')
        # D1 API might return boolean as string "false" or "true", or int 0/1
        if str(is_used).lower() in ['true', '1']:
            return False
            
        expires_at_str = otp_record.get('expires_at')
        if expires_at_str:
            expires_at = datetime.datetime.strptime(expires_at_str, '%Y-%m-%d %H:%M:%S')
            if datetime.datetime.utcnow() > expires_at:
                return False
                
        # Mark as used
        update_query = "UPDATE otp_codes SET is_used = ? WHERE id = ?"
        await self.db.execute(update_query, [True, otp_record['id']])
        
        return True

def get_otp_service(db: Database = Depends(get_db)) -> OTPService:
    return OTPService(db)
