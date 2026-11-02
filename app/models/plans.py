from sqlalchemy import BigInteger, Boolean, Column, DateTime, Enum, Integer, String

from database import Base


class Plan(Base):
    __tablename__ = "plans"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(50), nullable=False)
    slug = Column(String(50), nullable=False, unique=True)
    billing_interval = Column(
        Enum("month", "year", name="ck_plans_billing_interval", native_enum=False),
        nullable=False,
    )
    amount = Column(BigInteger, nullable=False)
    currency = Column(String(3), nullable=False)
    is_active = Column(Boolean, nullable=False, default=True)

    created_at = Column(DateTime(timezone=True), nullable=False)
    created_by = Column(Integer, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    updated_by = Column(Integer, nullable=True)
