"""Focused API tests for creating knowledge documents."""

import asyncio
import json
import unittest
from typing import Any
from unittest.mock import Mock, patch

from fastapi import FastAPI
from sqlalchemy.exc import SQLAlchemyError

from app.core.database import get_db
from app.routes.knowledge import router
from app.services.embedding_service import OllamaEmbeddingError
from app.services.knowledge_ingestion_service import (
    DocumentContentChangedError,
    IngestionResult,
)


def asgi_request(
    application: FastAPI,
    method: str,
    path: str,
    body: dict[str, Any] | None = None,
) -> tuple[int, dict[str, Any]]:
    """Send one JSON HTTP request directly through ASGI without httpx."""
    request_body = json.dumps(body or {}).encode("utf-8")
    messages: list[dict[str, Any]] = []
    has_sent_request = False

    async def receive() -> dict[str, Any]:
        nonlocal has_sent_request
        if not has_sent_request:
            has_sent_request = True
            return {
                "type": "http.request",
                "body": request_body,
                "more_body": False,
            }
        return {"type": "http.disconnect"}

    async def send(message: dict[str, Any]) -> None:
        messages.append(message)

    raw_path = path.encode("ascii")
    scope = {
        "type": "http",
        "asgi": {"version": "3.0", "spec_version": "2.3"},
        "http_version": "1.1",
        "method": method,
        "scheme": "http",
        "path": path,
        "raw_path": raw_path,
        "query_string": b"",
        "root_path": "",
        "headers": [(b"host", b"testserver"), (b"content-type", b"application/json")],
        "server": ("testserver", 80),
        "client": ("testclient", 12345),
    }
    asyncio.run(application(scope, receive, send))

    status = next(message["status"] for message in messages if message["type"] == "http.response.start")
    response_body = b"".join(
        message.get("body", b"")
        for message in messages
        if message["type"] == "http.response.body"
    )
    return status, json.loads(response_body)


class KnowledgeDocumentApiTests(unittest.TestCase):
    def setUp(self) -> None:
        self.application = FastAPI()
        self.application.include_router(router)
        self.session = object()

        def override_get_db():
            yield self.session

        self.application.dependency_overrides[get_db] = override_get_db
        self.addCleanup(self.application.dependency_overrides.clear)

        self.ingest_patcher = patch("app.routes.knowledge.ingest_document")
        self.ingest_document = self.ingest_patcher.start()
        self.addCleanup(self.ingest_patcher.stop)

    @staticmethod
    def valid_request() -> dict[str, str]:
        return {
            "source_type": "faq",
            "source_identifier": "faq-shipping",
            "title": "Shipping information",
            "content": "Shipping takes three business days.",
            "source_url": "https://example.test/shipping",
        }

    def test_successful_document_creation_returns_201(self) -> None:
        self.ingest_document.return_value = IngestionResult(71, 2, "created")

        status, body = asgi_request(
            self.application, "POST", "/knowledge/documents", self.valid_request()
        )

        self.assertEqual(status, 201)
        self.assertEqual(
            body,
            {"document_id": 71, "chunks_created": 2, "status": "created"},
        )
        self.ingest_document.assert_called_once_with(
            self.session,
            source_type="faq",
            source_identifier="faq-shipping",
            title="Shipping information",
            content="Shipping takes three business days.",
            source_url="https://example.test/shipping",
        )

    def test_unchanged_document_returns_200(self) -> None:
        self.ingest_document.return_value = IngestionResult(71, 0, "unchanged")

        status, body = asgi_request(
            self.application, "POST", "/knowledge/documents", self.valid_request()
        )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "unchanged")

    def test_invalid_request_data_returns_422_without_service_call(self) -> None:
        invalid_requests = (
            {**self.valid_request(), "source_type": "unknown"},
            {**self.valid_request(), "content": "   "},
            {**self.valid_request(), "title": ""},
        )
        for body in invalid_requests:
            with self.subTest(body=body):
                status, _ = asgi_request(
                    self.application, "POST", "/knowledge/documents", body
                )
                self.assertEqual(status, 422)

        self.ingest_document.assert_not_called()

    def test_changed_existing_document_returns_409(self) -> None:
        self.ingest_document.side_effect = DocumentContentChangedError(
            "Existing content changed."
        )

        status, body = asgi_request(
            self.application, "POST", "/knowledge/documents", self.valid_request()
        )

        self.assertEqual(status, 409)
        self.assertEqual(body["detail"], "Existing content changed.")

    def test_embedding_service_error_returns_503(self) -> None:
        self.ingest_document.side_effect = OllamaEmbeddingError("private detail")

        status, body = asgi_request(
            self.application, "POST", "/knowledge/documents", self.valid_request()
        )

        self.assertEqual(status, 503)
        self.assertEqual(
            body["detail"], "Knowledge embedding is temporarily unavailable."
        )

    def test_database_error_returns_503(self) -> None:
        self.ingest_document.side_effect = SQLAlchemyError("private database detail")

        status, body = asgi_request(
            self.application, "POST", "/knowledge/documents", self.valid_request()
        )

        self.assertEqual(status, 503)
        self.assertEqual(
            body["detail"], "The knowledge database is temporarily unavailable."
        )

    def test_service_validation_error_returns_422(self) -> None:
        self.ingest_document.side_effect = ValueError("Invalid content.")

        status, body = asgi_request(
            self.application, "POST", "/knowledge/documents", self.valid_request()
        )

        self.assertEqual(status, 422)
        self.assertEqual(body["detail"], "Invalid content.")


if __name__ == "__main__":
    unittest.main()
