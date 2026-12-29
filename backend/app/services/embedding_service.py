"""Generate text embeddings through the local Ollama HTTP API."""

import json
import math
from numbers import Real
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from app.core.config import settings


EMBEDDING_MODEL = "nomic-embed-text:latest"
EMBEDDING_DIMENSION = 768
REQUEST_TIMEOUT_SECONDS = 60


class OllamaEmbeddingError(Exception):
    """Raised when Ollama cannot provide a valid text embedding."""


def generate_embedding(text: str) -> list[float]:
    """Return one validated embedding vector for non-empty text."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Text must be a non-empty string.")

    request_body = json.dumps(
        {"model": EMBEDDING_MODEL, "input": text}
    ).encode("utf-8")
    request = Request(
        settings.ollama_base_url.rstrip("/") + "/api/embed",
        data=request_body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
            result = json.loads(response.read().decode("utf-8"))
    except HTTPError as error:
        raise OllamaEmbeddingError(
            f"Ollama embedding request failed with HTTP {error.code}."
        ) from error
    except URLError as error:
        if isinstance(error.reason, TimeoutError):
            raise OllamaEmbeddingError("Ollama embedding request timed out.") from error
        raise OllamaEmbeddingError(
            "Could not connect to Ollama for embeddings."
        ) from error
    except TimeoutError as error:
        raise OllamaEmbeddingError("Ollama embedding request timed out.") from error
    except OSError as error:
        raise OllamaEmbeddingError("Could not read the Ollama embedding response.") from error
    except (json.JSONDecodeError, UnicodeDecodeError) as error:
        raise OllamaEmbeddingError("Ollama returned invalid JSON for the embedding.") from error

    if not isinstance(result, dict):
        raise OllamaEmbeddingError("Ollama embedding response must be a JSON object.")

    embeddings = result.get("embeddings")
    if not isinstance(embeddings, list) or len(embeddings) != 1:
        raise OllamaEmbeddingError("Ollama response must contain one embedding vector.")

    vector = embeddings[0]
    if not isinstance(vector, list) or len(vector) != EMBEDDING_DIMENSION:
        raise OllamaEmbeddingError(
            f"Ollama embedding must contain exactly {EMBEDDING_DIMENSION} dimensions."
        )

    if any(
        isinstance(value, bool)
        or not isinstance(value, Real)
        or not math.isfinite(value)
        for value in vector
    ):
        raise OllamaEmbeddingError("Ollama embedding contains invalid numeric values.")

    return [float(value) for value in vector]
