"""How a refund is confirmed by the customer."""


def is_high_value(details: dict) -> bool:
    """Refunds above the policy limit need a stronger confirmation."""
    return bool(details.get("requires_approval"))


def approval_prompt(details: dict) -> str:
    if is_high_value(details):
        return (
            "\nThis refund is above the approval limit. "
            f"Type the order ID ({details['order_id']}) to approve, "
            "or anything else to cancel: "
        )

    return "\nApprove this refund? (yes/no): "


def is_approved(details: dict, answer: str) -> bool:
    answer = answer.strip().lower()

    if is_high_value(details):
        return answer == str(details["order_id"]).lower()

    return answer in ("yes", "y")
