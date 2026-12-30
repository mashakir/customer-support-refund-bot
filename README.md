# Customer Support Refund Bot

A multi-agent customer support assistant built with [LangGraph](https://langchain-ai.github.io/langgraph/).
Customers chat in plain English in the terminal. The bot checks order status, explains
the refund policy, decides whether an item can be refunded, and issues refunds only
after the customer confirms. It runs on your machine with a local LLM (Ollama), so
there is no API key and no cost.

## What it does

- **Four specialists:** order status, refund policy, refund eligibility, refund issuing.
- **Plain-English replies**, written by code rather than the model, so wording is stable.
- **Confirmation before any refund**, with a stronger check for high-value refunds.
- **Customer sign-in:** you only see your own orders.
- **Remembers the last order and item**, so "Can it be refunded?" and "Refund it" work.
- **Tested:** a pytest suite that needs neither an LLM nor an API key.

## Quick start

Needs Python 3.11+ and [Ollama](https://ollama.com). Full steps are in the
[setup guide](docs/setup.md).

```bash
git clone <your-repo-url> && cd <repo-folder>
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt

brew install ollama && brew services start ollama   # macOS; see setup guide for others
ollama pull llama3.2:3b
cp -n .env.example .env        # keeps an existing .env
# then set LOCAL_MODEL=llama3.2:3b in .env

python main.py
```

Sign in as `CUST02`, then try `Where is my order ORD1002?`, `Can it be refunded?`
and `Refund it`. Type `exit` to quit.

## Documentation

| Page | What is in it |
|---|---|
| [Setup guide](docs/setup.md) | Step-by-step install, model download and configuration |
| [How it works](docs/how-it-works.md) | The flow, refund rules, approval, memory, code layout |
| [Scenarios](docs/scenarios.md) | What to type, sample data, and the replies to expect |
| [Troubleshooting](docs/troubleshooting.md) | Common problems and known limitations |
| [Studio and LangSmith](docs/observability.md) | Optional: view the graph and trace runs |
| [Development](docs/development.md) | Running the tests, CI, using a hosted model |

## Project layout

```
main.py            chat loop (sign-in, memory, confirmation)
graph/             workflow, routing rules, approval, reply formatting
agents/            supervisor (LLM) and specialist agents
tools/             order, policy and refund logic
data/              mock orders and refund policy (JSON)
tests/             pytest suite
docs/              documentation
```
