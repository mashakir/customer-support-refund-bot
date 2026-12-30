"""Rules that sit around the supervisor LLM.

Small local models are unreliable at two things: copying IDs into the right
field, and recognising a direct refund request. Plain code handles both, and
the LLM's answer is only used where the rules have nothing to say.
"""

import re
from typing import Optional

ORDER_ID_PATTERN = re.compile(r"\bORD\d+\b", re.IGNORECASE)
ITEM_ID_PATTERN = re.compile(r"\bITEM\d+\b", re.IGNORECASE)

REFUND_WORD = re.compile(
    r"\b(refund\w*|reimburs\w*|money back)\b", re.IGNORECASE
)

# Messages that ask *about* refunds rather than asking for one.
QUESTION_START = re.compile(
    r"^\W*(can|could|is|are|does|do|am|will|would|what|how|why|when|which|who)\b",
    re.IGNORECASE,
)
ELIGIBILITY_WORDS = re.compile(
    r"\b(eligible|eligibility|qualif\w+|entitled)\b", re.IGNORECASE
)
POLICY_WORDS = re.compile(
    r"\b(policy|policies|rules?|window|how long|days)\b", re.IGNORECASE
)


def extract_id(pattern, message: str, llm_value: Optional[str]):
    """Prefer an ID found in the message by pattern; the LLM's value is only
    a fallback."""
    match = pattern.search(message)

    if match:
        return match.group(0).upper()

    if llm_value and pattern.fullmatch(llm_value.strip()):
        return llm_value.strip().upper()

    return None


def resolve_ids(
    message: str,
    llm_order: Optional[str],
    llm_item: Optional[str],
    previous_order: Optional[str] = None,
    previous_item: Optional[str] = None,
):
    """Work out which order and item the customer means.

    IDs in the message win. Missing ones come from the previous message, so
    "refund it" works after "where is ORD1002?". If the customer switches to a
    different order without naming an item, the old item is dropped because it
    belongs to the previous order.
    """
    order = extract_id(ORDER_ID_PATTERN, message, llm_order)
    item = extract_id(ITEM_ID_PATTERN, message, llm_item)

    if order is None:
        order = previous_order

    elif order != previous_order and item is None:
        return order, None

    if item is None:
        item = previous_item

    return order, item


def apply_routing_rules(
    message: str,
    agent: Optional[str],
    order_id: Optional[str],
    item_id: Optional[str],
):
    """Return the agent to use, correcting the LLM when the message is
    clearly a request to issue a refund."""
    if agent == "refund_agent" or not REFUND_WORD.search(message):
        return agent

    if not (order_id or item_id):
        return agent

    asks_a_question = (
        QUESTION_START.search(message)
        or ELIGIBILITY_WORDS.search(message)
        or POLICY_WORDS.search(message)
    )

    if asks_a_question:
        return agent

    return "refund_agent"


def should_remember_ids(result: Optional[dict]) -> bool:
    """Only remember IDs that matched something real.

    Otherwise a typo such as ITEM77 would stick, and "can it be refunded?"
    would keep failing on the next message.
    """
    if not result or "error" in result:
        return False

    text = str(result.get("message") or result.get("reason") or "").lower()

    unusable = ("not found", "please provide", "are required", "is required")

    return not any(phrase in text for phrase in unusable)
