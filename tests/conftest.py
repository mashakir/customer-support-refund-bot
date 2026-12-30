import json
import os
import sys
from datetime import date, timedelta
from pathlib import Path

import pytest

# Never send test runs to LangSmith.
os.environ["LANGSMITH_TRACING"] = "false"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tools import order_tools  # noqa: E402


def _item(item_id, name="Headphones", price=100, **overrides):
    item = {
        "item_id": item_id,
        "name": name,
        "price": price,
        "quantity": 1,
        "delivered": True,
        "return_requested": True,
        "condition": "damaged",
        "refund_status": "not_refunded",
    }
    item.update(overrides)
    return item


def _order(order_id, customer_id, items, days_ago=5, status="delivered"):
    delivered = status == "delivered"
    return {
        "order_id": order_id,
        "customer_id": customer_id,
        "status": status,
        "tracking_number": "TRK" + order_id[-3:],
        "delivered_at": (
            (date.today() - timedelta(days=days_ago)).isoformat()
            if delivered else None
        ),
        "items": items,
    }


@pytest.fixture
def orders_file(tmp_path, monkeypatch):
    """A throwaway orders file. Dates are relative to today, so tests do not
    expire. Real data in data/orders.json is never touched."""
    data = {"orders": [
        # Normal, refundable order owned by CUST02
        _order("ORD2", "CUST02", [_item("ITEM2")]),
        # Shipped, not delivered, owned by CUST01
        _order("ORD1", "CUST01", [
            _item("ITEM1", "Laptop", 800, delivered=False,
                  return_requested=False, condition="good")
        ], status="shipped"),
        # Outside the 30-day window
        _order("ORD3", "CUST02", [_item("ITEM3")], days_ago=45),
        # Already refunded
        _order("ORD4", "CUST02", [
            _item("ITEM4", refund_status="refunded", refund_amount=100)
        ]),
        # No return request
        _order("ORD5", "CUST02", [_item("ITEM5", return_requested=False)]),
        # Condition the policy rejects
        _order("ORD6", "CUST02", [_item("ITEM6", condition="misuse")]),
        # Two items, so the item cannot be guessed
        _order("ORD8", "CUST02", [_item("ITEM8A"), _item("ITEM8B")]),
        # High value (above the approval limit)
        _order("ORD7", "CUST02", [_item("ITEM7", "TV", 900)]),
    ]}

    path = tmp_path / "orders.json"
    path.write_text(json.dumps(data, indent=4), encoding="utf-8")

    monkeypatch.setattr(order_tools, "ORDERS_FILE", path)
    return path
