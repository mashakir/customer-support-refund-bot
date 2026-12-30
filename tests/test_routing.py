import pytest

from graph.routing import (apply_routing_rules, extract_id, resolve_ids,
                           should_remember_ids)
from graph.routing import ITEM_ID_PATTERN, ORDER_ID_PATTERN


def test_ids_come_from_the_message_not_the_llm():
    # The small model put the order number in the item field.
    order, item = resolve_ids("Where is my order ORD1001?", None, "ORD1001")

    assert order == "ORD1001"
    assert item is None


def test_ids_are_case_insensitive():
    assert resolve_ids("where is ord1002", None, None) == ("ORD1002", None)


def test_the_word_order_is_not_an_id():
    assert extract_id(ORDER_ID_PATTERN, "where is my order", None) is None
    assert extract_id(ITEM_ID_PATTERN, "which item is it", None) is None


def test_llm_value_is_only_a_fallback():
    assert extract_id(ORDER_ID_PATTERN, "no id here", "ORD7") == "ORD7"
    assert extract_id(ORDER_ID_PATTERN, "no id here", "garbage") is None


def test_ids_are_remembered_from_the_previous_message():
    order, item = resolve_ids("refund it", None, None, "ORD2", "ITEM2")

    assert (order, item) == ("ORD2", "ITEM2")


def test_new_order_drops_the_old_item():
    order, item = resolve_ids(
        "where is ORD9?", None, None, "ORD2", "ITEM2"
    )

    assert (order, item) == ("ORD9", None)


def test_new_item_keeps_the_remembered_order():
    order, item = resolve_ids("what about ITEM5", None, None, "ORD2", "ITEM2")

    assert (order, item) == ("ORD2", "ITEM5")


@pytest.mark.parametrize("message", [
    "Refund ITEM01 from order ORD1001",
    "Please refund ITEM02 from order ORD1002",
    "I want a refund for ITEM02",
    "refund it",
])
def test_direct_refund_requests_go_to_the_refund_agent(message):
    assert apply_routing_rules(
        message, "policy_agent", "ORD1", "ITEM1"
    ) == "refund_agent"


@pytest.mark.parametrize("message, agent", [
    ("Can ITEM02 in order ORD1002 be refunded?", "eligibility_agent"),
    ("Is ITEM02 eligible for a refund?", "eligibility_agent"),
    ("What is your refund policy?", "policy_agent"),
    ("How many days do I have to ask for a refund?", "policy_agent"),
    ("Where is my order ORD1002?", "order_agent"),
])
def test_questions_are_not_turned_into_refunds(message, agent):
    assert apply_routing_rules(message, agent, "ORD1", "ITEM1") == agent


def test_no_ids_means_no_override():
    assert apply_routing_rules(
        "I want a refund", "policy_agent", None, None
    ) == "policy_agent"


def test_refund_agent_choice_is_kept():
    assert apply_routing_rules(
        "anything", "refund_agent", None, None
    ) == "refund_agent"


@pytest.mark.parametrize("result, remember", [
    ({"agent": "order_agent", "status": "delivered", "order_id": "ORD2"}, True),
    ({"eligible": True, "amount": 100}, True),
    ({"eligible": False, "reason": "Item has not been delivered"}, True),
    ({"success": True, "refund_id": "x", "amount": 1}, True),
    ({"policy": {}}, True),
    ({"eligible": False, "reason": "Order or item not found"}, False),
    ({"success": False, "message": "Order ORD9 not found"}, False),
    ({"eligible": False, "reason": "Please provide both order ID and item ID."}, False),
    ({"success": False, "message": "Order ID and item ID are required."}, False),
    ({"error": "Please provide an order ID."}, False),
    (None, False),
])
def test_only_valid_ids_are_remembered(result, remember):
    assert should_remember_ids(result) is remember
