# Studio and LangSmith (optional)

See the graph and trace runs. Neither is needed to run the bot. Back to the [README](../README.md).

## Viewing the graph in LangGraph Studio (optional)

Studio shows the graph and each node running, with the state at every step.

1. Studio's CLI needs a Python version that has prebuilt `grpcio-tools` wheels.
   It failed to install on Python 3.15 and worked on Python 3.14, so use a
   separate virtual environment with Python 3.14:
   ```bash
   python3.14 -m venv .venv-studio
   .venv-studio/bin/pip install -r requirements.txt "langgraph-cli[inmem]"
   ```
2. Make sure Ollama is running ([setup step 6](setup.md#step-6-check-the-server-is-running)).
3. Start the dev server from the project root:
   ```bash
   .venv-studio/bin/langgraph dev
   ```
4. Open `https://smith.langchain.com/studio/?baseUrl=http://127.0.0.1:2024`
   (free LangSmith login in the browser) and choose the `support` graph.
5. Enter input such as
   `{"user_message": "Where is my order ORD1002?", "customer_id": "CUST02"}` and run it.
   `customer_id` is required; without it the bot asks you to sign in.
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
