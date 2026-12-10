import re
from ..models.domain import Category, TransactionDirection


CATEGORY_RULES: tuple[tuple[Category, tuple[str, ...], float], ...] = (
    (Category.SALARY, ("salary", "payroll", "wages", "employer", "acme corp"), 0.95),
    (Category.RENT, ("rent", "lease", "landlord", "housing society", "maintenance society"), 0.93),
    (Category.EMI, ("emi", "loan repayment", "mortgage", "home loan", "car loan", "bajaj fin", "hdfc loan"), 0.96),
    (Category.SUBSCRIPTIONS, ("netflix", "spotify", "prime video", "hotstar", "youtube", "icloud", "adobe", "microsoft 365", "subscription", "membership"), 0.94),
    (Category.BILLS, ("electricity", "water bill", "gas bill", "broadband", "internet", "airtel", "jio", "vodafone", "bsnl", "mobile bill", "utility"), 0.92),
    (Category.INVESTMENTS, ("sip", "mutual fund", "demat", "zerodha", "groww", "upstox", "nps", "investment"), 0.94),
    (Category.FOOD, ("zomato", "swiggy", "restaurant", "cafe", "dominos", "pizza", "grocery", "grofers", "bigbasket", "blinkit", "food"), 0.91),
    (Category.TRAVEL, ("uber", "ola", "rapido", "irctc", "indigo", "air india", "spicejet", "flight", "railway", "taxi", "hotel", "fuel", "petrol", "diesel"), 0.92),
    (Category.SHOPPING, ("amazon", "flipkart", "myntra", "ajio", "meesho", "mall", "retail", "shopping", "ecommerce"), 0.91),
)


def normalize_merchant(description: str) -> str:
    text = description.lower()
    text = re.sub(r"\b(upi|imps|neft|rtgs|pos|nach)\b", " ", text)
    text = re.sub(r"\b(?:ref|utr|txn|txnid)[-_/: a-z0-9]*$", " ", text)
    text = re.sub(r"[^a-z0-9]+", " ", text)
    text = re.sub(r"\b\d{4,}\b", " ", text)
    return " ".join(text.split())


def categorize(description: str, direction: TransactionDirection) -> tuple[Category, float, str]:
    merchant_key = normalize_merchant(description)

    if direction == TransactionDirection.INCOME:
        for category, keywords, confidence in CATEGORY_RULES:
            if category == Category.SALARY:
                if any(keyword in merchant_key for keyword in keywords):
                    return category, confidence, "rule: salary or payroll description"
        return Category.SALARY if any(word in merchant_key for word in ("salary", "payroll", "wages")) else Category.OTHER, 0.55 if any(word in merchant_key for word in ("salary", "payroll", "wages")) else 0.35, "rule: income fallback"

    if direction in (TransactionDirection.TRANSFER, TransactionDirection.REFUND):
        return Category.OTHER, 0.45, "context: transfer or refund"

    for category, keywords, confidence in CATEGORY_RULES:
        if any(keyword in merchant_key for keyword in keywords):
            return category, confidence, f"rule: matched {category.value.lower()} keyword"

    return Category.OTHER, 0.35, "fallback: no category rule matched"
