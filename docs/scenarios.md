# Running the bot: scenarios

Walk-through of what to type and what you should see. Output below was captured
from a real run with `llama3.2:3b` and the sample data in `data/`. Scenarios marked
**not run** are described from the code, because running them changes `orders.json`.

## Before you start

Run these from the project root. See the [README](../README.md) for full setup.

1. Check Ollama is running: `curl localhost:11434` prints `Ollama is running`.
   If not, run `brew services start ollama`.
2. Check the model exists: `ollama list` shows the model named in `LOCAL_MODEL`
   (for example `llama3.2:3b`).
3. Activate the environment: `source venv/bin/activate`.
4. Start the bot: `python main.py`. You should see the banner and a `Customer:` prompt.
5. Type `exit` to quit.

Sample data: `ORD1001` / `ITEM01` (Laptop, $800, shipped, not delivered) and
`ORD1002` / `ITEM02` (Headphones, $100, delivered 2026-12-20, damaged, return requested).
`ORD1002` stops being refundable after about 2027-01-19 (30-day window).

## Order status

| Say | Routed to | Reply |
|---|---|---|
| `Where is my order ORD1001?` | order_agent | `Order ORD1001 is shipped.` / `Tracking number: TRK123.` / `Items:` / `  - Laptop (ITEM01), 1 x $800.00 - not delivered yet` |
| `Where is my order ORD1002?` | order_agent | `Order ORD1002 is delivered.` / `Tracking number: TRK456.` / `Items:` / `  - Headphones (ITEM02), 1 x $100.00 - return requested` |
| `Where is my order ORD9999?` | order_agent | `Sorry, order ORD9999 not found.` |
| `Where is my order?` | order_agent | `Please provide an order ID.` |

## Refund policy

| Say | Routed to | Reply |
|---|---|---|
| `What is your refund policy?` | policy_agent | Lists the 30-day window, eligible conditions (damaged, defective, wrong item), not eligible (customer damage, misuse), $500.00 approval threshold, and refund methods (original payment, store credit). |

## Eligibility checks

| Say | Routed to | Reply |
|---|---|---|
| `Can ITEM02 in order ORD1002 be refunded?` | eligibility_agent | `Good news! Headphones (ITEM02) in order ORD1002 is eligible for a refund of $100.00.` |
| `Can ITEM01 in order ORD1001 be refunded?` | eligibility_agent | `This item is not eligible for a refund: Item has not been delivered.` |
| `Can ITEM77 in order ORD1002 be refunded?` | eligibility_agent | `This item is not eligible for a refund: Order or item not found.` |

## Issuing a refund

**Decline (run):**

```
Customer: Please refund ITEM02 from order ORD1002

Bot: I can refund $100.00 for item ITEM02 in order ORD1002.

Approve this refund? (yes/no): no

Bot: Sorry, refund cancelled by customer.
```

Nothing is written to `orders.json`.

**Approve (not run):** answering `yes` issues the refund and writes
`refund_status`, `refund_amount`, `refund_id` and `refund_date` to `data/orders.json`.
The bot replies `Your refund of $100.00 has been issued. Your refund reference is <id>.`

**Repeat refund (not run):** asking again for the same item after a refund replies
`This item is not eligible for a refund: Item has already been refunded.`

**Window expired (not run):** if `delivered_at` is more than 30 days ago, the reply is
`This item is not eligible for a refund: Refund window has expired.`

To run the refund demo again, restore the data: `git checkout data/orders.json`
(or set the item's `refund_status` back to `not_refunded` and remove the `refund_*` fields).

## Known weak spots with a small model

These came from the 3B model choosing the wrong agent; the ID extraction was correct.

| Say | Routed to | Result |
|---|---|---|
| `Refund ITEM01 from order ORD1001` | policy_agent (expected refund_agent) | Shows the policy instead of a refusal |
| `Can I get a refund?` | policy_agent | Shows the policy (reasonable) |

Fixes: rephrase (`Please refund ITEM01 from order ORD1001` worked for ITEM02), or use
a larger model: `ollama pull llama3.1:8b` and set `LOCAL_MODEL=llama3.1:8b` in `.env`.

## Watching a scenario run

- **Studio:** shows each node as it runs. See the README section "Viewing the graph in
  LangGraph Studio".
- **LangSmith:** records the prompt, the model's choice and timings for each message.
  See "Tracing runs in LangSmith".
