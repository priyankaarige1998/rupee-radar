from pydantic import BaseModel

from .domain import ProcessingStatus, Transaction


class ParseMetadata(BaseModel):
    format_type: str
    valid_row_count: int
    total_source_rows: int


class UploadResponse(BaseModel):
    upload_id: str
    status: ProcessingStatus
    format_type: str
    valid_row_count: int
    warning_count: int


class ProcessingStatusResponse(BaseModel):
    upload_id: str
    status: ProcessingStatus
    format_type: str | None = None
    valid_row_count: int = 0
    warning_count: int = 0


class TransactionsResponse(BaseModel):
    upload_id: str
    transactions: list[Transaction]
    warnings: list[dict]
