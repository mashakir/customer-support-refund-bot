# Running the bot: scenarios

What to type and what you should see. Replies below were captured from real runs
with `llama3.2:3b` and the sample data in `data/`. Scenarios marked **not run** are
described from the code (and covered by the automated tests) because running them
would change `data/orders.json`.

## Before you start

Run these from the project root. See the [setup guide](setup.md) for full setup.

1. Check Ollama is running: `curl localhost:11434` prints `Ollama is running`.
   If not, run `brew services start ollama`.
2. Check the model exists: `ollama list` shows the model named in `LOCAL_MODEL`.
3. Activate the environment: `source venv/bin/activate`.
4. Start the bot: `python main.py`.
5. Enter a customer ID when asked, then chat. Type `exit` to quit.

## Sample data

| Customer | Order | Item | State |
|---|---|---|---|
| `CUST01` | `ORD1001` | `ITEM01` Laptop, $800 | shipped, not delivered |
| `CUST02` | `ORD1002` | `ITEM02` Headphones, $100 | delivered 2026-12-20, damaged, return requested |

Each customer can only see their own orders. `ORD1002` stops being refundable after
about 2027-01-19 (30-day window); edit `delivered_at` in `data/orders.json` to keep testing.

## Signing in

| Enter | Result |
|---|---|
| `CUST02` | `Signed in as CUST02. Type 'exit' to quit.` |
| `CUST99` | `Sorry, that customer ID was not found.` and you are asked again (3 tries, then the bot exits) |

## Order status (signed in as CUST02 unless noted)

| Say | Reply |
|---|---|
| `Where is my order ORD1002?` | `Order ORD1002 is delivered.` / `Tracking number: TRK456.` / `Items:` / `  - Headphones (ITEM02), 1 x $100.00 - return requested` |
| `Where is my order?` | `Please provide an order ID.` |
| `Where is ORD1001?` (CUST02 asking about CUST01's order) | `Sorry, order ORD1001 not found.` |
| `Where is my order ORD1001?` (as CUST01) | `Order ORD1001 is shipped.` / `Tracking number: TRK123.` / `Items:` / `  - Laptop (ITEM01), 1 x $800.00 - not delivered yet` |

Someone else's order gets the same reply as a missing one, on purpose.

## Refund policy

| Say | Reply |
|---|---|
| `What is your refund policy?` | Lists the 30-day window, eligible conditions (damaged, defective, wrong item), not eligible (customer damage, misuse), the $500.00 approval limit, and refund methods (original payment, store credit). |

## Eligibility checks

| Say | Reply |
|---|---|
| `Can ITEM02 in order ORD1002 be refunded?` (CUST02) | `Good news! Headphones (ITEM02) in order ORD1002 is eligible for a refund of $100.00.` |
| `Can ITEM01 in order ORD1001 be refunded?` (CUST01) | `This item is not eligible for a refund: Item has not been delivered.` |
| `Can ITEM77 in order ORD1002 be refunded?` (CUST02) | `This item is not eligible for a refund: Order or item not found.` |

## Remembering the last order and item

```
Customer: Where is my order ORD1002?
Bot: Order ORD1002 is delivered. ...

Customer: Can it be refunded?
Bot: Good news! Headphones (ITEM02) in order ORD1002 is eligible for a refund of $100.00.
```

`ORD1002` has one item, so the item is assumed. If an order has several items the bot
asks which one: `Please provide both order ID and item ID`. IDs that were not found
(such as `ITEM77`) are not remembered.

## Issuing a refund

**Decline (run, as CUST02):**

```
Customer: Refund it

Bot: I can refund $100.00 for item ITEM02 in order ORD1002.

Approve this refund? (yes/no): no

Bot: Sorry, refund cancelled by customer.
```

Nothing is written to `orders.json`. Only `yes` or `y` approves; replies such as
`yes please` cancel the refund, so a refund is never issued by accident.

**Refused up front (run, as CUST01):** `Refund ITEM01 from order ORD1001` replies
`This item is not eligible for a refund: Item has not been delivered.` and never asks
for approval. This message goes to the refund agent even if the small model first
picks the policy agent, because direct refund requests are recognised by code.

**Approve (not run):** answering `yes` issues the refund, writes `refund_status`,
`refund_amount`, `refund_id` and `refund_date` to `data/orders.json`, and replies
`Your refund of $100.00 has been issued. Your refund reference is <id>.`

**Repeat refund (not run):** asking again replies
`This item is not eligible for a refund: Item has already been refunded.`

**Window expired (not run):** if `delivered_at` is more than 30 days ago, the reply is
`This item is not eligible for a refund: Refund window has expired.`

**High-value refund (not run, no such item in the sample data):** above $500 the bot
adds `This is above the $500.00 approval limit, so it needs extra confirmation.` and
asks you to type the order ID to approve instead of `yes`.

To run the refund demo again, restore the data: `git checkout data/orders.json`.

## When something is wrong

| Situation | Reply |
|---|---|
| Ollama is stopped | `The assistant is offline. Start Ollama (brew services start ollama) and try again.` |
| Model not installed | `The language model is not installed. Run ollama pull <model>...` |
| Model gives no usable answer | `Sorry, I didn't understand that. Could you rephrase?` |

The technical details are in `logs/bot.log`.

## Known weak spot with a small model

The 3B model can still pick the wrong agent for unusual wording, for example a
question phrased in a way that is neither clearly a refund request nor a question.
Rephrase, or use a larger model: `ollama pull llama3.1:8b` and set
`LOCAL_MODEL=llama3.1:8b` in `.env`.

## Watching a scenario run

- **Studio:** shows each node as it runs. Input needs a customer, for example
  `{"user_message": "Where is my order ORD1002?", "customer_id": "CUST02"}`.
- **LangSmith:** records the prompt, the model's choice and timings for each message.
