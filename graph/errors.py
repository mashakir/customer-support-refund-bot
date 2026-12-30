"""Turn technical errors into messages a customer can act on."""

import openai


def friendly_error(error: Exception) -> str:
    if isinstance(error, openai.APIConnectionError):
        return (
            "The assistant is offline. Start Ollama "
            "(brew services start ollama) and try again."
        )

    if isinstance(error, openai.NotFoundError):
        return (
            "The language model is not installed. Run "
            "`ollama pull <model>` for the model set in LOCAL_MODEL."
        )

    if isinstance(error, openai.APIStatusError):
        return (
            f"The language model returned an error ({error.status_code}). "
            "Please try again."
        )

    return "Sorry, something went wrong. Please try again."
