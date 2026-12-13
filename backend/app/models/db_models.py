from sqlalchemy import (
    JSON,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Boolean,
    Index,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from ..database import Base


JSON_TYPE = JSONB().with_variant(JSON(), "sqlite")


class UploadSessionDB(Base):
    __tablename__ = "upload_sessions"

    upload_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    original_filename: Mapped[str] = mapped_column(Text, nullable=False)
    file_hash: Mapped[str | None] = mapped_column(String(64), nullable=True)
    format_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    upload_time: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)
    processing_status: Mapped[str] = mapped_column(String(32), nullable=False)
    statement_period_start: Mapped[object | None] = mapped_column(Date, nullable=True)
    statement_period_end: Mapped[object | None] = mapped_column(Date, nullable=True)
    data_quality_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    deletion_status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    metadata: Mapped[dict] = mapped_column("metadata", JSON_TYPE, nullable=False, default=dict)

    transactions: Mapped[list["TransactionDB"]] = relationship(back_populates="upload_session", cascade="all, delete-orphan", passive_deletes=True)
    warnings: Mapped[list["WarningDB"]] = relationship(back_populates="upload_session", cascade="all, delete-orphan", passive_deletes=True)
    recurring_payments: Mapped[list["RecurringPaymentDB"]] = relationship(back_populates="upload_session", cascade="all, delete-orphan", passive_deletes=True)
    summary: Mapped["SummaryDB | None"] = relationship(back_populates="upload_session", cascade="all, delete-orphan", passive_deletes=True, uselist=False)


class TransactionDB(Base):
    __tablename__ = "transactions"

    transaction_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    upload_id: Mapped[str] = mapped_column(String(64), ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"), nullable=False, index=True)
    date: Mapped[object] = mapped_column(Date, nullable=False, index=True)
    original_description: Mapped[str] = mapped_column(Text, nullable=False)
    cleaned_description: Mapped[str] = mapped_column(Text, nullable=False)
    amount: Mapped[object] = mapped_column(Numeric(20, 2), nullable=False)
    direction: Mapped[str] = mapped_column(String(32), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    category_confidence: Mapped[float | None] = mapped_column(Float, nullable=True)
    category_source: Mapped[str] = mapped_column(String(64), nullable=False)
    recurring_payment_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    needs_review: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    source_row: Mapped[int | None] = mapped_column(Integer, nullable=True)

    upload_session: Mapped["UploadSessionDB"] = relationship(back_populates="transactions")


class WarningDB(Base):
    __tablename__ = "warnings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    upload_id: Mapped[str] = mapped_column(String(64), ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"), nullable=False, index=True)
    code: Mapped[str] = mapped_column(String(64), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    source_row: Mapped[int | None] = mapped_column(Integer, nullable=True)

    upload_session: Mapped["UploadSessionDB"] = relationship(back_populates="warnings")


class RecurringPaymentDB(Base):
    __tablename__ = "recurring_payments"

    recurring_payment_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    upload_id: Mapped[str] = mapped_column(String(64), ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"), nullable=False, index=True)
    merchant_key: Mapped[str] = mapped_column(String(128), nullable=False)
    display_name: Mapped[str] = mapped_column(Text, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    average_amount: Mapped[object] = mapped_column(Numeric(20, 2), nullable=False)
    frequency: Mapped[str] = mapped_column(String(32), nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, nullable=False)
    first_seen: Mapped[object] = mapped_column(Date, nullable=False)
    last_seen: Mapped[object] = mapped_column(Date, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, nullable=False)
    evidence: Mapped[dict] = mapped_column(JSON_TYPE, nullable=False, default=dict)

    upload_session: Mapped["UploadSessionDB"] = relationship(back_populates="recurring_payments")


class SummaryDB(Base):
    __tablename__ = "summaries"

    upload_id: Mapped[str] = mapped_column(String(64), ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"), primary_key=True)
    summary_data: Mapped[dict] = mapped_column(JSON_TYPE, nullable=False)
    generated_at: Mapped[object] = mapped_column(DateTime(timezone=True), nullable=False)

    upload_session: Mapped["UploadSessionDB"] = relationship(back_populates="summary")


Index("ix_transactions_upload_date", TransactionDB.upload_id, TransactionDB.date)
Index("ix_transactions_upload_category", TransactionDB.upload_id, TransactionDB.category)
