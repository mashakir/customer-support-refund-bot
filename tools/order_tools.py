import json 
from pathlib import Path

ORDERS_FILE = Path(__file__).resolve().parents[1] / "data" / "orders.json"


def load_orders():
    with open(ORDERS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def check_order_status(order_id: str):
    data = load_orders()

    for order in data["orders"]:
        if order["order_id"] == order_id:
            return {
                "success": True,
                "order": order
            }

    return {
        "success": False,
        "message": f"Order {order_id} not found"
    }