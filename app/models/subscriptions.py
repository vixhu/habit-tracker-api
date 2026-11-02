from sqlalchemy import Boolean, Column, DateTime, Enum, Integer, String

from database import Base


class Subscription(Base):
    __tablename__ = "subscriptions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(Integer, nullable=False, index=True)

    provider = Column(String(50), nullable=False)
    provider_customer_id = Column(String(255), nullable=False)
    provider_subscription_id = Column(String(255), nullable=False)

    plan_id = Column(Integer, nullable=False)
    status = Column(
        Enum("trialing", "active", "past_due", "canceled", "incomplete"), nullable=False
    )
    cancel_at_period_end = Column(Boolean, nullable=False, default=False)

    started_at = Column(DateTime(timezone=True), nullable=False)
    current_period_start = Column(DateTime(timezone=True), nullable=False)
    current_period_end = Column(DateTime(timezone=True), nullable=False)
    canceled_at = Column(DateTime(timezone=True), nullable=True)

    trial_start = Column(DateTime(timezone=True), nullable=True)
    trial_end = Column(DateTime(timezone=True), nullable=True)

    created_at = Column(DateTime(timezone=True), nullable=False)
    created_by = Column(Integer, nullable=True)
    updated_at = Column(DateTime(timezone=True), nullable=False)
    updated_by = Column(Integer, nullable=True)
