# Development

Tests, CI and using a hosted model. Back to the [README](../README.md).

## Running the tests

The tests cover the refund rules, ownership checks, atomic saves, ID extraction,
routing rules, approval, formatting and the whole graph with a fake supervisor, so
they need neither Ollama nor an API key and never touch `data/orders.json`.

```bash
source venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest
```

Expected: all tests pass in a couple of seconds. GitHub Actions runs the same tests
on Python 3.11, 3.12 and 3.13 for every push (`.github/workflows/ci.yml`).

## Using a hosted model instead

`agents/supervisor.py` uses `ChatOpenAI`, which works with any OpenAI-compatible
endpoint. To use OpenAI, OpenRouter or similar, change `model`, `base_url` and
`api_key` there and put the key in `.env`. Hosted APIs are billed separately
from chat subscriptions.
