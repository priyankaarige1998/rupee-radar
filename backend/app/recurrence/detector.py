import statistics
import uuid
from collections import defaultdict
from datetime import date

from ..categorization.engine import normalize_merchant
from ..models.domain import Category, RecurringPayment, TransactionDirection


def _frequency(interval: float) -> str:
    if 6 <= interval <= 8:
        return "weekly"
    if 12 <= interval <= 16:
        return "biweekly"
    if 26 <= interval <= 32:
        return "monthly"
    if 88 <= interval <= 95:
        return "quarterly"
    if 350 <= interval <= 380:
        return "yearly"
    return f"every {round(interval)} days"


def detect_recurring(transactions: list[dict]) -> list[RecurringPayment]:
    groups: dict[str, list[dict]] = defaultdict(list)

    for transaction in transactions:
        if transaction.get("direction") not in (TransactionDirection.EXPENSE.value, "expense"):
            continue
        if transaction.get("category") == Category.OTHER.value:
            continue

        merchant_key = normalize_merchant(transaction["original_description"])
        if merchant_key:
            groups[merchant_key].append(transaction)

    recurring: list[RecurringPayment] = []

    for merchant_key, records in groups.items():
        if len(records) < 2:
            continue

        records.sort(key=lambda item: item["date"])
        dates = [date.fromisoformat(item["date"]) for item in records]
        intervals = [(dates[index] - dates[index - 1]).days for index in range(1, len(dates))]
        if not intervals:
            continue

        median_interval = float(statistics.median(intervals))
        interval_variance = statistics.pstdev(intervals) if len(intervals) > 1 else 0
        known_frequency = (
            6 <= median_interval <= 8
            or 12 <= median_interval <= 16
            or 26 <= median_interval <= 32
            or 88 <= median_interval <= 95
            or 350 <= median_interval <= 380
        )
        if not known_frequency or interval_variance > 15:
            continue

        amounts = [float(item["amount"]) for item in records]
        average_amount = statistics.mean(amounts)
        amount_variation = max(abs(amount - average_amount) / average_amount for amount in amounts) if average_amount else 1
        if amount_variation > 0.15:
            continue

        category_value = records[0].get("category", Category.OTHER.value)
        try:
            category = Category(category_value)
        except ValueError:
            category = Category.OTHER

        interval_score = max(0.0, 1 - min(interval_variance / 30, 1))
        count_score = min(len(records) / 4, 1)
        amount_score = max(0.0, 1 - amount_variation)
        confidence = round((0.45 * interval_score) + (0.25 * count_score) + (0.30 * amount_score), 2)

        recurring.append(RecurringPayment(
            recurring_payment_id=str(uuid.uuid4()),
            merchant_key=merchant_key,
            display_name=records[0].get("cleaned_description") or merchant_key.title(),
            category=category,
            average_amount=round(average_amount, 2),
            frequency=_frequency(median_interval),
            occurrence_count=len(records),
            first_seen=dates[0],
            last_seen=dates[-1],
            confidence=confidence,
            evidence={
                "median_interval_days": round(median_interval, 1),
                "interval_variance_days": round(interval_variance, 1),
                "amount_variation": round(amount_variation, 3),
            },
        ))

    return sorted(recurring, key=lambda item: item.confidence, reverse=True)
