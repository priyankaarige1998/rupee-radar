from datetime import datetime

from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import relationship

from ..database import Base


class UploadSessionDB(Base):
    __tablename__ = "upload_sessions"

    upload_id = Column(String, primary_key=True, index=True)

    original_filename = Column(String, nullable=False)
    file_hash = Column(String, nullable=True)
    format_type = Column(String, nullable=True)

    upload_time = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    processing_status = Column(String, nullable=False)

    statement_period_start = Column(Date, nullable=True)
    statement_period_end = Column(Date, nullable=True)

    data_quality_score = Column(Float, nullable=True)

    deletion_status = Column(
        String,
        default="active",
        nullable=False,
    )

    metadata_json = Column(JSONB, nullable=True)

    transactions = relationship(
        "TransactionDB",
        back_populates="upload",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    warnings = relationship(
        "WarningDB",
        back_populates="upload",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    recurring_payments = relationship(
        "RecurringPaymentDB",
        back_populates="upload",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )

    summary = relationship(
        "SummaryDB",
        back_populates="upload",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class TransactionDB(Base):
    __tablename__ = "transactions"

    transaction_id = Column(String, primary_key=True)

    upload_id = Column(
        String,
        ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    date = Column(Date, nullable=False)

    original_description = Column(Text, nullable=False)
    cleaned_description = Column(Text, nullable=False)

    amount = Column(Numeric(18, 2), nullable=False)

    direction = Column(String, nullable=False)
    category = Column(String, nullable=False)

    category_confidence = Column(Float, nullable=True)
    category_source = Column(String, nullable=False)

    recurring_payment_id = Column(String, nullable=True)

    needs_review = Column(Boolean, default=False, nullable=False)
    source_row = Column(Integer, nullable=True)

    upload = relationship(
        "UploadSessionDB",
        back_populates="transactions",
    )

    __table_args__ = (
        Index("ix_transactions_upload_date", "upload_id", "date"),
        Index("ix_transactions_category", "category"),
    )


class WarningDB(Base):
    __tablename__ = "warnings"

    id = Column(Integer, primary_key=True, autoincrement=True)

    upload_id = Column(
        String,
        ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    code = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    source_row = Column(Integer, nullable=True)

    upload = relationship(
        "UploadSessionDB",
        back_populates="warnings",
    )


class RecurringPaymentDB(Base):
    __tablename__ = "recurring_payments"

    recurring_payment_id = Column(String, primary_key=True)

    upload_id = Column(
        String,
        ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    merchant_key = Column(String, nullable=False)
    display_name = Column(String, nullable=False)
    category = Column(String, nullable=False)

    average_amount = Column(Numeric(18, 2), nullable=False)

    frequency = Column(String, nullable=False)
    occurrence_count = Column(Integer, nullable=False)

    first_seen = Column(Date, nullable=False)
    last_seen = Column(Date, nullable=False)

    confidence = Column(Float, nullable=False)

    evidence = Column(JSONB, nullable=False, default=dict)

    upload = relationship(
        "UploadSessionDB",
        back_populates="recurring_payments",
    )


class SummaryDB(Base):
    __tablename__ = "summaries"

    upload_id = Column(
        String,
        ForeignKey("upload_sessions.upload_id", ondelete="CASCADE"),
        primary_key=True,
    )

    summary_data = Column(JSONB, nullable=False)

    generated_at = Column(
        DateTime(timezone=True),
        default=datetime.utcnow,
        nullable=False,
    )

    upload = relationship(
        "UploadSessionDB",
        back_populates="summary",
    )