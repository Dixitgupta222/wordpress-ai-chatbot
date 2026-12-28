"""Chat response service backed by the local Ollama HTTP API."""

import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings


class OllamaUnavailableError(Exception):
    """Raised when Ollama cannot provide a valid chat response."""


def generate_reply(message: str) -> str:
    """Send a visitor message to Ollama and return its generated response."""
    request_body = json.dumps(
        {
            "model": settings.ollama_model,
            "messages": [{"role": "user", "content": message}],
            "stream": False,
        }
    ).encode("utf-8")
    request = Request(
        settings.ollama_base_url.rstrip("/") + "/api/chat",
        data=request_body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=120) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not isinstance(result, dict):
            raise ValueError("Ollama response was not a JSON object.")

        message_data = result.get("message")
        if not isinstance(message_data, dict):
            raise ValueError("Ollama response did not contain a message object.")

        reply = message_data.get("content")
        if not isinstance(reply, str) or not reply.strip():
            raise ValueError("Ollama response did not contain reply text.")

        return reply.strip()
    except (HTTPError, URLError, TimeoutError, OSError, ValueError) as error:
        raise OllamaUnavailableError("Ollama did not provide a valid response.") from error
