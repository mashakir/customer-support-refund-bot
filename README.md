# Customer Support Refund Bot

A multi-agent customer support assistant built with [LangGraph](https://langchain-ai.github.io/langgraph/).
Customers type questions in plain English in the terminal. The bot checks order
status, explains the refund policy, decides whether an item can be refunded, and
issues refunds only after the customer confirms. It runs entirely on your machine
with a local LLM (no API key, no cost).

## How it works

### The flow

```
Customer message
      |
  [supervisor]  an LLM picks ONE specialist; code extracts the order/item IDs
      |
      +--> [order]        order status, tracking number, items
      +--> [policy]       refund window, eligible conditions, methods
      +--> [eligibility]  can this item be refunded, and for how much?
      +--> [refund]       re-checks eligibility, asks yes/no, then issues the refund
                |
          plain-English reply (graph/formatting.py)
```

Each message goes through the graph once:

1. **Supervisor.** The LLM reads the message and chooses one agent: `order_agent`,
   `policy_agent`, `eligibility_agent` or `refund_agent`. This is the only place an
   LLM is used, and it only makes that choice.
2. **ID extraction.** Order IDs (`ORD1002`) and item IDs (`ITEM02`) are found in the
   message with a regex, not by the LLM, because small local models often mix them up.
   The LLM's values are used only as a fallback.
3. **Specialist.** The chosen agent calls plain Python in `tools/`, which reads
   `data/orders.json` and `data/refund_policy.json`. If an ID the action needs is
   missing, the bot asks for it instead of guessing.
4. **Reply.** The result is turned into a sentence by `graph/formatting.py`. This is
   deterministic code, so the wording never depends on the model.

### The refund rules

An item is refundable only if all of these are true, checked in this order:

1. It has been delivered.
2. A return was requested.
3. Its condition is one the policy accepts (`damaged`, `defective`, `wrong_item`).
4. It has not already been refunded.
5. It is still inside the refund window (30 days after delivery).

The first failing rule becomes the reason the bot gives. The refund amount is
`price x quantity`.

### Refund approval

When the customer asks for a refund, the `refund` node checks eligibility again and
then **pauses the graph** with LangGraph's `interrupt`. `main.py` shows the amount and
asks `Approve this refund? (yes/no)`. Only `yes` resumes the same run and issues the
refund; anything else cancels it. The refund writes the status, amount, an ID and a
timestamp back into `data/orders.json`.

Policy files also define `requires_approval_above` (500). Eligibility results flag
refunds above that amount, but the bot asks for confirmation on every refund.

### State and memory

Every message starts a fresh run with its own state (`user_message`, `order_id`,
`item_id`, `selected_agent`, `result`). The bot does not remember earlier messages,
so include the IDs in each request. The paused-refund state is held in memory by
LangGraph's `MemorySaver` and is lost when the program exits.

### LangGraph vs LangSmith

- **LangGraph** is the library that builds and runs the workflow above. The bot
  cannot work without it.
- **LangSmith** is an optional web service that records runs so you can inspect
  them. The bot works the same without it.

## Project layout

```
main.py             command-line chat loop
graph/workflow.py   LangGraph workflow and routing (app for the CLI, studio_app for Studio)
graph/formatting.py turns results into plain-English replies
agents/             supervisor and specialist agents
tools/              order, policy and refund logic
data/               orders.json, refund_policy.json (mock data)
langgraph.json      config for LangGraph Studio
docs/scenarios.md   scenarios to try and the replies to expect
requirements.txt    Python packages
.env                your settings and keys (not committed)
```

## Requirements

- Python 3.11 or newer (required by `langgraph`, `langchain-openai` and `langsmith`)
- [Ollama](https://ollama.com) to run the LLM locally (free, no API key)
- About 5 GB of free disk space for the model

## Step-by-step guide

### Step 1: Get the code

```bash
git clone <your-repo-url>
cd <repo-folder>
```

### Step 2: Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

Your prompt should now start with `(venv)`.

### Step 3: Install the Python packages

```bash
pip install -r requirements.txt
```

### Step 4: Install Ollama

macOS:
```bash
brew install ollama
```
Other systems: download it from https://ollama.com/download.

### Step 5: Start the Ollama server

```bash
brew services start ollama
```
Without Homebrew, run `ollama serve` in a separate terminal and leave it open.
Start it only once. If you see `address already in use`, it is already running.

### Step 6: Check the server is running

```bash
curl localhost:11434
```
Expected output: `Ollama is running`

### Step 7: Download a model (one time)

```bash
ollama pull llama3.2:3b
```
You should see `pulling manifest`, then progress bars, then `success`.
This works from any folder. For better routing accuracy, use `llama3.1:8b`
instead (about 5 GB).

### Step 8: Configure the model

Create a file named `.env` in the project root:

```
LOCAL_MODEL=llama3.2:3b
LOCAL_LLM_URL=http://localhost:11434/v1
```

Names must be spelled exactly, with no spaces around `=` and no quotes.
If you skip this step, the default model is `llama3.1:8b`, so you would have
to pull that one in step 7 instead. `.env` is git-ignored; never commit keys.

### Step 9: Run the bot

From the project root, with the virtual environment active:

```bash
python main.py
```

You should see the `CUSTOMER SUPPORT MULTI-AGENT BOT` banner and a
`Customer:` prompt.

### Step 10: Try it

Use IDs from `data/orders.json`:

| Say this | What happens |
|---|---|
| `Where is my order ORD1002?` | Shows status, tracking and items |
| `What is your refund policy?` | Explains the refund rules |
| `Can ITEM02 in order ORD1002 be refunded?` | Checks eligibility |
| `Refund ITEM02 from order ORD1002` | Asks `Approve this refund? (yes/no)` |

Type `exit` to quit.

More scenarios, with the exact replies to expect, are in [docs/scenarios.md](docs/scenarios.md).

## Sample data

The demo data lives in `data/orders.json`:

| Order | Item | Price | State | What you can try |
|---|---|---|---|---|
| `ORD1001` | `ITEM01` Laptop | $800 | shipped, not delivered | Status check; refund is refused ("has not been delivered") |
| `ORD1002` | `ITEM02` Headphones | $100 | delivered 2026-12-20, damaged, return requested | Eligible; full refund flow |

Refund policy (`data/refund_policy.json`): 30-day window, eligible conditions
`damaged`, `defective`, `wrong_item`, refund methods `original_payment` and
`store_credit`, approval threshold $500.

Notes:
- `ORD1002` is only refundable until about 2027-01-19. After that the bot says the
  refund window has expired. To keep testing, change its `delivered_at` date.
- A successful refund edits `orders.json`. To run the refund demo again, set that
  item's `refund_status` back to `not_refunded` and remove the `refund_*` fields,
  or restore the file with `git checkout data/orders.json`.

## Configuration

Settings are read from `.env` in the project root (git-ignored, never commit it):

| Variable | Default | Purpose |
|---|---|---|
| `LOCAL_MODEL` | `llama3.1:8b` | Ollama model used by the supervisor |
| `LOCAL_LLM_URL` | `http://localhost:11434/v1` | Ollama's OpenAI-compatible endpoint |
| `LANGSMITH_API_KEY` | none | Optional, enables tracing |
| `LANGSMITH_TRACING` | off | Set `true` to send traces |
| `LANGSMITH_PROJECT` | `default` | Project name in the LangSmith portal |

Use `NAME=value` with no spaces around `=`, no quotes, and restart the app after
changes.

## Example conversation

```
Customer: Where is my order ORD1002?

Bot: Order ORD1002 is delivered.
Tracking number: TRK456.
Items:
  - Headphones (ITEM02), 1 x $100.00 - return requested

Customer: Please refund ITEM02 from order ORD1002

Bot: I can refund $100.00 for item ITEM02 in order ORD1002.

Approve this refund? (yes/no): yes

Bot: Your refund of $100.00 has been issued. Your refund reference is 3f2a...
```

## Viewing the graph in LangGraph Studio (optional)

Studio shows the graph and each node running, with the state at every step.

1. Studio's CLI needs a Python version that has prebuilt `grpcio-tools` wheels.
   It failed to install on Python 3.15 and worked on Python 3.14, so use a
   separate virtual environment with Python 3.14:
   ```bash
   python3.14 -m venv .venv-studio
   .venv-studio/bin/pip install -r requirements.txt "langgraph-cli[inmem]"
   ```
2. Make sure Ollama is running (step 6).
3. Start the dev server from the project root:
   ```bash
   .venv-studio/bin/langgraph dev
   ```
4. Open `https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024`
   (free LangSmith login in the browser) and choose the `support` graph.
5. Enter input such as `{"user_message": "Where is my order ORD1002?"}` and run it.
6. Press Ctrl+C in the terminal to stop the server.

Studio uses `studio_app` in `graph/workflow.py`, which is the same graph without a
custom checkpointer. The chat bot (`python main.py`) keeps using `app`.

## Tracing runs in LangSmith (optional)

LangSmith records every run as a trace: the steps, the exact LLM prompt and
reply, timing and errors.

1. Sign up at https://smith.langchain.com (free plan is enough).
2. Go to **Settings → API Keys → Create API Key** and copy the key (shown once).
3. Add these lines to `.env`:
   ```
   LANGSMITH_API_KEY=your-key
   LANGSMITH_TRACING=true
   LANGSMITH_PROJECT=refund-support-agent
   ```
4. Restart the app (`.env` is read at startup) and send a message.
5. In the portal, open **Tracing → Projects → refund-support-agent**, set the time
   filter to **Last 24 hours**, and click the newest row to see the trace tree.

Traces contain customer messages and order data and are sent to LangSmith's
cloud. Set `LANGSMITH_TRACING=false` to turn tracing off.

## Using a hosted model instead

`agents/supervisor.py` uses `ChatOpenAI`, which works with any OpenAI-compatible
endpoint. To use OpenAI, OpenRouter or similar, change `model`, `base_url` and
`api_key` there and put the key in `.env`. Hosted APIs are billed separately
from chat subscriptions.

## Limitations

- Demo data only: orders live in a JSON file, and refunds do not touch any payment system.
- No memory between messages, and no login or customer identity check.
- A small local model can pick the wrong agent on unusual wording. A larger model
  (`llama3.1:8b`) is more reliable.
- IDs must look like `ORD1234` and `ITEM12`.
- Prices are shown with `$`; the data has no currency field.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Connection refused` / `could not connect` | Ollama isn't running. Run `brew services start ollama`. |
| `model not found` | Run `ollama pull <model>` for the model in `LOCAL_MODEL`. |
| `address already in use` on `ollama serve` | The server is already running. Don't start it twice. |
| Wrong agent chosen | Use a larger model, such as `llama3.1:8b`. |
| "Please provide an order ID" although you gave one | IDs must look like `ORD1002` / `ITEM02`. Change the patterns in `graph/workflow.py` if your IDs differ. |
| Model name in `.env` seems ignored | Check the variable name spelling: it must be `LOCAL_MODEL`. |
| `langgraph-cli` fails to install (`grpcio-tools`) | Use a separate Python 3.14 virtual environment (see the Studio section). |
| No runs in the LangSmith portal | Log in with the account that owns the key, check the workspace and time filter, and look in the project named in `LANGSMITH_PROJECT`. Studio runs may appear under `default`. |
