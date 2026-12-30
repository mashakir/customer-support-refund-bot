from tools.policy_tools import check_refund_policy


def policy_agent():

    policy = check_refund_policy()

    return {
        "agent": "policy_agent",
        "policy": policy
    }