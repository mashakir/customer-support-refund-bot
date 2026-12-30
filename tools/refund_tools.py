import logging
import uuid
from datetime import date, datetime, timezone

from tools import order_tools
from tools.policy_tools import get_refund_policy

logger = logging.getLogger("refund_bot.refunds")


def _ineligibility_reason(order: dict, item: dict, policy: dict):
    """Return the first reason the item cannot be refunded, or None if it can."""
    if not item["delivered"]:
        return "Item has not been delivered"

    if not item["return_requested"]:
        return "Return request is required"

    if item["condition"] not in policy["eligible_conditions"]:
        return "Item condition is not eligible"

    if item["refund_status"] == "refunded":
        return "Item has already been refunded"

    delivered_date = date.fromisoformat(order["delivered_at"])
    days_since_delivery = (date.today() - delivered_date).days

    if days_since_delivery > policy["refund_window_days"]:
        return "Refund window has expired"

    return None


def check_refund_eligibility(
    order_id: str, item_id: str, policy: dict, customer_id: str
):

    data = order_tools.load_orders()

    order, item = order_tools.find_order_item(
        data, order_id, item_id, customer_id
    )

    if item is None:
        return {
            "eligible": False,
            "reason": "Order or item not found"
        }

    reason = _ineligibility_reason(order, item, policy)

    if reason:
        return {
            "eligible": False,
            "reason": reason
        }

    amount = item["price"] * item["quantity"]

    return {
        "eligible": True,
        "order_id": order_id,
        "item_id": item_id,
        "item_name": item["name"],
        "amount": amount,
        "requires_approval": (
            amount > policy["requires_approval_above"]
        ),
        "reason": "Item meets mock refund conditions"
    }


def issue_refund(order_id: str, item_id: str, customer_id: str):

    # One lock around read -> change -> write, so two refunds in this process
    # cannot overwrite each other's changes.
    with order_tools.ORDERS_LOCK:

        data = order_tools.load_orders()

        order, item = order_tools.find_order_item(
            data, order_id, item_id, customer_id
        )

        if item is None:
            return {
                "success": False,
                "message": "Order or item not found"
            }

        if item["refund_status"] == "refunded":
            return {
                "success": False,
                "message": "Already refunded"
            }

        if not item["return_requested"]:
            return {
                "success": False,
                "message": "No return request exists"
            }

        # Defense in depth: never rely only on an earlier eligibility check.
        reason = _ineligibility_reason(order, item, get_refund_policy())

        if reason:
            return {
                "success": False,
                "message": reason
            }

        amount = item["price"] * item["quantity"]

        item["refund_status"] = "refunded"
        item["refund_amount"] = amount
        item["refund_id"] = str(uuid.uuid4())

        item["refund_date"] = datetime.now(
            timezone.utc
        ).isoformat()

        order_tools.save_orders(data)

    logger.info(
        "refund issued customer=%s order=%s item=%s amount=%s refund_id=%s",
        customer_id, order_id, item_id, amount, item["refund_id"]
    )

    return {
        "success": True,
        "message": "Mock refund successfully issued",
        "refund_id": item["refund_id"],
        "amount": amount
    }
