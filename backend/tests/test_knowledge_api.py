"""Focused API tests for creating knowledge documents."""

import asyncio
import json
import unittest
from contextlib import nullcontext
from types import SimpleNamespace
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
from app.services.knowledge_update_service import (
    ConcurrentKnowledgeDocumentUpdateError,
    DocumentUpdateResult,
    KnowledgeDocumentNotFoundError,
)
from app.services.knowledge_deletion_service import (
    DocumentDeletionResult,
    KnowledgeDocumentDeletionNotFoundError,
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
        self.session = Mock()
        self.session.begin.return_value = nullcontext()

        def override_get_db():
            yield self.session

        self.application.dependency_overrides[get_db] = override_get_db
        self.addCleanup(self.application.dependency_overrides.clear)

        self.ingest_patcher = patch("app.routes.knowledge.ingest_document")
        self.ingest_document = self.ingest_patcher.start()
        self.addCleanup(self.ingest_patcher.stop)

        self.update_patcher = patch("app.routes.knowledge.update_document")
        self.update_document = self.update_patcher.start()
        self.addCleanup(self.update_patcher.stop)

        self.delete_patcher = patch("app.routes.knowledge.delete_document")
        self.delete_document = self.delete_patcher.start()
        self.addCleanup(self.delete_patcher.stop)

    @staticmethod
    def valid_request() -> dict[str, str]:
        return {
            "source_type": "faq",
            "source_identifier": "faq-shipping",
            "title": "Shipping information",
            "content": "Shipping takes three business days.",
            "source_url": "https://example.test/shipping",
        }

    @staticmethod
    def valid_update_request() -> dict[str, str]:
        return {
            "source_type": "faq",
            "source_identifier": "faq-shipping",
            "title": "Updated shipping information",
            "content": "Updated shipping takes two business days.",
            "source_url": "https://example.test/shipping-updated",
        }

    def prepare_document_lookup(self, document: object | None):
        repository_patcher = patch("app.routes.knowledge.KnowledgeDocumentRepository")
        repository_class = repository_patcher.start()
        self.addCleanup(repository_patcher.stop)
        repository_class.return_value.get_by_id.return_value = document
        return repository_class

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

    def test_successful_update_returns_200(self) -> None:
        repository_class = self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="faq", source_identifier="faq-shipping")
        )
        self.update_document.return_value = DocumentUpdateResult(101, 3, "updated")

        status, body = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 200)
        self.assertEqual(
            body,
            {"document_id": 101, "chunks_created": 3, "status": "updated"},
        )
        repository_class.return_value.get_by_id.assert_called_once_with(101)
        self.update_document.assert_called_once_with(
            self.session,
            source_type="faq",
            source_identifier="faq-shipping",
            title="Updated shipping information",
            content="Updated shipping takes two business days.",
            source_url="https://example.test/shipping-updated",
        )

    def test_unchanged_update_returns_200(self) -> None:
        self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="faq", source_identifier="faq-shipping")
        )
        self.update_document.return_value = DocumentUpdateResult(101, 0, "unchanged")

        status, body = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 200)
        self.assertEqual(body["status"], "unchanged")

    def test_missing_document_id_returns_404(self) -> None:
        repository_class = self.prepare_document_lookup(None)

        status, _ = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 404)
        self.update_document.assert_not_called()
        repository_class.return_value.get_by_id.assert_called_once_with(101)

    def test_source_identity_mismatch_returns_409(self) -> None:
        self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="wordpress_post", source_identifier="post-1")
        )

        status, _ = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 409)
        self.update_document.assert_not_called()

    def test_invalid_update_request_returns_422(self) -> None:
        invalid_body = {**self.valid_update_request(), "content": "  "}

        status, _ = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            invalid_body,
        )
        invalid_path_status, _ = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/0",
            self.valid_update_request(),
        )

        self.assertEqual(status, 422)
        self.assertEqual(invalid_path_status, 422)
        self.update_document.assert_not_called()

    def test_concurrent_update_returns_409(self) -> None:
        self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="faq", source_identifier="faq-shipping")
        )
        self.update_document.side_effect = ConcurrentKnowledgeDocumentUpdateError(
            "The document changed concurrently."
        )

        status, body = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 409)
        self.assertEqual(body["detail"], "The document changed concurrently.")

    def test_update_service_not_found_returns_404(self) -> None:
        self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="faq", source_identifier="faq-shipping")
        )
        self.update_document.side_effect = KnowledgeDocumentNotFoundError(
            "Document was removed before update."
        )

        status, _ = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 404)

    def test_update_embedding_failure_returns_503(self) -> None:
        self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="faq", source_identifier="faq-shipping")
        )
        self.update_document.side_effect = OllamaEmbeddingError("private detail")

        status, body = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 503)
        self.assertNotIn("private detail", body["detail"])

    def test_update_database_failure_returns_503(self) -> None:
        self.prepare_document_lookup(
            SimpleNamespace(id=101, source_type="faq", source_identifier="faq-shipping")
        )
        self.update_document.side_effect = SQLAlchemyError("private database detail")

        status, body = asgi_request(
            self.application,
            "PUT",
            "/knowledge/documents/101",
            self.valid_update_request(),
        )

        self.assertEqual(status, 503)
        self.assertNotIn("private database detail", body["detail"])

    def test_successful_deletion_returns_200_and_document_id(self) -> None:
        self.delete_document.return_value = DocumentDeletionResult(101, "deleted")

        status, body = asgi_request(
            self.application, "DELETE", "/knowledge/documents/101"
        )

        self.assertEqual(status, 200)
        self.assertEqual(body, {"document_id": 101, "status": "deleted"})
        self.delete_document.assert_called_once_with(self.session, 101)

    def test_missing_document_deletion_returns_404(self) -> None:
        self.delete_document.side_effect = KnowledgeDocumentDeletionNotFoundError(
            "Knowledge document with ID 101 does not exist."
        )

        status, body = asgi_request(
            self.application, "DELETE", "/knowledge/documents/101"
        )

        self.assertEqual(status, 404)
        self.assertIn("does not exist", body["detail"])
        self.delete_document.assert_called_once_with(self.session, 101)

    def test_invalid_document_id_returns_422_without_service_call(self) -> None:
        status, _ = asgi_request(
            self.application, "DELETE", "/knowledge/documents/0"
        )

        self.assertEqual(status, 422)
        self.delete_document.assert_not_called()

    def test_database_deletion_error_returns_503_without_internal_detail(self) -> None:
        self.delete_document.side_effect = SQLAlchemyError("private database detail")

        status, body = asgi_request(
            self.application, "DELETE", "/knowledge/documents/101"
        )

        self.assertEqual(status, 503)
        self.assertNotIn("private database detail", body["detail"])
        self.delete_document.assert_called_once_with(self.session, 101)


if __name__ == "__main__":
    unittest.main()
