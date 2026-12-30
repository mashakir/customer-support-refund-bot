import json
import os
import tempfile
import threading
from pathlib import Path

ORDERS_FILE = Path(__file__).resolve().parents[1] / "data" / "orders.json"

# Guards read-modify-write cycles inside this process. It does not protect
# against several separate processes writing the file at once.
ORDERS_LOCK = threading.RLock()


def load_orders():
    with open(ORDERS_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def save_orders(data):
    """Write the orders file atomically.

    The data goes to a temporary file in the same folder, which then replaces
    the real file in one step. A crash mid-write can never leave a half-written
    orders file behind.
    """
    directory = ORDERS_FILE.parent
    fd, temp_path = tempfile.mkstemp(
        dir=directory, prefix=".orders-", suffix=".tmp"
    )

    try:
        with os.fdopen(fd, "w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
            file.flush()
            os.fsync(file.fileno())

        os.replace(temp_path, ORDERS_FILE)

    except BaseException:
        if os.path.exists(temp_path):
            os.remove(temp_path)
        raise


def customer_exists(customer_id: str) -> bool:
    data = load_orders()
    return any(
        order["customer_id"] == customer_id for order in data["orders"]
    )


def find_order(data: dict, order_id: str, customer_id: str):
    """Return the order only if it belongs to this customer, else None.

    A missing order and someone else's order look identical on purpose, so a
    customer cannot discover which order IDs exist.
    """
    for order in data["orders"]:
        if (
            order["order_id"] == order_id
            and order["customer_id"] == customer_id
        ):
            return order
    return None


def find_order_item(
    data: dict, order_id: str, item_id: str, customer_id: str
):
    """Return (order, item) for this customer, or (None, None)."""
    order = find_order(data, order_id, customer_id)

    if order is None:
        return None, None

    for item in order["items"]:
        if item["item_id"] == item_id:
            return order, item

    return None, None


def only_item_id(order_id: str, customer_id: str):
    """If the customer's order has exactly one item, return its ID."""
    order = find_order(load_orders(), order_id, customer_id)

    if order is not None and len(order["items"]) == 1:
        return order["items"][0]["item_id"]

    return None


def check_order_status(order_id: str, customer_id: str):
    data = load_orders()

    order = find_order(data, order_id, customer_id)

    if order is not None:
        return {
            "success": True,
            "order": order
        }

    return {
        "success": False,
        "message": f"Order {order_id} not found"
    }
