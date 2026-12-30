"""Turn agent result dictionaries into plain-English replies."""


def _money(amount) -> str:
    return f"${amount:,.2f}" if isinstance(amount, (int, float)) else str(amount)


def _join(values) -> str:
    values = [str(v).replace("_", " ") for v in (values or [])]
    if not values:
        return "none"
    if len(values) == 1:
        return values[0]
    return ", ".join(values[:-1]) + " and " + values[-1]


def _describe_item(item: dict) -> str:
    text = (
        f"{item['name']} ({item['item_id']}), "
        f"{item['quantity']} x {_money(item['price'])}"
    )
    if item.get("refund_status") == "refunded":
        text += f" - refunded {_money(item.get('refund_amount'))}"
    elif not item.get("delivered"):
        text += " - not delivered yet"
    elif item.get("return_requested"):
        text += " - return requested"
    return text


def _format_order(result: dict) -> str:
    lines = [f"Order {result['order_id']} is {result['status']}."]
    if result.get("tracking_number"):
        lines.append(f"Tracking number: {result['tracking_number']}.")
    items = result.get("items") or []
    if items:
        lines.append("Items:")
        lines.extend(f"  - {_describe_item(item)}" for item in items)
    return "\n".join(lines)


def _format_policy(policy: dict) -> str:
    return "\n".join([
        "Here is our refund policy:",
        f"  - Refunds must be requested within {policy['refund_window_days']} "
        "days of delivery.",
        f"  - Eligible item conditions: {_join(policy['eligible_conditions'])}.",
        f"  - Not eligible: {_join(policy['non_eligible_conditions'])}.",
        f"  - Refunds above {_money(policy['approval_limit'])} "
        "need extra approval.",
        f"  - Refund methods: {_join(policy['refund_methods'])}.",
    ])


def _format_eligibility(result: dict) -> str:
    if not result.get("eligible"):
        reason = str(result["reason"]).rstrip(".")
        return f"This item is not eligible for a refund: {reason}."

    text = (
        f"Good news! {result['item_name']} ({result['item_id']}) in order "
        f"{result['order_id']} is eligible for a refund of "
        f"{_money(result['amount'])}."
    )
    if result.get("requires_approval"):
        text += " Because of the amount, this refund needs additional approval."
    return text


def _format_refund(result: dict) -> str:
    return (
        f"Your refund of {_money(result['amount'])} has been issued. "
        f"Your refund reference is {result['refund_id']}."
    )


def format_result(result) -> str:
    """Return a plain-English message for any agent result."""
    if not result:
        return "Sorry, I could not find an answer for that."

    if "error" in result:
        return str(result["error"])

    if "policy" in result:
        return _format_policy(result["policy"])

    if "status" in result and "order_id" in result:
        return _format_order(result)

    if "eligible" in result:
        return _format_eligibility(result)

    if result.get("success") and "refund_id" in result:
        return _format_refund(result)

    if "message" in result:
        message = result["message"].rstrip(".")
        return f"Sorry, {message[0].lower()}{message[1:]}."

    return "Sorry, I could not understand that request."


def format_approval_request(details: dict) -> str:
    """Describe a pending refund so the customer can confirm it."""
    text = (
        f"I can refund {_money(details['amount'])} for item "
        f"{details['item_id']} in order {details['order_id']}."
    )

    if details.get("requires_approval"):
        text += (
            f" This is above the {_money(details['approval_limit'])} "
            "approval limit, so it needs extra confirmation."
        )

    return text
