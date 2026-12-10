from app.models.domain import TransactionDirection
from app.parsers.csv_parser import parse_csv


def test_parse_csv_separate_credit_and_debit_columns():
    content = b"Date,Description,Debit,Credit\n2026-11-01,ACME Salary,,85000\n2026-11-02,Zomato,1250,\n"

    transactions, warnings, metadata = parse_csv(content)

    assert len(transactions) == 2
    assert transactions[0]["direction"] == TransactionDirection.INCOME
    assert transactions[1]["direction"] == TransactionDirection.EXPENSE
    assert not any(warning.code == "missing_amount_column" for warning in warnings)


def test_parse_csv_reports_invalid_date():
    content = b"Date,Description,Amount\n31/02/2026,Zomato,1250\n"

    transactions, warnings, metadata = parse_csv(content)

    assert transactions == []
    assert any(warning.code == "invalid_date" for warning in warnings)
