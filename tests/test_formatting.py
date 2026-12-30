from graph.approval import approval_prompt, is_approved, is_high_value
from graph.errors import friendly_error
from graph.formatting import format_approval_request, format_result

import httpx
import openai


def test_order_reply():
    text = format_result({
        "agent": "order_agent", "order_id": "ORD1", "status": "shipped",
        "tracking_number": "TRK1",
        "items": [{"item_id": "ITEM1", "name": "Laptop", "price": 800,
                   "quantity": 1, "delivered": False,
                   "refund_status": "not_refunded"}],
    })

    assert "Order ORD1 is shipped." in text
    assert "Tracking number: TRK1." in text
    assert "Laptop (ITEM1), 1 x $800.00 - not delivered yet" in text


def test_ineligible_reply():
    text = format_result({"eligible": False, "reason": "Item has not been delivered"})

    assert text == "This item is not eligible for a refund: Item has not been delivered."


def test_refund_reply():
    text = format_result({"success": True, "refund_id": "abc", "amount": 100})

    assert "Your refund of $100.00 has been issued." in text
    assert "abc" in text


def test_failure_and_error_replies():
    assert format_result({"success": False, "message": "Already refunded"}) \
        == "Sorry, already refunded."
    assert format_result({"error": "Please provide an order ID."}) \
        == "Please provide an order ID."
    assert format_result(None).startswith("Sorry")


def test_policy_reply():
    text = format_result({"policy": {
        "refund_window_days": 30,
        "eligible_conditions": ["damaged", "wrong_item"],
        "non_eligible_conditions": ["misuse"],
        "approval_limit": 500,
        "refund_methods": ["store_credit"],
    }})

    assert "within 30 days" in text
    assert "damaged and wrong item" in text
    assert "$500.00" in text


def test_standard_approval_needs_yes():
    details = {"order_id": "ORD2", "item_id": "ITEM2", "amount": 100,
               "requires_approval": False, "approval_limit": 500}

    assert is_high_value(details) is False
    assert is_approved(details, " YES ") is True
    assert is_approved(details, "y") is True
    assert is_approved(details, "no") is False
    assert is_approved(details, "yes please") is False
    assert is_approved(details, "ORD2") is False
    assert "yes/no" in approval_prompt(details)
    assert "approval limit" not in format_approval_request(details)


def test_high_value_approval_needs_the_order_id():
    details = {"order_id": "ORD7", "item_id": "ITEM7", "amount": 900,
               "requires_approval": True, "approval_limit": 500}

    assert is_high_value(details) is True
    assert is_approved(details, "ord7") is True
    assert is_approved(details, "yes") is False
    assert "ORD7" in approval_prompt(details)
    assert "$500.00 approval limit" in format_approval_request(details)


def test_friendly_errors():
    request = httpx.Request("POST", "http://localhost:11434/v1")
    response = httpx.Response(404, request=request)

    offline = openai.APIConnectionError(request=request)
    missing = openai.NotFoundError("nope", response=response, body=None)

    assert "offline" in friendly_error(offline)
    assert "ollama pull" in friendly_error(missing)
    assert friendly_error(ValueError("x")).startswith("Sorry")


def test_reason_with_a_full_stop_is_not_doubled():
    text = format_result({"eligible": False, "reason": "Please try again."})

    assert text.endswith("again.")
    assert not text.endswith("..")
