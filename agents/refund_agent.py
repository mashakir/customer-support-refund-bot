from tools.refund_tools import issue_refund


def refund_agent(order_id: str, item_id: str):

    result = issue_refund(order_id, item_id)

    return {
        "agent": "refund_agent",
        **result
    }