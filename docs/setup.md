# Setup guide

Everything needed to run the bot on your machine. Back to the [README](../README.md).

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

Copy the template and edit it (`cp .env.example .env`), or create a file named
`.env` in the project root:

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

You should see the `CUSTOMER SUPPORT MULTI-AGENT BOT` banner and a prompt for your
customer ID. Enter `CUST02`, then you get the `Customer:` prompt.

### Step 10: Try it

Sign in as `CUST02` (who owns `ORD1002`) and try:

| Say this | What happens |
|---|---|
| `Where is my order ORD1002?` | Shows status, tracking and items |
| `What is your refund policy?` | Explains the refund rules |
| `Can ITEM02 in order ORD1002 be refunded?` | Checks eligibility |
| `Can it be refunded?` | Same check, using the remembered order and item |
| `Refund ITEM02 from order ORD1002` | Asks `Approve this refund? (yes/no)` |

Sign in as `CUST01` instead to see an order that cannot be refunded (`ORD1001`,
not yet delivered). Type `exit` to quit.

More scenarios, with the exact replies to expect, are in [scenarios.md](scenarios.md).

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
changes. `.env.example` lists every variable.
