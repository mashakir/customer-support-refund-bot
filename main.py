import uuid

from dotenv import load_dotenv

# Must run before importing modules that create OpenAI clients at import time.
load_dotenv()

from langgraph.types import Command  # noqa: E402

from graph.approval import approval_prompt, is_approved  # noqa: E402
from graph.errors import friendly_error  # noqa: E402
from graph.formatting import format_approval_request, format_result  # noqa: E402
from graph.routing import should_remember_ids  # noqa: E402
from graph.workflow import app  # noqa: E402
from logging_setup import setup_logging  # noqa: E402
from tools.order_tools import customer_exists  # noqa: E402

import logging  # noqa: E402

logger = logging.getLogger("refund_bot.main")


def sign_in(max_attempts: int = 3):
    """Ask for a customer ID. Demo sign-in only: there is no password."""

    for _ in range(max_attempts):

        customer_id = input(
            "\nEnter your customer ID (for example CUST01): "
        ).strip().upper()

        if customer_exists(customer_id):
            return customer_id

        print("Sorry, that customer ID was not found.")

    return None


def run_customer_support():

    setup_logging()

    print("\n===================================")
    print(" CUSTOMER SUPPORT MULTI-AGENT BOT")
    print("===================================")

    customer_id = sign_in()

    if not customer_id:
        print("Too many failed attempts. Goodbye!")
        return

    print(f"\nSigned in as {customer_id}. Type 'exit' to quit.")

    # One conversation per sign-in. The bot remembers the last order and
    # item you mentioned, so "refund it" works after asking about an order.

    config = {
        "configurable": {
            "thread_id": f"{customer_id}-{uuid.uuid4()}"
        }
    }

    remembered = {"order_id": None, "item_id": None}

    while True:

        user_message = input("\nCustomer: ").strip()

        if user_message.lower() == "exit":
            print("Goodbye!")
            break

        if not user_message:
            continue

        initial_state = {
            "user_message": user_message,
            "customer_id": customer_id,
            "order_id": remembered["order_id"],
            "item_id": remembered["item_id"],
            "selected_agent": None,
            "result": None
        }

        try:

            # Start LangGraph workflow

            result = app.invoke(
                initial_state,
                config=config
            )

            # Check whether graph is waiting for approval

            if result.get("__interrupt__"):

                details = result["__interrupt__"][0].value

                print(f"\nBot: {format_approval_request(details)}")

                answer = input(approval_prompt(details))

                # Resume the SAME workflow

                result = app.invoke(
                    Command(resume=is_approved(details, answer)),
                    config=config
                )

        except Exception as error:  # noqa: BLE001

            logger.exception("request failed customer=%s", customer_id)

            print(f"\nBot: {friendly_error(error)}")
            print("\n-----------------------------------")
            continue

        # Remember IDs for the next message, unless they were wrong.

        if should_remember_ids(result.get("result")):
            remembered["order_id"] = (
                result.get("order_id") or remembered["order_id"]
            )
            remembered["item_id"] = (
                result.get("item_id") or remembered["item_id"]
            )

        print(f"\nBot: {format_result(result.get('result'))}")

        print("\n-----------------------------------")


if __name__ == "__main__":

    run_customer_support()
