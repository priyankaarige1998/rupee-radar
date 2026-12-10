from datetime import date, datetime
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class ProcessingStatus(str, Enum):
    UPLOADED = "uploaded"
    VALIDATING = "validating"
    PARSING = "parsing"
    CLEANING = "cleaning"
    CATEGORIZING = "categorizing"
    RECURRENCE_DETECTION = "recurrence_detection"
    ANALYTICS = "analytics"
    COMPLETED = "completed"
    PARTIAL = "partial"
    FAILED = "failed"


class TransactionDirection(str, Enum):
    INCOME = "income"
    EXPENSE = "expense"
    TRANSFER = "transfer"
    REFUND = "refund"
    UNKNOWN = "unknown"


class Category(str, Enum):
    FOOD = "Food"
    TRAVEL = "Travel"
    SHOPPING = "Shopping"
    BILLS = "Bills"
    EMI = "EMI"
    SUBSCRIPTIONS = "Subscriptions"
    SALARY = "Salary"
    RENT = "Rent"
    INVESTMENTS = "Investments"
    OTHER = "Other"


class DataQualityWarning(BaseModel):
    code: str
    message: str
    source_row: int | None = None


class UploadSession(BaseModel):
    upload_id: str
    original_filename: str
    file_hash: str | None = None
    format_type: str | None = None
    upload_time: datetime = Field(default_factory=datetime.utcnow)
    processing_status: ProcessingStatus = ProcessingStatus.UPLOADED
    statement_period_start: date | None = None
    statement_period_end: date | None = None
    data_quality_score: float | None = None
    deletion_status: str = "active"


class Transaction(BaseModel):
    transaction_id: str
    upload_id: str
    date: date
    original_description: str
    cleaned_description: str
    amount: float
    direction: TransactionDirection = TransactionDirection.UNKNOWN
    category: Category = Category.OTHER
    category_confidence: float | None = None
    category_source: str = "unknown"
    recurring_payment_id: str | None = None
    needs_review: bool = False
    source_row: int | None = None


class RecurringPayment(BaseModel):
    recurring_payment_id: str
    merchant_key: str
    display_name: str
    category: Category
    average_amount: float
    frequency: str
    occurrence_count: int
    first_seen: date
    last_seen: date
    confidence: float
    evidence: dict[str, Any] = Field(default_factory=dict)


class GeneratedInsight(BaseModel):
    insight_type: str
    title: str
    description: str
    supporting_values: dict[str, Any] = Field(default_factory=dict)
    confidence: float = 0
    data_completeness: float = 0


class FinancialSummary(BaseModel):
    upload_id: str
    period_start: date | None = None
    period_end: date | None = None
    total_income: float = 0
    total_expenses: float = 0
    savings: float = 0
    savings_rate: float | None = None
    category_totals: dict[str, float] = Field(default_factory=dict)
    category_percentages: dict[str, float] = Field(default_factory=dict)
    monthly_spend: dict[str, float] = Field(default_factory=dict)
    largest_category: dict[str, Any] | None = None
    top_transactions: list[dict[str, Any]] = Field(default_factory=list)
    frequent_merchants: list[dict[str, Any]] = Field(default_factory=list)
    refund_total: float = 0
    reversal_total: float = 0
    transfer_total: float = 0
    recurring_commitments_monthly: float | None = None
    recurring_payments: list[RecurringPayment] = Field(default_factory=list)
    insights: list[GeneratedInsight] = Field(default_factory=list)
    data_completeness: float = 0
    generated_at: datetime = Field(default_factory=datetime.utcnow)
