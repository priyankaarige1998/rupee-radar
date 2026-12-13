from datetime import date, datetime
from decimal import Decimal

from sqlalchemy.orm import Session

from ..database import SessionLocal
from .db_models import (
    UploadSessionDB,
    TransactionDB,
    WarningDB,
    RecurringPaymentDB,
    SummaryDB,
)


def parse_date(value):
    if value is None or isinstance(value, date):
        return value
    return date.fromisoformat(value)


def parse_datetime(value):
    if value is None or isinstance(value, datetime):
        return value
    return datetime.fromisoformat(value)


class SessionStore:

    def _save_session(self, db: Session, upload_id: str, data: dict):

        session_data = data["session"]

        upload = UploadSessionDB(
            upload_id=upload_id,
            original_filename=session_data["original_filename"],
            file_hash=session_data.get("file_hash"),
            format_type=session_data.get("format_type"),
            upload_time=parse_datetime(session_data.get("upload_time")),
            processing_status=session_data["processing_status"],
            statement_period_start=parse_date(
                session_data.get("statement_period_start")
            ),
            statement_period_end=parse_date(
                session_data.get("statement_period_end")
            ),
            data_quality_score=session_data.get("data_quality_score"),
            deletion_status=session_data.get("deletion_status", "active"),
            metadata_json=data.get("metadata"),
        )

        db.add(upload)

        for item in data.get("transactions", []):

            db.add(TransactionDB(
                transaction_id=item["transaction_id"],
                upload_id=upload_id,
                date=parse_date(item["date"]),
                original_description=item["original_description"],
                cleaned_description=item["cleaned_description"],
                amount=Decimal(str(item["amount"])),
                direction=item["direction"],
                category=item["category"],
                category_confidence=item.get("category_confidence"),
                category_source=item.get("category_source", "unknown"),
                recurring_payment_id=item.get("recurring_payment_id"),
                needs_review=item.get("needs_review", False),
                source_row=item.get("source_row"),
            ))

        for item in data.get("warnings", []):

            db.add(WarningDB(
                upload_id=upload_id,
                code=item["code"],
                message=item["message"],
                source_row=item.get("source_row"),
            ))

        for item in data.get("recurring_payments", []):

            db.add(RecurringPaymentDB(
                recurring_payment_id=item["recurring_payment_id"],
                upload_id=upload_id,
                merchant_key=item["merchant_key"],
                display_name=item["display_name"],
                category=item["category"],
                average_amount=Decimal(str(item["average_amount"])),
                frequency=item["frequency"],
                occurrence_count=item["occurrence_count"],
                first_seen=parse_date(item["first_seen"]),
                last_seen=parse_date(item["last_seen"]),
                confidence=item["confidence"],
                evidence=item.get("evidence", {}),
            ))

        if data.get("summary") is not None:

            db.add(SummaryDB(
                upload_id=upload_id,
                summary_data=data["summary"],
                generated_at=parse_datetime(
                    data["summary"].get("generated_at")
                ),
            ))

    def create(self, upload_id: str, session: dict) -> dict:

        with SessionLocal() as db:
            try:
                self._save_session(db, upload_id, session)
                db.commit()
                return self.get(upload_id)

            except Exception:
                db.rollback()
                raise

    def get(self, upload_id: str) -> dict | None:

        with SessionLocal() as db:

            upload = db.get(UploadSessionDB, upload_id)

            if upload is None:
                return None

            transactions = db.query(TransactionDB).filter_by(
                upload_id=upload_id
            ).all()

            warnings = db.query(WarningDB).filter_by(
                upload_id=upload_id
            ).all()

            recurring = db.query(RecurringPaymentDB).filter_by(
                upload_id=upload_id
            ).all()

            summary = db.get(SummaryDB, upload_id)

            return {
                "session": {
                    "upload_id": upload.upload_id,
                    "original_filename": upload.original_filename,
                    "file_hash": upload.file_hash,
                    "format_type": upload.format_type,
                    "upload_time": upload.upload_time.isoformat(),
                    "processing_status": upload.processing_status,
                    "statement_period_start": (
                        upload.statement_period_start.isoformat()
                        if upload.statement_period_start else None
                    ),
                    "statement_period_end": (
                        upload.statement_period_end.isoformat()
                        if upload.statement_period_end else None
                    ),
                    "data_quality_score": upload.data_quality_score,
                    "deletion_status": upload.deletion_status,
                },

                "transactions": [
                    {
                        "transaction_id": t.transaction_id,
                        "upload_id": t.upload_id,
                        "date": t.date.isoformat(),
                        "original_description": t.original_description,
                        "cleaned_description": t.cleaned_description,
                        "amount": float(t.amount),
                        "direction": t.direction,
                        "category": t.category,
                        "category_confidence": t.category_confidence,
                        "category_source": t.category_source,
                        "recurring_payment_id": t.recurring_payment_id,
                        "needs_review": t.needs_review,
                        "source_row": t.source_row,
                    }
                    for t in transactions
                ],

                "warnings": [
                    {
                        "code": w.code,
                        "message": w.message,
                        "source_row": w.source_row,
                    }
                    for w in warnings
                ],

                "recurring_payments": [
                    {
                        "recurring_payment_id": r.recurring_payment_id,
                        "merchant_key": r.merchant_key,
                        "display_name": r.display_name,
                        "category": r.category,
                        "average_amount": float(r.average_amount),
                        "frequency": r.frequency,
                        "occurrence_count": r.occurrence_count,
                        "first_seen": r.first_seen.isoformat(),
                        "last_seen": r.last_seen.isoformat(),
                        "confidence": r.confidence,
                        "evidence": r.evidence,
                    }
                    for r in recurring
                ],

                "summary": summary.summary_data if summary else None,

                "metadata": upload.metadata_json,
            }

    def update(self, upload_id: str, session: dict) -> dict:

        with SessionLocal() as db:
            try:
                upload = db.get(UploadSessionDB, upload_id)

                if upload is None:
                    raise KeyError(upload_id)

                db.delete(upload)
                db.flush()

                self._save_session(db, upload_id, session)

                db.commit()

            except Exception:
                db.rollback()
                raise

        return self.get(upload_id)

    def delete(self, upload_id: str) -> bool:

        with SessionLocal() as db:
            try:
                upload = db.get(UploadSessionDB, upload_id)

                if upload is None:
                    return False

                db.delete(upload)
                db.commit()

                return True

            except Exception:
                db.rollback()
                raise


session_store = SessionStore()