import json

from agents.order_agent import order_agent
from agents.refund_agent import refund_agent
from tools import order_tools


def _saved(orders_file):
    return json.loads(orders_file.read_text(encoding="utf-8"))


def test_refund_is_written_to_file(orders_file):
    result = refund_agent("ORD2", "ITEM2", "CUST02")

    assert result["success"] is True
    assert result["amount"] == 100

    item = _saved(orders_file)["orders"][0]["items"][0]
    assert item["refund_status"] == "refunded"
    assert item["refund_amount"] == 100
    assert item["refund_id"] == result["refund_id"]
    assert item["refund_date"]


def test_second_refund_is_rejected(orders_file):
    refund_agent("ORD2", "ITEM2", "CUST02")
    again = refund_agent("ORD2", "ITEM2", "CUST02")

    assert again["success"] is False
    assert again["message"] == "Already refunded"


def test_refund_without_return_request_is_rejected(orders_file):
    result = refund_agent("ORD5", "ITEM5", "CUST02")

    assert result["success"] is False
    assert result["message"] == "No return request exists"


def test_refund_rechecks_the_policy(orders_file):
    """issue_refund must not trust that eligibility was checked earlier."""
    expired = refund_agent("ORD3", "ITEM3", "CUST02")
    bad_condition = refund_agent("ORD6", "ITEM6", "CUST02")
    undelivered = refund_agent("ORD1", "ITEM1", "CUST01")

    assert expired["message"] == "Refund window has expired"
    assert bad_condition["message"] == "Item condition is not eligible"
    assert undelivered["success"] is False


def test_cannot_refund_another_customers_order(orders_file):
    before = orders_file.read_text(encoding="utf-8")

    result = refund_agent("ORD2", "ITEM2", "CUST01")

    assert result["success"] is False
    assert result["message"] == "Order or item not found"
    assert orders_file.read_text(encoding="utf-8") == before


def test_failed_refund_does_not_change_the_file(orders_file):
    before = orders_file.read_text(encoding="utf-8")

    refund_agent("ORD5", "ITEM5", "CUST02")

    assert orders_file.read_text(encoding="utf-8") == before


def test_save_leaves_valid_json_and_no_temp_files(orders_file):
    refund_agent("ORD2", "ITEM2", "CUST02")

    assert _saved(orders_file)["orders"]
    assert list(orders_file.parent.glob(".orders-*.tmp")) == []


def test_failed_save_keeps_the_original_file(orders_file, monkeypatch):
    before = orders_file.read_text(encoding="utf-8")

    def explode(*args, **kwargs):
        raise OSError("disk full")

    monkeypatch.setattr(order_tools.os, "replace", explode)

    try:
        order_tools.save_orders({"orders": []})
    except OSError:
        pass

    assert orders_file.read_text(encoding="utf-8") == before
    assert list(orders_file.parent.glob(".orders-*.tmp")) == []


def test_order_lookup_respects_the_owner(orders_file):
    mine = order_agent("ORD2", "CUST02")
    theirs = order_agent("ORD2", "CUST01")
    missing = order_agent("NOPE", "CUST02")

    assert mine["status"] == "delivered"
    assert theirs == {"success": False, "message": "Order ORD2 not found"}
    assert missing["success"] is False


def test_customer_exists(orders_file):
    assert order_tools.customer_exists("CUST01") is True
    assert order_tools.customer_exists("CUST99") is False


def test_only_item_id(orders_file):
    assert order_tools.only_item_id("ORD2", "CUST02") == "ITEM2"
    assert order_tools.only_item_id("ORD8", "CUST02") is None   # two items
    assert order_tools.only_item_id("ORD2", "CUST01") is None   # not theirs
    assert order_tools.only_item_id("NOPE", "CUST02") is None
