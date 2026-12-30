# How the bot works

The flow, the rules and the code layout. Back to the [README](../README.md).

## The flow

```
Sign in with a customer ID
      |
Customer message
      |
  [supervisor]  an LLM picks ONE specialist; plain code extracts the IDs
      |         and corrects the choice for clear refund requests
      |
      +--> [order]        order status, tracking number, items
      +--> [policy]       refund window, eligible conditions, methods
      +--> [eligibility]  can this item be refunded, and for how much?
      +--> [refund]       re-checks eligibility, asks for confirmation, then refunds
                |
          plain-English reply (graph/formatting.py)
```

Each message goes through the graph once:

1. **Sign-in.** At startup you enter a customer ID (for example `CUST02`). Orders are
   only visible to the customer who owns them. Someone else's order looks exactly
   like a missing one ("order not found"). This is a demo sign-in with no password.
2. **Supervisor.** The LLM reads the message and chooses one agent: `order_agent`,
   `policy_agent`, `eligibility_agent` or `refund_agent`. This is the only place an
   LLM is used, and it only makes that choice.
3. **ID extraction.** Order IDs (`ORD1002`) and item IDs (`ITEM02`) are found in the
   message with a regex, not by the LLM, because small local models often mix them up.
   The code is in `graph/routing.py`.
4. **Routing rules.** If the message is clearly a request to issue a refund
   ("Refund ITEM01 from order ORD1001", "I want a refund for ITEM02"), the bot goes to
   the refund agent even if the model chose something else. Questions such as
   "Can ITEM02 be refunded?" or "What is your refund policy?" are left alone.
5. **Specialist.** The chosen agent calls plain Python in `tools/`, which reads
   `data/orders.json` and `data/refund_policy.json`. If an ID the action needs is
   missing, the bot asks for it instead of guessing. If the order has only one item,
   the item is assumed ("Can it be refunded?").
6. **Reply.** The result is turned into a sentence by `graph/formatting.py`. This is
   deterministic code, so the wording never depends on the model.

## The refund rules

An item is refundable only if all of these are true, checked in this order:

1. It has been delivered.
2. A return was requested.
3. Its condition is one the policy accepts (`damaged`, `defective`, `wrong_item`).
4. It has not already been refunded.
5. It is still inside the refund window (30 days after delivery).

The first failing rule becomes the reason the bot gives. The refund amount is
`price x quantity`.

## Refund approval

When the customer asks for a refund, the `refund` node checks eligibility again and
then **pauses the graph** with LangGraph's `interrupt`. `main.py` shows the amount and
asks for confirmation:

- **Normal refunds:** type `yes` (or `y`) to approve. Anything else cancels.
- **Refunds above the policy limit ($500):** you must type the order ID to approve,
  for example `ORD1002`. Anything else cancels.

Only an approval resumes the same run and issues the refund. The refund is checked
against the policy once more inside `issue_refund`, then the status, amount, an ID
and a timestamp are written to `data/orders.json`. The file is written atomically
(a temporary file replaces the real one), so a crash cannot leave a half-written file.

## State and memory

The bot remembers the last order and item you mentioned for the length of one
sign-in, so you can say:

```
Customer: Where is my order ORD1002?
Customer: Can it be refunded?
Customer: Refund it
```

IDs are remembered only if they matched a real order or item, so a typo does not stick.
If you switch to a different order, the old item is forgotten. Memory is lost when
you exit. A paused refund is held in memory by LangGraph's `MemorySaver`.

## Errors and logs

- If Ollama is not running or the model is missing, the bot prints a clear message
  (for example "The assistant is offline. Start Ollama...") instead of a traceback.
- Routing decisions, refunds and errors are written to `logs/bot.log` (git-ignored,
  rotated at 1 MB). Message text is not logged, only IDs and decisions.

## LangGraph vs LangSmith

- **LangGraph** is the library that builds and runs the workflow above. The bot
  cannot work without it.
- **LangSmith** is an optional web service that records runs so you can inspect
  them. The bot works the same without it.

## Project layout

```
main.py              command-line chat loop (sign-in, memory, confirmation)
logging_setup.py     writes logs/bot.log
graph/workflow.py    LangGraph workflow (app for the CLI, studio_app for Studio)
graph/routing.py     ID extraction, ID memory, refund-request routing rules
graph/approval.py    how a refund is confirmed (normal vs high value)
graph/formatting.py  turns results into plain-English replies
graph/errors.py      friendly messages for technical errors
agents/              supervisor (LLM) and specialist agents
tools/               order, policy and refund logic (reads/writes data/)
data/                orders.json, refund_policy.json (mock data)
tests/               pytest suite (no LLM needed)
docs/scenarios.md    scenarios to try and the replies to expect
langgraph.json       config for LangGraph Studio
requirements.txt     Python packages
requirements-dev.txt test packages
.env.example         template for your .env
.github/workflows/   CI that runs the tests
```

## Example conversation

```
Enter your customer ID (for example CUST01): CUST02

Signed in as CUST02. Type 'exit' to quit.

Customer: Where is my order ORD1002?

Bot: Order ORD1002 is delivered.
Tracking number: TRK456.
Items:
  - Headphones (ITEM02), 1 x $100.00 - return requested

Customer: Can it be refunded?

Bot: Good news! Headphones (ITEM02) in order ORD1002 is eligible for a refund of $100.00.

Customer: Refund it

Bot: I can refund $100.00 for item ITEM02 in order ORD1002.

Approve this refund? (yes/no): yes

Bot: Your refund of $100.00 has been issued. Your refund reference is 3f2a...
```

The last step is shown for illustration; it changes `data/orders.json`. To run the
refund demo again, restore the data with `git checkout data/orders.json`.
