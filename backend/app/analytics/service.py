import re
from collections import defaultdict
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from ..categorization.engine import normalize_merchant
from ..models.domain import FinancialSummary, GeneratedInsight, RecurringPayment, TransactionDirection


def _amount(value: Any) -> Decimal | None:
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return amount if amount.is_finite() and amount >= 0 else None


def _money(value: Decimal) -> float:
    return float(value.quantize(Decimal("0.01")))


def _monthly_recurring_amount(payment: RecurringPayment) -> Decimal:
    amount = Decimal(str(payment.average_amount))
    frequency = payment.frequency.lower()
    if frequency == "weekly":
        return amount * Decimal(52) / Decimal(12)
    if frequency == "biweekly":
        return amount * Decimal(26) / Decimal(12)
    if frequency == "quarterly":
        return amount / Decimal(3)
    if frequency == "yearly":
        return amount / Decimal(12)
    interval = re.fullmatch(r"every (\d+(?:\.\d+)?) days", frequency)
    if interval:
        return amount * Decimal(30) / Decimal(interval.group(1))
    return amount


def _make_insights(
    income: Decimal,
    expenses: Decimal,
    savings: Decimal,
    savings_rate: Decimal | None,
    category_totals: dict[str, Decimal],
    top_transactions: list[dict[str, Any]],
    frequent_merchants: list[dict[str, Any]],
    recurring_payments: list[RecurringPayment],
    recurring_monthly: Decimal | None,
    refund_total: Decimal,
    period_start: date | None,
    period_end: date | None,
    completeness: float,
) -> list[GeneratedInsight]:
    period = f"{period_start.isoformat()} to {period_end.isoformat()}" if period_start and period_end else "the available statement period"
    insights: list[GeneratedInsight] = []

    if category_totals:
        category, amount = min(category_totals.items(), key=lambda item: (-item[1], item[0]))
        insights.append(GeneratedInsight(
            insight_type="largest_category",
            title="Largest spending category",
            description=f"{category} was your largest spending category at INR {_money(amount):,.2f} during {period}.",
            supporting_values={"category": category, "amount": _money(amount), "period_start": period_start, "period_end": period_end},
            confidence=0.95,
            data_completeness=completeness,
        ))
    else:
        insights.append(GeneratedInsight(
            insight_type="largest_category",
            title="Spending categories unavailable",
            description="No validated expense transactions were available to calculate category spending.",
            supporting_values={"expense_total": _money(expenses)},
            data_completeness=completeness,
        ))

    if top_transactions:
        transaction = top_transactions[0]
        merchant = transaction.get("merchant") or transaction.get("category") or "Unspecified transaction"
        insights.append(GeneratedInsight(
            insight_type="biggest_transaction",
            title="Biggest transaction",
            description=f"Your largest expense was INR {transaction['amount']:,.2f} for {merchant} on {transaction['date']}.",
            supporting_values={"amount": transaction["amount"], "merchant": merchant, "date": transaction["date"], "category": transaction["category"]},
            confidence=0.95,
            data_completeness=completeness,
        ))
    else:
        insights.append(GeneratedInsight(
            insight_type="biggest_transaction",
            title="No expense transactions",
            description="No validated expense transactions were available to identify a largest purchase.",
            supporting_values={"expense_total": _money(expenses)},
            data_completeness=completeness,
        ))

    if recurring_payments and recurring_monthly is not None:
        insights.append(GeneratedInsight(
            insight_type="recurring_commitments",
            title="Recurring commitments",
            description=f"{len(recurring_payments)} detected recurring payments represent approximately INR {_money(recurring_monthly):,.2f} per month.",
            supporting_values={"payment_count": len(recurring_payments), "monthly_amount": _money(recurring_monthly)},
            confidence=round(sum(payment.confidence for payment in recurring_payments) / len(recurring_payments), 2),
            data_completeness=completeness,
        ))
    else:
        insights.append(GeneratedInsight(
            insight_type="recurring_commitments",
            title="Recurring commitments unavailable",
            description="No recurring payments were detected with enough evidence to estimate a commitment.",
            supporting_values={"payment_count": 0},
            data_completeness=completeness,
        ))

    if frequent_merchants:
        merchant = frequent_merchants[0]
        insights.append(GeneratedInsight(
            insight_type="frequent_merchant",
            title="Most frequent merchant",
            description=f"{merchant['merchant']} appears most often in expenses, with {merchant['transaction_count']} transactions totaling INR {merchant['amount']:,.2f}.",
            supporting_values=merchant,
            confidence=0.85,
            data_completeness=completeness,
        ))

    if income > 0 and savings_rate is not None:
        if savings >= 0:
            description = f"You retained INR {_money(savings):,.2f}, or {_money(savings_rate):.1f}% of validated income, during {period}."
        else:
            description = f"Validated expenses exceeded income by INR {_money(abs(savings)):,.2f} during {period}."
        insights.append(GeneratedInsight(
            insight_type="savings",
            title="Savings and cash flow",
            description=description,
            supporting_values={"income": _money(income), "expenses": _money(expenses), "savings": _money(savings), "savings_rate": _money(savings_rate)},
            confidence=0.95,
            data_completeness=completeness,
        ))
    else:
        insights.append(GeneratedInsight(
            insight_type="savings",
            title="Savings rate unavailable",
            description="Income was not identified, so a savings rate cannot be calculated for this statement.",
            supporting_values={"income": _money(income), "expenses": _money(expenses), "refunds": _money(refund_total)},
            data_completeness=completeness,
        ))

    return insights


def calculate_financial_summary(
    upload_id: str,
    transactions: list[dict[str, Any]],
    recurring_payments: list[dict[str, Any]],
    period_start: date | str | None = None,
    period_end: date | str | None = None,
) -> FinancialSummary:
    income = Decimal(0)
    expenses = Decimal(0)
    refunds = Decimal(0)
    reversals = Decimal(0)
    transfers = Decimal(0)
    categories: dict[str, Decimal] = defaultdict(Decimal)
    monthly_spend: dict[str, Decimal] = defaultdict(Decimal)
    merchants: dict[str, dict[str, Any]] = {}
    valid_count = 0
    dated_transactions: list[tuple[dict[str, Any], Decimal, date]] = []

    for transaction in transactions:
        amount = _amount(transaction.get("amount"))
        direction = transaction.get("direction")
        try:
            transaction_date = date.fromisoformat(str(transaction.get("date", "")))
        except ValueError:
            continue
        if amount is None:
            continue
        valid_count += 1
        dated_transactions.append((transaction, amount, transaction_date))

        if direction == TransactionDirection.INCOME.value:
            income += amount
        elif direction == TransactionDirection.EXPENSE.value:
            expenses += amount
            category = str(transaction.get("category") or "Other")
            categories[category] += amount
            monthly_spend[transaction_date.strftime("%Y-%m")] += amount
            key = normalize_merchant(str(transaction.get("original_description") or transaction.get("cleaned_description") or ""))
            if key:
                item = merchants.setdefault(key, {"merchant": key.title(), "amount": Decimal(0), "transaction_count": 0})
                item["amount"] += amount
                item["transaction_count"] += 1
        elif direction == TransactionDirection.REFUND.value:
            refunds += amount
            description = str(transaction.get("original_description", ""))
            if re.search(r"\b(reversal|reversed|chargeback|void|cancelled)\b", description, re.IGNORECASE):
                reversals += amount
        elif direction == TransactionDirection.TRANSFER.value:
            transfers += amount

    if isinstance(period_start, str):
        period_start = date.fromisoformat(period_start) if period_start else None
    if isinstance(period_end, str):
        period_end = date.fromisoformat(period_end) if period_end else None

    category_total = sum(categories.values(), Decimal(0))
    category_totals = {name: _money(amount) for name, amount in sorted(categories.items())}
    category_percentages = {
        name: _money(amount * Decimal(100) / category_total)
        for name, amount in sorted(categories.items())
    } if category_total else {}
    largest_category = None
    if categories:
        name, amount = min(categories.items(), key=lambda item: (-item[1], item[0]))
        largest_category = {"category": name, "amount": _money(amount), "percentage": category_percentages[name]}

    top_transactions = []
    for transaction, amount, transaction_date in dated_transactions:
        if transaction.get("direction") != TransactionDirection.EXPENSE.value:
            continue
        description = str(transaction.get("original_description") or transaction.get("cleaned_description") or "")
        merchant = normalize_merchant(description).title() or str(transaction.get("category") or "Other")
        top_transactions.append({
            "transaction_id": transaction.get("transaction_id"),
            "date": transaction_date.isoformat(),
            "amount": _money(amount),
            "category": str(transaction.get("category") or "Other"),
            "merchant": merchant,
        })
    top_transactions.sort(key=lambda item: (-item["amount"], item["date"], item["merchant"]))
    top_transactions = top_transactions[:5]

    frequent_merchants = [
        {**item, "amount": _money(item["amount"])}
        for item in merchants.values()
    ]
    frequent_merchants.sort(key=lambda item: (-item["transaction_count"], -item["amount"], item["merchant"]))
    frequent_merchants = frequent_merchants[:5]

    recurring = [RecurringPayment.model_validate(payment) for payment in recurring_payments]
    recurring_monthly = sum((_monthly_recurring_amount(payment) for payment in recurring), Decimal(0)) if recurring else None
    savings = income - expenses
    savings_rate = savings * Decimal(100) / income if income else None
    completeness = round(valid_count / len(transactions), 2) if transactions else 0.0
    insights = _make_insights(
        income, expenses, savings, savings_rate, categories, top_transactions, frequent_merchants,
        recurring, recurring_monthly, refunds, period_start, period_end, completeness,
    )

    return FinancialSummary(
        upload_id=upload_id,
        period_start=period_start,
        period_end=period_end,
        total_income=_money(income),
        total_expenses=_money(expenses),
        savings=_money(savings),
        savings_rate=_money(savings_rate) if savings_rate is not None else None,
        category_totals=category_totals,
        category_percentages=category_percentages,
        monthly_spend={month: _money(amount) for month, amount in sorted(monthly_spend.items())},
        largest_category=largest_category,
        top_transactions=top_transactions,
        frequent_merchants=frequent_merchants,
        refund_total=_money(refunds),
        reversal_total=_money(reversals),
        transfer_total=_money(transfers),
        recurring_commitments_monthly=_money(recurring_monthly) if recurring_monthly is not None else None,
        recurring_payments=recurring,
        insights=insights,
        data_completeness=completeness,
    )