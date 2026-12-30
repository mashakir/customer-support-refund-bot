# Customer Support Refund Bot

A multi-agent customer support assistant built with [LangGraph](https://langchain-ai.github.io/langgraph/).
A supervisor LLM reads the customer's message and routes it to a specialist agent.
Replies are written in plain English, and refunds always ask for your confirmation first.

## How it works

```
Customer message
      |
  Supervisor (LLM) --> picks one agent and extracts order/item IDs
      |
      +--> order_agent        order status and tracking
      +--> policy_agent       refund policy rules
      +--> eligibility_agent  can this item be refunded?
      +--> refund_agent       issue the refund (asks for yes/no approval first)
```

Only the supervisor uses an LLM. The agents read and write the mock data in `data/`.

## Project layout

```
main.py             command-line chat loop
graph/workflow.py   LangGraph workflow and routing
graph/formatting.py turns results into plain-English replies
agents/             supervisor and specialist agents
tools/              order, policy and refund logic
data/               orders.json, refund_policy.json (mock data)
```

## Requirements

- Python 3.10 or newer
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

### Step 8: Configure the model (optional)

Create a file named `.env` in the project root:

```
LOCAL_MODEL=llama3.2:3b
LOCAL_LLM_URL=http://localhost:11434/v1
```

If you skip this step, the defaults are `llama3.1:8b` and the URL above, so
either pull `llama3.1:8b` in step 7 or create the `.env` file.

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

Sample IDs are in `data/orders.json`. Issuing a refund updates that file, so
restore it (for example with `git checkout data/orders.json`) to reset the demo.

## Using a hosted model instead

`agents/supervisor.py` uses `ChatOpenAI`, which works with any OpenAI-compatible
endpoint. To use OpenAI, OpenRouter or similar, change `model`, `base_url` and
`api_key` there and put the key in `.env`. Hosted APIs are billed separately
from chat subscriptions.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Connection refused` / `could not connect` | Ollama isn't running. Run `brew services start ollama`. |
| `model not found` | Run `ollama pull <model>` for the model in `LOCAL_MODEL`. |
| `address already in use` on `ollama serve` | The server is already running. Don't start it twice. |
| Wrong agent chosen or IDs mixed up | Use a larger model, such as `llama3.1:8b`. |
