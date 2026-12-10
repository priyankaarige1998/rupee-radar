from app.cleaning.clean_transaction import clean_description, duplicate_key


def test_clean_description_removes_upi_prefix():
    assert clean_description("UPI-ZOMATO/1234567") == "Zomato"


def test_duplicate_key_is_stable():
    key = duplicate_key("2026-11-01", "Netflix", "649", "expense")
    assert key == "2026-11-01|netflix|649|expense"
