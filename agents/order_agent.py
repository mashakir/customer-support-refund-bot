from tools.order_tools import check_order_status


def order_agent(order_id: str, customer_id: str):

    result = check_order_status(order_id, customer_id)

    if not result["success"]:
        return result

    order = result["order"]

    return {
        "agent": "order_agent",
        "order_id": order["order_id"],
        "status": order["status"],
        "tracking_number": order["tracking_number"],
        "items": order["items"]
    }
