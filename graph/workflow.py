import logging
from typing import TypedDict, Optional

from langgraph.graph import StateGraph, START, END

from langgraph.checkpoint.memory import MemorySaver

from langgraph.types import interrupt

from agents.supervisor import supervisor_agent

from agents.order_agent import order_agent
from agents.policy_agent import policy_agent
from agents.eligibility_agent import eligibility_agent
from agents.refund_agent import refund_agent

from graph.routing import apply_routing_rules, resolve_ids
from tools.order_tools import only_item_id
from tools.policy_tools import get_refund_policy

logger = logging.getLogger("refund_bot.workflow")


# ---------------------------------
# 1. Define shared graph state
# ---------------------------------

class AgentState(TypedDict, total=False):

    user_message: str

    customer_id: Optional[str]

    order_id: Optional[str]

    item_id: Optional[str]

    selected_agent: Optional[str]

    result: Optional[dict]


LOGIN_REQUIRED = {
    "error": "Please sign in with your customer ID first."
}


# ---------------------------------
# 2. Supervisor node
# ---------------------------------

def supervisor_node(state: AgentState):

    message = state["user_message"]

    decision = supervisor_agent(message)

    if decision is None:
        # The model returned nothing usable.
        logger.warning("supervisor returned no decision")

        return {
            "selected_agent": None,
            "result": {
                "error": "Sorry, I didn't understand that. "
                         "Could you rephrase?"
            }
        }

    # IDs come from the message (or the previous message), not from the LLM.
    order_id, item_id = resolve_ids(
        message,
        decision.order_id,
        decision.item_id,
        state.get("order_id"),
        state.get("item_id")
    )

    agent = apply_routing_rules(
        message, decision.agent, order_id, item_id
    )

    # "Can it be refunded?" about a one-item order: the item is obvious.
    customer_id = state.get("customer_id")

    if (
        order_id
        and not item_id
        and customer_id
        and agent in ("eligibility_agent", "refund_agent")
    ):
        item_id = only_item_id(order_id, customer_id)

    logger.info(
        "routed customer=%s agent=%s llm_agent=%s order=%s item=%s",
        state.get("customer_id"), agent, decision.agent, order_id, item_id
    )

    return {
        "selected_agent": agent,
        "order_id": order_id,
        "item_id": item_id,
        "result": {
            "reason": decision.reason
        }
    }


# ---------------------------------
# 3. Order node
# ---------------------------------

def order_node(state: AgentState):

    customer_id = state.get("customer_id")

    if not customer_id:
        return {"result": LOGIN_REQUIRED}

    order_id = state.get("order_id")

    if not order_id:
        return {
            "result": {
                "error": "Please provide an order ID."
            }
        }

    result = order_agent(order_id, customer_id)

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

    customer_id = state.get("customer_id")

    if not customer_id:
        return {"result": LOGIN_REQUIRED}

    order_id = state.get("order_id")
    item_id = state.get("item_id")

    if not order_id or not item_id:
        return {
            "result": {
                "eligible": False,
                "reason": "Please provide both order ID and item ID."
            }
        }

    result = eligibility_agent(
        order_id,
        item_id,
        customer_id
    )

    return {"result": result}


# ---------------------------------
# 6. Refund node
# ---------------------------------

def refund_node(state: AgentState):

    customer_id = state.get("customer_id")

    if not customer_id:
        return {"result": LOGIN_REQUIRED}

    order_id = state.get("order_id")
    item_id = state.get("item_id")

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
        item_id,
        customer_id
    )

    if not eligibility["eligible"]:
        return {
            "result": eligibility
        }

    # Ask customer for confirmation.
    # LangGraph pauses here and waits for resume.
    # Refunds above the policy limit need a stronger confirmation
    # (see graph/approval.py).

    approval = interrupt({
        "type": "refund_confirmation",
        "message": "Do you approve this refund?",
        "order_id": order_id,
        "item_id": item_id,
        "amount": eligibility["amount"],
        "requires_approval": eligibility["requires_approval"],
        "approval_limit": get_refund_policy()["requires_approval_above"]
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
        item_id,
        customer_id
    )

    return {"result": result}


# ---------------------------------
# 7. Supervisor routing
# ---------------------------------

def route_agent(state: AgentState):

    agent = state.get("selected_agent")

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
