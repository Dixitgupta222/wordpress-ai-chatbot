"""Unit tests for atomic knowledge document updates."""

import hashlib
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from sqlalchemy.exc import SQLAlchemyError

from app.services.knowledge_update_service import (
    ConcurrentKnowledgeDocumentUpdateError,
    DocumentUpdateResult,
    KnowledgeDocumentNotFoundError,
    update_document,
)


class RecordingTransaction:
    """Minimal transaction context for service-level unit tests."""

    def __init__(self) -> None:
        self.exited = False
        self.rolled_back = False

    def __enter__(self) -> "RecordingTransaction":
        return self

    def __exit__(self, exception_type: object, exception: object, traceback: object) -> bool:
        self.exited = True
        self.rolled_back = exception_type is not None
        return False


class KnowledgeUpdateServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.transactions: list[RecordingTransaction] = []
        self.session = Mock()
        self.session.begin.side_effect = self._begin_transaction

        self.document_repository_class = patch(
            "app.services.knowledge_update_service.KnowledgeDocumentRepository"
        ).start()
        self.chunk_repository_class = patch(
            "app.services.knowledge_update_service.KnowledgeChunkRepository"
        ).start()
        self.chunk_text = patch(
            "app.services.knowledge_update_service.chunk_text",
            return_value=["Replacement chunk one.", "Replacement chunk two."],
        ).start()
        self.generate_embedding = patch(
            "app.services.knowledge_update_service.generate_embedding",
            side_effect=[[0.1, 0.2], [0.3, 0.4]],
        ).start()
        self.addCleanup(patch.stopall)

        self.initial_document = self._document()
        self.current_document = self._document()
        self.document_repository = self.document_repository_class.return_value
        self.document_repository.get_by_source.return_value = self.initial_document
        self.document_repository.get_by_source_for_update.return_value = self.current_document
        self.chunk_repository = self.chunk_repository_class.return_value
        self.chunk_repository.delete_by_document_id.return_value = 2

    @staticmethod
    def _document(**overrides: object) -> SimpleNamespace:
        values: dict[str, object] = {
            "id": 17,
            "content_hash": "old-content-hash",
            "title": "Old title",
            "source_url": "https://example.test/old",
            "is_active": True,
            "updated_at": datetime(2026, 1, 1, tzinfo=timezone.utc),
        }
        values.update(overrides)
        return SimpleNamespace(**values)

    def _begin_transaction(self) -> RecordingTransaction:
        transaction = RecordingTransaction()
        self.transactions.append(transaction)
        return transaction

    def _update(self, **overrides: object) -> DocumentUpdateResult:
        values: dict[str, object] = {
            "source_type": "faq",
            "source_identifier": "faq-17",
            "title": "Updated title",
            "content": "new document content",
            "source_url": "https://example.test/new",
        }
        values.update(overrides)
        return update_document(self.session, **values)

    def test_successfully_replaces_chunks_and_updates_metadata(self) -> None:
        def generate_after_read_transaction(chunk: str) -> list[float]:
            self.assertTrue(self.transactions[-1].exited)
            return [0.1, 0.2] if chunk.endswith("one.") else [0.3, 0.4]

        self.generate_embedding.side_effect = generate_after_read_transaction
        result = self._update()

        expected_hash = hashlib.sha256(b"new document content").hexdigest()
        self.assertEqual(result, DocumentUpdateResult(17, 2, "updated"))
        self.chunk_repository.delete_by_document_id.assert_called_once_with(17)
        self.document_repository.update.assert_called_once_with(
            17,
            title="Updated title",
            source_url="https://example.test/new",
            content_hash=expected_hash,
        )
        self.assertEqual(
            self.chunk_repository.create.call_args_list,
            [
                call(
                    document_id=17,
                    chunk_index=0,
                    content="Replacement chunk one.",
                    embedding=[0.1, 0.2],
                ),
                call(
                    document_id=17,
                    chunk_index=1,
                    content="Replacement chunk two.",
                    embedding=[0.3, 0.4],
                ),
            ],
        )
        self.assertEqual(self.generate_embedding.call_count, 2)
        self.assertEqual(len(self.transactions), 2)
        self.assertFalse(self.transactions[1].rolled_back)

    def test_unchanged_content_skips_chunking_embeddings_and_writes(self) -> None:
        self.initial_document.content_hash = hashlib.sha256(
            b"new document content"
        ).hexdigest()

        result = self._update()

        self.assertEqual(result, DocumentUpdateResult(17, 0, "unchanged"))
        self.chunk_text.assert_not_called()
        self.generate_embedding.assert_not_called()
        self.chunk_repository.delete_by_document_id.assert_not_called()
        self.document_repository.update.assert_not_called()
        self.assertEqual(len(self.transactions), 1)

    def test_missing_document_raises_dedicated_exception(self) -> None:
        self.document_repository.get_by_source.return_value = None

        with self.assertRaisesRegex(KnowledgeDocumentNotFoundError, "No knowledge document"):
            self._update()

        self.chunk_text.assert_not_called()
        self.generate_embedding.assert_not_called()
        self.assertTrue(self.transactions[0].rolled_back)

    def test_embedding_failure_does_not_start_write_or_change_records(self) -> None:
        self.generate_embedding.side_effect = RuntimeError("embedding unavailable")

        with self.assertRaisesRegex(RuntimeError, "embedding unavailable"):
            self._update()

        self.assertEqual(len(self.transactions), 1)
        self.chunk_repository.delete_by_document_id.assert_not_called()
        self.document_repository.update.assert_not_called()
        self.chunk_repository.create.assert_not_called()

    def test_database_write_failure_rolls_back_chunk_replacement(self) -> None:
        self.chunk_repository.create.side_effect = [
            None,
            SQLAlchemyError("chunk insert failed"),
        ]

        with self.assertRaisesRegex(SQLAlchemyError, "chunk insert failed"):
            self._update()

        self.chunk_repository.delete_by_document_id.assert_called_once_with(17)
        self.document_repository.update.assert_called_once()
        self.assertEqual(self.chunk_repository.create.call_count, 2)
        self.assertTrue(self.transactions[1].rolled_back)

    def test_concurrent_document_modification_is_detected_before_replacement(self) -> None:
        self.current_document.content_hash = "newer-content-hash"

        with self.assertRaisesRegex(
            ConcurrentKnowledgeDocumentUpdateError, "changed while replacement content"
        ):
            self._update()

        self.chunk_repository.delete_by_document_id.assert_not_called()
        self.document_repository.update.assert_not_called()
        self.chunk_repository.create.assert_not_called()
        self.assertTrue(self.transactions[1].rolled_back)

    def test_document_removed_during_embedding_preparation_is_detected(self) -> None:
        self.document_repository.get_by_source_for_update.return_value = None

        with self.assertRaisesRegex(KnowledgeDocumentNotFoundError, "removed during"):
            self._update()

        self.chunk_repository.delete_by_document_id.assert_not_called()
        self.document_repository.update.assert_not_called()
        self.assertTrue(self.transactions[1].rolled_back)

    def test_empty_or_invalid_content_and_metadata_are_rejected(self) -> None:
        invalid_inputs = (
            {"content": " \n "},
            {"content": 123},
            {"title": " "},
            {"source_type": "unsupported"},
        )
        for invalid_input in invalid_inputs:
            with self.subTest(invalid_input=invalid_input):
                with self.assertRaises((TypeError, ValueError)):
                    self._update(**invalid_input)

        self.session.begin.assert_not_called()
        self.generate_embedding.assert_not_called()


if __name__ == "__main__":
    unittest.main()
