from dotenv import load_dotenv

# Must run before importing modules that create OpenAI clients at import time.
load_dotenv()

from langgraph.types import Command  # noqa: E402

from graph.formatting import format_approval_request, format_result  # noqa: E402
from graph.workflow import app  # noqa: E402


def run_customer_support():

    print("\n===================================")
    print(" CUSTOMER SUPPORT MULTI-AGENT BOT")
    print("===================================")

    while True:

        user_message = input("\nCustomer: ").strip()

        if user_message.lower() == "exit":
            print("Goodbye!")
            break

        if not user_message:
            continue

        # Unique workflow ID for this request

        config = {
            "configurable": {
                "thread_id": "customer-session-001"
            }
        }

        initial_state = {
            "user_message": user_message,
            "order_id": None,
            "item_id": None,
            "selected_agent": None,
            "result": None
        }

        # Start LangGraph workflow

        result = app.invoke(
            initial_state,
            config=config
        )

        # Check whether graph is waiting for approval

        if result.get("__interrupt__"):

            approval_details = result["__interrupt__"][0].value

            print(f"\nBot: {format_approval_request(approval_details)}")

            confirmation = input(
                "\nApprove this refund? (yes/no): "
            ).strip().lower()

            approved = confirmation == "yes"

            # Resume the SAME workflow

            result = app.invoke(
                Command(resume=approved),
                config=config
            )

        print(f"\nBot: {format_result(result.get('result'))}")

        print("\n-----------------------------------")


if __name__ == "__main__":

    run_customer_support()