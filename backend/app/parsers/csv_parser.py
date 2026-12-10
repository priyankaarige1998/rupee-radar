import csv
import io
from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from ..models.domain import DataQualityWarning, TransactionDirection


DATE_FORMATS = (
    "%Y-%m-%d",
    "%d/%m/%Y",
    "%d-%m-%Y",
    "%d %b %Y",
    "%d %B %Y",
    "%m/%d/%Y",
)

DATE_ALIASES = ("date", "transaction date", "txn date", "value date")
DESCRIPTION_ALIASES = ("description", "narration", "details", "merchant", "particulars", "memo")
AMOUNT_ALIASES = ("amount", "transaction amount", "txn amount")
DEBIT_ALIASES = ("debit", "withdrawal", "debit amount", "dr")
CREDIT_ALIASES = ("credit", "deposit", "credit amount", "cr")
DIRECTION_ALIASES = ("direction", "type", "transaction type")


def _normalize_header(value: str) -> str:
    return " ".join(value.lower().replace("_", " ").replace("-", " ").split())


def _find_column(fieldnames: list[str], aliases: tuple[str, ...]) -> str | None:
    normalized = {_normalize_header(name): name for name in fieldnames}
    for alias in aliases:
        if alias in normalized:
            return normalized[alias]
    return None


def parse_date(value: Any) -> tuple[str | None, str | None]:
    if value is None:
        return None, "missing_date"
    text = str(value).strip()
    if not text:
        return None, "missing_date"
    for date_format in DATE_FORMATS:
        try:
            return datetime.strptime(text, date_format).date().isoformat(), None
        except ValueError:
            continue
    return None, "invalid_date"


def parse_amount(value: Any) -> tuple[Decimal | None, str | None]:
    if value is None:
        return None, "missing_amount"
    text = str(value).strip()
    if not text:
        return None, "missing_amount"

    text = text.replace("₹", "").replace("INR", "").replace(" ", "")
    text = text.replace(",", "")
    if text.endswith("-"):
        text = "-" + text[:-1]

    if text.startswith("(") and text.endswith(")"):
        text = "-" + text[1:-1]

    try:
        amount = Decimal(text)
    except InvalidOperation:
        return None, "invalid_amount"
    if not amount.is_finite():
        return None, "invalid_amount"
    return abs(amount), None


def detect_direction(row: dict[str, Any], amount: Decimal, columns: dict[str, str | None]) -> TransactionDirection:
    direction_column = columns["direction"]
    if direction_column:
        raw_direction = str(row.get(direction_column, "")).strip().lower()
        if raw_direction in {"credit", "cr", "deposit", "income", "salary"}:
            return TransactionDirection.INCOME
        if raw_direction in {"debit", "dr", "withdrawal", "expense", "purchase"}:
            return TransactionDirection.EXPENSE

    debit_column = columns["debit"]
    credit_column = columns["credit"]
    if debit_column and str(row.get(debit_column, "")).strip():
        return TransactionDirection.EXPENSE
    if credit_column and str(row.get(credit_column, "")).strip():
        return TransactionDirection.INCOME

    amount_column = columns["amount"]
    if amount_column:
        raw_amount = str(row.get(amount_column, "")).strip()
        if raw_amount.startswith("-") or raw_amount.startswith("("):
            return TransactionDirection.EXPENSE

    return TransactionDirection.UNKNOWN


def parse_csv(content: bytes) -> tuple[list[dict[str, Any]], list[DataQualityWarning], dict[str, Any]]:
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))

    if not reader.fieldnames:
        return [], [DataQualityWarning(code="missing_headers", message="No CSV headers were detected.")], {}

    fieldnames = [name for name in reader.fieldnames if name]
    columns = {
        "date": _find_column(fieldnames, DATE_ALIASES),
        "description": _find_column(fieldnames, DESCRIPTION_ALIASES),
        "amount": _find_column(fieldnames, AMOUNT_ALIASES),
        "debit": _find_column(fieldnames, DEBIT_ALIASES),
        "credit": _find_column(fieldnames, CREDIT_ALIASES),
        "direction": _find_column(fieldnames, DIRECTION_ALIASES),
    }

    warnings: list[DataQualityWarning] = []
    transactions: list[dict[str, Any]] = []

    if not columns["date"]:
        warnings.append(DataQualityWarning(code="missing_date_column", message="No date column was detected."))
    if not columns["description"]:
        warnings.append(DataQualityWarning(code="missing_description_column", message="No description column was detected."))
    if not any((columns["amount"], columns["debit"], columns["credit"])):
        warnings.append(DataQualityWarning(code="missing_amount_column", message="No amount, debit, or credit column was detected."))

    if not columns["date"] or not any((columns["amount"], columns["debit"], columns["credit"])):
        return transactions, warnings, columns

    for source_row, row in enumerate(reader, start=2):
        date_value, date_error = parse_date(row.get(columns["date"], "")) if columns["date"] else (None, "missing_date")
        if date_error:
            warnings.append(DataQualityWarning(code=date_error, message=f"Transaction date could not be parsed on row {source_row}.", source_row=source_row))

        raw_amount: Any = None
        if columns["debit"] and str(row.get(columns["debit"], "")).strip():
            raw_amount = row.get(columns["debit"])
        elif columns["credit"] and str(row.get(columns["credit"], "")).strip():
            raw_amount = row.get(columns["credit"])
        elif columns["amount"]:
            raw_amount = row.get(columns["amount"])

        amount, amount_error = parse_amount(raw_amount)
        if amount_error:
            warnings.append(DataQualityWarning(code=amount_error, message=f"Transaction amount could not be parsed on row {source_row}.", source_row=source_row))

        description = ""
        if columns["description"]:
            description = str(row.get(columns["description"], "")).strip()

        if date_value is None or amount is None:
            continue

        direction = detect_direction(row, amount, columns)
        if direction == TransactionDirection.UNKNOWN:
            warnings.append(DataQualityWarning(code="ambiguous_transaction_direction", message=f"Transaction direction is ambiguous on row {source_row}.", source_row=source_row))

        transactions.append({
            "date": date_value,
            "original_description": description,
            "amount": str(amount),
            "direction": direction,
            "source_row": source_row,
        })

    if not transactions:
        warnings.append(DataQualityWarning(code="few_rows_found", message="No valid transaction rows were found in the statement."))

    metadata = {"columns": columns, "valid_row_count": len(transactions)}
    return transactions, warnings, metadata
