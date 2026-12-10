import re

UPI_PREFIX = re.compile(r"^(upi[-_/ ]*|imps[-_/ ]*|neft[-_/ ]*|rtgs[-_/ ]*|pos[-_/ ]*|nach[-_/ ]*)", re.IGNORECASE)
REFERENCE_SUFFIX = re.compile(r"[-_/ ](?:ref|utr|txn|txnid)[-_/ a-z0-9]*$", re.IGNORECASE)
IDENTIFIER_SUFFIX = re.compile(r"[-_/ ]\d{6,}$")
REFUND_DESCRIPTION = re.compile(r"\b(refund|reversal|reversed|chargeback|voided|cancelled|canceled)\b", re.IGNORECASE)


def clean_description(description: str) -> str:
    text = " ".join(description.strip().split())
    text = UPI_PREFIX.sub("", text)
    text = REFERENCE_SUFFIX.sub("", text)
    text = IDENTIFIER_SUFFIX.sub("", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip(" -_/|").title()


def duplicate_key(date: str, cleaned_description: str, amount: str, direction: str) -> str:
    return f"{date}|{cleaned_description.lower()}|{amount}|{direction}"


def resolve_transfer(description: str) -> bool:
    lowered = description.lower()
    return any(term in lowered for term in ("cc payment", "card payment", "bank transfer", "transfer to", "transfer from", "atm withdrawal"))


def resolve_refund(description: str) -> bool:
    return bool(REFUND_DESCRIPTION.search(description))
