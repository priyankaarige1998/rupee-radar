from app.categorization.engine import categorize, normalize_merchant
from app.models.domain import Category, TransactionDirection
from app.recurrence.detector import detect_recurring


def test_category_rules():
    category, confidence, source = categorize("UPI NETFLIX MONTHLY", TransactionDirection.EXPENSE)
    assert category == Category.SUBSCRIPTIONS
    assert confidence >= 0.9
    assert "rule" in source


def test_merchant_normalization_removes_reference_numbers():
    key = normalize_merchant("UPI-ZOMATO-1234567")
    assert key == "zomato"


def test_recurring_detector_finds_monthly_subscription():
    transactions = [
        {"date": "2026-09-05", "original_description": "NETFLIX MONTHLY", "cleaned_description": "Netflix Monthly", "amount": 649, "direction": "expense", "category": "Subscriptions"},
        {"date": "2026-10-05", "original_description": "NETFLIX MONTHLY", "cleaned_description": "Netflix Monthly", "amount": 649, "direction": "expense", "category": "Subscriptions"},
        {"date": "2026-11-05", "original_description": "NETFLIX MONTHLY", "cleaned_description": "Netflix Monthly", "amount": 649, "direction": "expense", "category": "Subscriptions"},
    ]

    recurring = detect_recurring(transactions)

    assert len(recurring) == 1
    assert recurring[0].frequency == "monthly"
    assert recurring[0].occurrence_count == 3
    assert recurring[0].average_amount == 649
