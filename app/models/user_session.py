from sqlalchemy import Boolean, Column, DateTime, Integer, String

from database import Base


class UserSession(Base):
    __tablename__ = "user_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False)
    refresh_token_hash = Column(String(255), nullable=False)
    device_name = Column(String(255), nullable=True, default=None)
    ip_address = Column(String(255), nullable=True, default=None)
    user_agent = Column(String(100), nullable=True, default=None)
    expires_at = Column(DateTime, nullable=False)
    is_revoked = Column(Boolean, nullable=False, default=False)
    revoked_at = Column(DateTime, nullable=True, default=None)

    created_at = Column(DateTime, nullable=False)
    created_by = Column(Integer, nullable=False)
    updated_at = Column(DateTime, nullable=False)
    updated_by = Column(Integer, nullable=False)
