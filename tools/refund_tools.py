import json
import uuid
from datetime import date, datetime, timezone
from pathlib import Path

ORDERS_FILE = (Path(__file__).resolve().parents[1]/"data"/ "orders.json")

def load_orders():

    with open(ORDERS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

def save_orders(data):

    with open(ORDERS_FILE, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)

def _find_order_item(data: dict, order_id: str, item_id: str):
    """Return (order, item) for the given ids, or (None, None) if not found."""
    for order in data["orders"]:
        if order["order_id"] != order_id:
            continue
        for item in order["items"]:
            if item["item_id"] == item_id:
                return order, item
    return None, None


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


def check_refund_eligibility(order_id: str, item_id: str, policy: dict):

    data = load_orders()

    order, item = _find_order_item(data, order_id, item_id)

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


def issue_refund(order_id: str, item_id: str):

    data = load_orders()

    for order in data["orders"]:

        if order["order_id"] != order_id:
            continue

        for item in order["items"]:

            if item["item_id"] != item_id:
                continue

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

            amount = item["price"] * item["quantity"]

            item["refund_status"] = "refunded"
            item["refund_amount"] = amount
            item["refund_id"] = str(uuid.uuid4())

            item["refund_date"] = datetime.now(
                timezone.utc
            ).isoformat()

            save_orders(data)

            return {
                "success": True,
                "message": "Mock refund successfully issued",
                "refund_id": item["refund_id"],
                "amount": amount
            }

    return {
        "success": False,
        "message": "Order or item not found"
    }