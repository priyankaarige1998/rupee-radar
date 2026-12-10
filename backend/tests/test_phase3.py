from app.analytics.service import calculate_financial_summary


def test_summary_reconciles_spending_and_excludes_refunds_and_transfers():
    transactions = [
        {"transaction_id": "1", "date": "2026-11-02", "original_description": "Zomato", "cleaned_description": "Zomato", "amount": "1200", "direction": "expense", "category": "Food"},
        {"transaction_id": "2", "date": "2026-11-03", "original_description": "Salary", "cleaned_description": "Salary", "amount": "50000", "direction": "income", "category": "Salary"},
        {"transaction_id": "3", "date": "2026-11-04", "original_description": "Zomato reversal", "cleaned_description": "Zomato reversal", "amount": "200", "direction": "refund", "category": "Food"},
        {"transaction_id": "4", "date": "2026-11-05", "original_description": "Card payment", "cleaned_description": "Card payment", "amount": "5000", "direction": "transfer", "category": "Other"},
        {"transaction_id": "5", "date": "2026-11-06", "original_description": "Invalid", "cleaned_description": "Invalid", "amount": "NaN", "direction": "expense", "category": "Other"},
    ]

    summary = calculate_financial_summary("upload-1", transactions, [])

    assert summary.total_income == 50000
    assert summary.total_expenses == 1200
    assert summary.savings == 48800
    assert summary.savings_rate == 97.6
    assert summary.refund_total == 200
    assert summary.reversal_total == 200
    assert summary.transfer_total == 5000
    assert summary.category_totals == {"Food": 1200}
    assert sum(summary.category_totals.values()) == summary.total_expenses
    assert summary.monthly_spend == {"2026-11": 1200}
    assert summary.top_transactions[0]["transaction_id"] == "1"
    assert len(summary.insights) >= 3


def test_summary_handles_no_income_and_no_transactions():
    summary = calculate_financial_summary("empty", [], [])

    assert summary.total_income == 0
    assert summary.total_expenses == 0
    assert summary.savings == 0
    assert summary.savings_rate is None
    assert summary.category_percentages == {}
    assert len(summary.insights) >= 3


def test_summary_estimates_monthly_recurring_commitments():
    transactions = [
        {"date": "2026-11-01", "original_description": "NETFLIX", "cleaned_description": "Netflix", "amount": 600, "direction": "expense", "category": "Subscriptions"},
    ]
    recurring = [{
        "recurring_payment_id": "rec-1", "merchant_key": "netflix", "display_name": "Netflix",
        "category": "Subscriptions", "average_amount": 600, "frequency": "yearly",
        "occurrence_count": 2, "first_seen": "2025-11-01", "last_seen": "2026-11-01",
        "confidence": 0.9, "evidence": {},
    }]

    summary = calculate_financial_summary("upload-2", transactions, recurring)

    assert summary.recurring_commitments_monthly == 50
    insight = next(item for item in summary.insights if item.insight_type == "recurring_commitments")
    assert insight.supporting_values["monthly_amount"] == 50


def test_summary_endpoint_returns_upload_analytics():
    from fastapi.testclient import TestClient

    from app.main import app

    client = TestClient(app)
    response = client.post(
        "/api/uploads",
        files={"file": ("statement.csv", b"Date,Description,Debit,Credit\n2026-11-01,ACME Salary,,50000\n2026-11-02,Zomato,1200,\n2026-11-03,Zomato Refund,,200\n", "text/csv")},
    )
    upload_id = response.json()["upload_id"]

    summary_response = client.get(f"/api/uploads/{upload_id}/summary")
    assert summary_response.status_code == 200
    body = summary_response.json()
    assert body["total_income"] == 50000
    assert body["total_expenses"] == 1200
    assert body["refund_total"] == 200
    assert body["category_totals"]["Food"] == 1200
    assert len(body["insights"]) >= 3