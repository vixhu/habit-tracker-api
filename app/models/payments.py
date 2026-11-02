from sqlalchemy import BigInteger, Column, DateTime, Enum, Integer, String

from database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)
    subscription_id = Column(Integer, nullable=False, index=True)

    provider = Column(String(50), nullable=False)
    provider_payment_id = Column(String(255), nullable=False)
    provider_invoice_id = Column(String(255), nullable=True)

    amount = Column(BigInteger, nullable=False)
    currency = Column(String(3), nullable=False)

    status = Column(Enum("pending", "succeeded", "failed"), nullable=False)
    paid_at = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False)
    updated_at = Column(DateTime(timezone=True), nullable=False)
