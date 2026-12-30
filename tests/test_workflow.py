"""End-to-end graph tests with a fake supervisor, so no LLM is needed."""

import json
import uuid
from types import SimpleNamespace

import pytest
from langgraph.types import Command

from graph import workflow
from graph.formatting import format_result


def fake_supervisor(agent, order_id=None, item_id=None):
    def decide(message):
        return SimpleNamespace(
            agent=agent, order_id=order_id, item_id=item_id, reason="test"
        )
    return decide


def ask(message, customer="CUST02", previous=None, config=None):
    config = config or {"configurable": {"thread_id": str(uuid.uuid4())}}
    previous = previous or {}

    state = {
        "user_message": message,
        "customer_id": customer,
        "order_id": previous.get("order_id"),
        "item_id": previous.get("item_id"),
        "selected_agent": None,
        "result": None,
    }
    return workflow.app.invoke(state, config=config), config


def test_order_status_flow(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("order_agent", item_id="ORD2"))

    result, _ = ask("Where is my order ORD2?")

    assert result["order_id"] == "ORD2"
    assert "Order ORD2 is delivered." in format_result(result["result"])


def test_signing_in_is_required(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("order_agent"))

    result, _ = ask("Where is ORD2?", customer=None)

    assert "sign in" in format_result(result["result"]).lower()


def test_other_customers_cannot_see_an_order(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("order_agent"))

    result, _ = ask("Where is ORD2?", customer="CUST01")

    assert format_result(result["result"]) == "Sorry, order ORD2 not found."


def test_missing_supervisor_answer_is_handled(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent", lambda message: None)

    result, _ = ask("???")

    assert "rephrase" in format_result(result["result"])


def test_wrong_llm_choice_is_corrected_for_refund_requests(
        orders_file, monkeypatch):
    # The small model picks the policy agent for a direct refund request.
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("policy_agent"))

    result, _ = ask("Please refund ITEM2 from order ORD2")

    assert result["selected_agent"] == "refund_agent"
    assert "__interrupt__" in result


def test_refund_is_paused_until_the_customer_approves(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("refund_agent"))

    result, config = ask("Refund ITEM2 from ORD2")

    details = result["__interrupt__"][0].value
    assert details["amount"] == 100
    assert details["requires_approval"] is False

    # Nothing is written while waiting.
    saved = json.loads(orders_file.read_text(encoding="utf-8"))
    assert saved["orders"][0]["items"][0]["refund_status"] == "not_refunded"

    done = workflow.app.invoke(Command(resume=True), config=config)

    assert "has been issued" in format_result(done["result"])
    saved = json.loads(orders_file.read_text(encoding="utf-8"))
    assert saved["orders"][0]["items"][0]["refund_status"] == "refunded"


def test_declined_refund_changes_nothing(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("refund_agent"))
    before = orders_file.read_text(encoding="utf-8")

    _, config = ask("Refund ITEM2 from ORD2")
    done = workflow.app.invoke(Command(resume=False), config=config)

    assert format_result(done["result"]) == "Sorry, refund cancelled by customer."
    assert orders_file.read_text(encoding="utf-8") == before


def test_high_value_refund_is_flagged_for_extra_confirmation(
        orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("refund_agent"))

    result, _ = ask("Refund ITEM7 from ORD7")

    details = result["__interrupt__"][0].value
    assert details["requires_approval"] is True
    assert details["approval_limit"] == 500


def test_ineligible_refund_never_asks_for_approval(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("refund_agent"))

    result, _ = ask("Refund ITEM3 from ORD3")

    assert "__interrupt__" not in result
    assert "Refund window has expired" in format_result(result["result"])


def test_follow_up_message_uses_the_remembered_ids(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("order_agent"))
    first, _ = ask("Where is ORD2?")

    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("policy_agent"))
    second, _ = ask("refund it", previous={
        "order_id": first["order_id"], "item_id": "ITEM2"})

    assert second["selected_agent"] == "refund_agent"
    assert second["order_id"] == "ORD2"
    assert second["item_id"] == "ITEM2"


def test_the_only_item_in_an_order_is_assumed(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("eligibility_agent"))

    result, _ = ask("Can it be refunded? Order ORD2")

    assert result["item_id"] == "ITEM2"
    assert "eligible for a refund of $100.00" in format_result(result["result"])


def test_item_is_not_guessed_when_the_order_has_several(
        orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("eligibility_agent"))

    result, _ = ask("Can it be refunded? Order ORD8")

    assert result["item_id"] is None
    assert "both order ID and item ID" in format_result(result["result"])


def test_item_is_not_guessed_in_someone_elses_order(orders_file, monkeypatch):
    monkeypatch.setattr(workflow, "supervisor_agent",
                        fake_supervisor("eligibility_agent"))

    result, _ = ask("Can it be refunded? Order ORD2", customer="CUST01")

    assert result["item_id"] is None
