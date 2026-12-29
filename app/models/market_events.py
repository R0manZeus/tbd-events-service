from datetime import UTC, datetime

from sqlalchemy import DateTime, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.models import Base


class CentralBankSchedule(Base):
    __tablename__ = "cb_schedule"
    currency: Mapped[str] = mapped_column(String(3), primary_key=True)
    next_decision_date: Mapped[str] = mapped_column(String(32), nullable=False)
    next_decision_datetime: Mapped[str | None] = mapped_column(String(64))
    bank_name: Mapped[str] = mapped_column(String(120), nullable=False)


class MacroSchedule(Base):
    __tablename__ = "macro_schedule"
    __table_args__ = (UniqueConstraint("currency", "indicator", name="uq_macro_schedule_currency_indicator"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    indicator: Mapped[str] = mapped_column(String(40), nullable=False)
    release_datetime: Mapped[str] = mapped_column(String(64), nullable=False)


class CatalystEvent(Base):
    __tablename__ = "catalyst_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(32), nullable=False)
    title: Mapped[str] = mapped_column(String(240), nullable=False)
    impact: Mapped[str] = mapped_column(String(16), nullable=False, default="high")
    event_datetime: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )


class NewsItem(Base):
    __tablename__ = "news_feed"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, index=True)
    event_type: Mapped[str] = mapped_column(String(40), nullable=False)
    headline: Mapped[str] = mapped_column(String(500), nullable=False)
    direction: Mapped[str | None] = mapped_column(String(24))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
    )
