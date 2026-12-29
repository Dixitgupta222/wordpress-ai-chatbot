"""Mocked tests for the Ollama embedding service."""

import json
import unittest
from io import BytesIO
from urllib.error import HTTPError, URLError
from unittest.mock import Mock, patch

from app.core.config import settings
from app.services.embedding_service import (
    EMBEDDING_DIMENSION,
    EMBEDDING_MODEL,
    OllamaEmbeddingError,
    generate_embedding,
)


def make_response(payload: object) -> Mock:
    """Build a context-manager response with JSON bytes."""
    response = Mock()
    response.__enter__ = Mock(return_value=response)
    response.__exit__ = Mock(return_value=False)
    response.read.return_value = json.dumps(payload).encode("utf-8")
    return response


class EmbeddingServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.vector = [0.25] * EMBEDDING_DIMENSION

    @patch("app.services.embedding_service.urlopen")
    def test_generates_embedding_using_configured_url_and_model(self, mocked_urlopen: Mock) -> None:
        mocked_urlopen.return_value = make_response({"embeddings": [self.vector]})

        with patch.object(settings, "ollama_base_url", "http://ollama.test/"):
            result = generate_embedding("A business FAQ")

        self.assertEqual(result, self.vector)
        request = mocked_urlopen.call_args.args[0]
        self.assertEqual(request.full_url, "http://ollama.test/api/embed")
        self.assertEqual(
            json.loads(request.data.decode("utf-8")),
            {"model": EMBEDDING_MODEL, "input": "A business FAQ"},
        )
        self.assertEqual(mocked_urlopen.call_args.kwargs["timeout"], 60)

    @patch("app.services.embedding_service.urlopen")
    def test_rejects_empty_or_whitespace_text_without_http_call(self, mocked_urlopen: Mock) -> None:
        for text in ("", "   \n"):
            with self.subTest(text=repr(text)):
                with self.assertRaises(ValueError):
                    generate_embedding(text)
        mocked_urlopen.assert_not_called()

    @patch("app.services.embedding_service.urlopen")
    def test_reports_connection_failure(self, mocked_urlopen: Mock) -> None:
        mocked_urlopen.side_effect = URLError("offline")
        with self.assertRaisesRegex(OllamaEmbeddingError, "Could not connect"):
            generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_reports_timeout(self, mocked_urlopen: Mock) -> None:
        mocked_urlopen.side_effect = URLError(TimeoutError("timed out"))
        with self.assertRaisesRegex(OllamaEmbeddingError, "timed out"):
            generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_reports_http_failure(self, mocked_urlopen: Mock) -> None:
        mocked_urlopen.side_effect = HTTPError(
            "http://ollama.test/api/embed", 503, "Unavailable", None, BytesIO()
        )
        with self.assertRaisesRegex(OllamaEmbeddingError, "HTTP 503"):
            generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_reports_invalid_json(self, mocked_urlopen: Mock) -> None:
        response = Mock()
        response.__enter__ = Mock(return_value=response)
        response.__exit__ = Mock(return_value=False)
        response.read.return_value = b"not json"
        mocked_urlopen.return_value = response

        with self.assertRaisesRegex(OllamaEmbeddingError, "invalid JSON"):
            generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_rejects_malformed_or_wrong_dimension_embedding(self, mocked_urlopen: Mock) -> None:
        invalid_payloads = (
            [],
            {"embeddings": []},
            {"embeddings": [[0.0] * (EMBEDDING_DIMENSION - 1)]},
            {"embeddings": [["not a number"] * EMBEDDING_DIMENSION]},
        )
        for payload in invalid_payloads:
            with self.subTest(payload_type=type(payload).__name__):
                mocked_urlopen.return_value = make_response(payload)
                with self.assertRaises(OllamaEmbeddingError):
                    generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_rejects_nan_embedding_value(self, mocked_urlopen: Mock) -> None:
        invalid_vector = self.vector.copy()
        invalid_vector[0] = float("nan")
        mocked_urlopen.return_value = make_response({"embeddings": [invalid_vector]})

        with self.assertRaisesRegex(OllamaEmbeddingError, "invalid numeric values"):
            generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_rejects_positive_and_negative_infinity(self, mocked_urlopen: Mock) -> None:
        for invalid_value in (float("inf"), float("-inf")):
            with self.subTest(value=invalid_value):
                invalid_vector = self.vector.copy()
                invalid_vector[0] = invalid_value
                mocked_urlopen.return_value = make_response({"embeddings": [invalid_vector]})

                with self.assertRaisesRegex(OllamaEmbeddingError, "invalid numeric values"):
                    generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_rejects_boolean_embedding_value(self, mocked_urlopen: Mock) -> None:
        invalid_vector = self.vector.copy()
        invalid_vector[0] = True
        mocked_urlopen.return_value = make_response({"embeddings": [invalid_vector]})

        with self.assertRaisesRegex(OllamaEmbeddingError, "invalid numeric values"):
            generate_embedding("some text")

    @patch("app.services.embedding_service.urlopen")
    def test_rejects_non_string_input_without_http_call(self, mocked_urlopen: Mock) -> None:
        for text in (None, 123):
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    generate_embedding(text)

        mocked_urlopen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
