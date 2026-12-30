from tools.policy_tools import get_refund_policy
from tools.refund_tools import check_refund_eligibility


def eligibility_agent(order_id: str, item_id: str):

    policy = get_refund_policy()

    result = check_refund_eligibility(
        order_id,
        item_id,
        policy
    )

    return {
        "agent": "eligibility_agent",
        **result
    }