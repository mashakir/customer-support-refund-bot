import os
from typing import Literal, Optional

from pydantic import BaseModel, Field

from langchain_openai import ChatOpenAI


class RouteDecision(BaseModel):

    agent: Literal[
        "order_agent",
        "policy_agent",
        "eligibility_agent",
        "refund_agent"
    ]

    order_id: Optional[str] = None

    item_id: Optional[str] = None

    reason: str = Field(
        description="Reason for selecting the agent"
    )


llm = ChatOpenAI(
    model=os.getenv("LOCAL_MODEL", "llama3.2:3b"),
    base_url=os.getenv("LOCAL_LLM_URL", "http://localhost:11434/v1"),
    api_key="ollama",  # Ollama ignores the key, but the client requires one
    temperature=0
)

router = llm.with_structured_output(
    RouteDecision,
    method="function_calling"
)


def supervisor_agent(user_message: str):

    prompt = f"""
    You are a customer support supervisor.

    Select one specialist agent.

    Available agents:

    1. order_agent:
       Check order status or tracking.

    2. policy_agent:
       Explain refund policies and rules.

    3. eligibility_agent:
       Check whether an item qualifies for a refund.

    4. refund_agent:
       Customer explicitly wants an actual refund issued.

    Rules:

    - Extract order_id and item_id if provided.
    - Never invent an order ID or item ID.
    - If the customer asks whether an item CAN be refunded,
      choose eligibility_agent.
    - If the customer explicitly asks to ISSUE or PROCESS
      a refund, choose refund_agent.
    - If an ID required for the requested action is missing,
      still identify the intended agent. The application
      will ask the customer for missing information.

    Customer message:
    {user_message}
    """

    return router.invoke(prompt)