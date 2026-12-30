import re
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import MemorySaver

from langgraph.types import interrupt

from agents.supervisor import supervisor_agent

from agents.order_agent import order_agent
from agents.policy_agent import policy_agent
from agents.eligibility_agent import eligibility_agent
from agents.refund_agent import refund_agent


# ---------------------------------
# 1. Define shared graph state
# ---------------------------------

class AgentState(TypedDict):

    user_message: str

    order_id: Optional[str]

    item_id: Optional[str]

    selected_agent: Optional[str]

    result: Optional[dict]


# ---------------------------------
# 2. Supervisor node
# ---------------------------------

ORDER_ID_PATTERN = re.compile(r"\bORD\d+\b", re.IGNORECASE)
ITEM_ID_PATTERN = re.compile(r"\bITEM\d+\b", re.IGNORECASE)


def _extract_id(pattern, message: str, llm_value: Optional[str]):
    """Prefer an ID found in the message by pattern; small LLMs often mix
    up order and item IDs, so the LLM's value is only a fallback."""
    match = pattern.search(message)

    if match:
        return match.group(0).upper()

    if llm_value and pattern.fullmatch(llm_value.strip()):
        return llm_value.strip().upper()

    return None


def supervisor_node(state: AgentState):

    message = state["user_message"]

    decision = supervisor_agent(message)

    return {
        "selected_agent": decision.agent,
        "order_id": _extract_id(
            ORDER_ID_PATTERN, message, decision.order_id
        ),
        "item_id": _extract_id(
            ITEM_ID_PATTERN, message, decision.item_id
        ),
        "result": {
            "reason": decision.reason
        }
    }


# ---------------------------------
# 3. Order node
# ---------------------------------

def order_node(state: AgentState):

    order_id = state["order_id"]

    if not order_id:
        return {
            "result": {
                "error": "Please provide an order ID."
            }
        }

    result = order_agent(order_id)

    return {"result": result}


# ---------------------------------
# 4. Policy node
# ---------------------------------

def policy_node(state: AgentState):

    result = policy_agent()

    return {"result": result}


# ---------------------------------
# 5. Eligibility node
# ---------------------------------

def eligibility_node(state: AgentState):

    order_id = state["order_id"]
    item_id = state["item_id"]

    if not order_id or not item_id:
        return {
            "result": {
                "eligible": False,
                "reason": "Please provide both order ID and item ID."
            }
        }

    result = eligibility_agent(
        order_id,
        item_id
    )

    return {"result": result}


# ---------------------------------
# 6. Refund node
# ---------------------------------

def refund_node(state: AgentState):

    order_id = state["order_id"]
    item_id = state["item_id"]

    if not order_id or not item_id:
        return {
            "result": {
                "success": False,
                "message": "Order ID and item ID are required."
            }
        }

    # Check eligibility again before issuing refund

    eligibility = eligibility_agent(
        order_id,
        item_id
    )

    if not eligibility["eligible"]:
        return {
            "result": eligibility
        }

    # Ask customer for confirmation.
    # LangGraph pauses here and waits for resume.

    approval = interrupt({
        "type": "refund_confirmation",
        "message": "Do you approve this refund?",
        "order_id": order_id,
        "item_id": item_id,
        "amount": eligibility["amount"]
    })

    if approval is not True:
        return {
            "result": {
                "success": False,
                "message": "Refund cancelled by customer."
            }
        }

    # Issue refund only after approval

    result = refund_agent(
        order_id,
        item_id
    )

    return {"result": result}


# ---------------------------------
# 7. Supervisor routing
# ---------------------------------

def route_agent(state: AgentState):

    agent = state["selected_agent"]

    if agent == "order_agent":
        return "order"

    if agent == "policy_agent":
        return "policy"

    if agent == "eligibility_agent":
        return "eligibility"

    if agent == "refund_agent":
        return "refund"

    return END


# ---------------------------------
# 8. Eligibility routing
# ---------------------------------

def after_eligibility(state: AgentState):

    result = state["result"]

    if (
        state["selected_agent"] == "refund_agent"
        and result.get("eligible") is True
    ):
        return "refund"

    return END


# ---------------------------------
# 9. Build graph
# ---------------------------------

builder = StateGraph(AgentState)

builder.add_node("supervisor", supervisor_node)

builder.add_node("order", order_node)

builder.add_node("policy", policy_node)

builder.add_node("eligibility", eligibility_node)

builder.add_node("refund", refund_node)


# START -> Supervisor

builder.add_edge(START, "supervisor")


# Supervisor -> Specialist

builder.add_conditional_edges(
    "supervisor",
    route_agent,
    {
        "order": "order",
        "policy": "policy",
        "eligibility": "eligibility",
        "refund": "refund",
        END: END
    }
)


# Order and policy finish

builder.add_edge("order", END)

builder.add_edge("policy", END)


# Eligibility -> Refund or END

builder.add_conditional_edges(
    "eligibility",
    after_eligibility,
    {
        "refund": "refund",
        END: END
    }
)


# Refund -> END

builder.add_edge("refund", END)


# ---------------------------------
# 10. Add checkpointing
# ---------------------------------

memory = MemorySaver()


# ---------------------------------
# 11. Compile graph
# ---------------------------------

app = builder.compile(
    checkpointer=memory
)

# ---------------------------------
# 12. Graph for LangGraph Studio
# ---------------------------------
# Studio (`langgraph dev`) manages its own persistence, so it needs a graph
# compiled without a custom checkpointer. main.py keeps using `app` above.

studio_app = builder.compile()
