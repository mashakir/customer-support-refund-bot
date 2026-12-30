import pytest

from agents.eligibility_agent import eligibility_agent


@pytest.mark.parametrize("order, item, customer, reason", [
    ("ORD1", "ITEM1", "CUST01", "Item has not been delivered"),
    ("ORD5", "ITEM5", "CUST02", "Return request is required"),
    ("ORD6", "ITEM6", "CUST02", "Item condition is not eligible"),
    ("ORD4", "ITEM4", "CUST02", "Item has already been refunded"),
    ("ORD3", "ITEM3", "CUST02", "Refund window has expired"),
    ("ORD2", "NOPE", "CUST02", "Order or item not found"),
    ("NOPE", "ITEM2", "CUST02", "Order or item not found"),
])
def test_ineligible_reasons(orders_file, order, item, customer, reason):
    result = eligibility_agent(order, item, customer)

    assert result["eligible"] is False
    assert result["reason"] == reason


def test_eligible_item(orders_file):
    result = eligibility_agent("ORD2", "ITEM2", "CUST02")

    assert result["eligible"] is True
    assert result["amount"] == 100
    assert result["item_name"] == "Headphones"
    assert result["requires_approval"] is False


def test_high_value_item_requires_approval(orders_file):
    result = eligibility_agent("ORD7", "ITEM7", "CUST02")

    assert result["eligible"] is True
    assert result["amount"] == 900
    assert result["requires_approval"] is True


def test_other_customers_order_looks_missing(orders_file):
    """Someone else's order must be indistinguishable from a missing one."""
    result = eligibility_agent("ORD2", "ITEM2", "CUST01")

    assert result["eligible"] is False
    assert result["reason"] == "Order or item not found"
