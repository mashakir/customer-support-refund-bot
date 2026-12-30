import json
from pathlib import Path

POLICY_FILE = (Path(__file__).resolve().parents[1] / "data" / "refund_policy.json")

def get_refund_policy():

    with open(POLICY_FILE, "r", encoding="utf-8") as file:
        return json.load(file)

def check_refund_policy():

    policy = get_refund_policy()

    return {
        "refund_window_days": policy["refund_window_days"],
        "eligible_conditions": policy["eligible_conditions"],
        "non_eligible_conditions": policy["non_eligible_conditions"],
        "approval_limit": policy["requires_approval_above"],
        "refund_methods": policy["refund_methods"]
    }