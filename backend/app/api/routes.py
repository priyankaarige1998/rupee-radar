import hashlib
import uuid
from datetime import date

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from ..analytics.service import calculate_financial_summary
from ..categorization.engine import categorize, normalize_merchant
from ..cleaning.clean_transaction import clean_description, duplicate_key, resolve_refund, resolve_transfer
from ..config import settings
from ..models.domain import Category, DataQualityWarning, ProcessingStatus, Transaction, TransactionDirection, UploadSession
from ..parsers.csv_parser import parse_csv
from ..recurrence.detector import detect_recurring
from ..storage.session_store import session_store

router = APIRouter(tags=["system"])


@router.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok", "service": "RupeeRadar"}


@router.post("/uploads", status_code=status.HTTP_201_CREATED)
async def upload_statement(file: UploadFile = File(...)) -> dict:
    if not file.filename:
        raise HTTPException(status_code=400, detail={"code": "invalid_file", "message": "A statement file is required."})

    extension = "." + file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if extension not in settings.supported_extensions:
        raise HTTPException(status_code=415, detail={"code": "unsupported_format", "message": "The uploaded file format is not supported."})

    content = await file.read()
    if not content:
        raise HTTPException(status_code=400, detail={"code": "invalid_file", "message": "The uploaded file is empty."})
    if len(content) > settings.max_upload_bytes:
        raise HTTPException(status_code=413, detail={"code": "file_too_large", "message": "The uploaded file exceeds the configured size limit."})

    if extension != ".csv":
        raise HTTPException(status_code=422, detail={"code": "unsupported_format", "message": "Only CSV statements are supported in Phase 1."})

    upload_id = str(uuid.uuid4())
    file_hash = hashlib.sha256(content).hexdigest()
    parsed, warnings, metadata = parse_csv(content)

    transactions: list[Transaction] = []
    seen: set[str] = set()
    period_dates: list[date] = []

    for row in parsed:
        direction = row["direction"]
        cleaned = clean_description(row["original_description"])
        if resolve_transfer(row["original_description"]):
            direction = TransactionDirection.TRANSFER
        elif direction == TransactionDirection.INCOME and resolve_refund(row["original_description"]):
            direction = TransactionDirection.REFUND

        key = duplicate_key(row["date"], cleaned, row["amount"], direction.value)
        if key in seen:
            warnings.append(DataQualityWarning(
                code="duplicate_transaction_detected",
                message=f"A duplicate-looking transaction was detected on row {row['source_row']}.",
                source_row=row["source_row"],
            ))
            continue
        seen.add(key)

        try:
            parsed_date = date.fromisoformat(row["date"])
            period_dates.append(parsed_date)
        except ValueError:
            continue

        category, confidence, category_source = categorize(cleaned, direction)
        needs_review = category == Category.OTHER and confidence < 0.5
        transaction_id = str(uuid.uuid5(uuid.NAMESPACE_URL, f"{upload_id}:{row['source_row']}:{key}"))

        transactions.append(Transaction(
            transaction_id=transaction_id,
            upload_id=upload_id,
            date=row["date"],
            original_description=row["original_description"],
            cleaned_description=cleaned or "Unspecified Merchant",
            amount=float(row["amount"]),
            direction=direction,
            category=category,
            category_confidence=confidence,
            category_source=category_source,
            needs_review=needs_review,
            source_row=row["source_row"],
        ))

    transaction_dicts = [transaction.model_dump(mode="json") for transaction in transactions]
    recurring_payments = detect_recurring(transaction_dicts)

    recurring_by_merchant: dict[str, str] = {
        payment.merchant_key: payment.recurring_payment_id for payment in recurring_payments
    }
    for transaction in transactions:
        merchant_key = normalize_merchant(transaction.original_description)
        if merchant_key in recurring_by_merchant:
            transaction.recurring_payment_id = recurring_by_merchant[merchant_key]

    valid_count = len(transactions)
    status_value = ProcessingStatus.COMPLETED if valid_count else ProcessingStatus.FAILED
    if valid_count and warnings:
        status_value = ProcessingStatus.PARTIAL

    session = UploadSession(
        upload_id=upload_id,
        original_filename=file.filename,
        file_hash=file_hash,
        format_type="csv",
        processing_status=status_value,
        statement_period_start=min(period_dates) if period_dates else None,
        statement_period_end=max(period_dates) if period_dates else None,
        data_quality_score=round(max(0.0, 1 - min(len(warnings) / max(valid_count, 1), 1)), 2),
    )

    stored = {
        "session": session.model_dump(mode="json"),
        "transactions": [transaction.model_dump(mode="json") for transaction in transactions],
        "warnings": [warning.model_dump(mode="json") for warning in warnings],
        "recurring_payments": [payment.model_dump(mode="json") for payment in recurring_payments],
        "metadata": metadata,
    }
    stored["summary"] = calculate_financial_summary(
        upload_id,
        stored["transactions"],
        stored["recurring_payments"],
        session.statement_period_start,
        session.statement_period_end,
    ).model_dump(mode="json")
    session_store.create(upload_id, stored)

    return {
        "upload_id": upload_id,
        "status": status_value.value,
        "format_type": "csv",
        "valid_row_count": valid_count,
        "warning_count": len(warnings),
        "recurring_count": len(recurring_payments),
    }


@router.get("/uploads/{upload_id}/status")
async def upload_status(upload_id: str) -> dict:
    stored = session_store.get(upload_id)
    if not stored:
        raise HTTPException(status_code=404, detail={"code": "upload_not_found", "message": "Upload session was not found."})

    session = stored["session"]
    return {
        "upload_id": upload_id,
        "status": session["processing_status"],
        "format_type": session.get("format_type"),
        "valid_row_count": len(stored["transactions"]),
        "warning_count": len(stored["warnings"]),
    }


@router.get("/uploads/{upload_id}/transactions")
async def get_transactions(upload_id: str) -> dict:
    stored = session_store.get(upload_id)
    if not stored:
        raise HTTPException(status_code=404, detail={"code": "upload_not_found", "message": "Upload session was not found."})

    return {
        "upload_id": upload_id,
        "transactions": stored["transactions"],
        "warnings": stored["warnings"],
    }


@router.get("/uploads/{upload_id}/recurring")
async def get_recurring(upload_id: str) -> dict:
    stored = session_store.get(upload_id)
    if not stored:
        raise HTTPException(status_code=404, detail={"code": "upload_not_found", "message": "Upload session was not found."})

    return {
        "upload_id": upload_id,
        "recurring_payments": stored.get("recurring_payments", []),
    }


@router.get("/uploads/{upload_id}/summary")
async def get_summary(upload_id: str) -> dict:
    stored = session_store.get(upload_id)
    if not stored:
        raise HTTPException(status_code=404, detail={"code": "upload_not_found", "message": "Upload session was not found."})

    return stored["summary"]


@router.delete("/uploads/{upload_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_upload(upload_id: str) -> None:
    if not session_store.delete(upload_id):
        raise HTTPException(status_code=404, detail={"code": "upload_not_found", "message": "Upload session was not found."})
