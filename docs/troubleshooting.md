# Troubleshooting and limitations

Common problems and known limits. Back to the [README](../README.md).

## Troubleshooting

| Problem | Fix |
|---|---|
| `Connection refused` / `could not connect` | Ollama isn't running. Run `brew services start ollama`. |
| `model not found` | Run `ollama pull <model>` for the model in `LOCAL_MODEL`. |
| `address already in use` on `ollama serve` | The server is already running. Don't start it twice. |
| Wrong agent chosen | Use a larger model, such as `llama3.1:8b`. |
| "Please provide an order ID" although you gave one | IDs must look like `ORD1002` / `ITEM02`. Change the patterns in `graph/workflow.py` if your IDs differ. |
| "Sorry, order ... not found" for an order that exists | It belongs to a different customer. Sign in as the owner (see the sample data table). |
| "Please sign in with your customer ID first" | In Studio, add `"customer_id": "CUST02"` to the input. |
| "Sorry, that customer ID was not found" | Use an ID from `data/orders.json`, such as `CUST01` or `CUST02`. |
| "The assistant is offline" | Ollama is not running. Run `brew services start ollama`. Details are in `logs/bot.log`. |
| Model name in `.env` seems ignored | Check the variable name spelling: it must be `LOCAL_MODEL`. |
| `langgraph-cli` fails to install (`grpcio-tools`) | Use a separate Python 3.14 virtual environment (see [Studio and LangSmith](observability.md)). |
| No runs in the LangSmith portal | Log in with the account that owns the key, check the workspace and time filter, and look in the project named in `LANGSMITH_PROJECT`. Studio runs may appear under `default`. |

## Limitations

- Demo data only: orders live in a JSON file, and refunds do not touch any payment system.
- Sign-in is a customer ID with no password, so it is not real authentication.
- File locking only protects against concurrent refunds inside one process.
- Memory lasts for one sign-in and is lost on exit.
- A small local model can pick the wrong agent on unusual wording. The routing rules
  cover direct refund requests; a larger model (`llama3.1:8b`) helps with the rest.
- IDs must look like `ORD1234` and `ITEM12`.
- Prices are shown with `$`; the data has no currency field.
