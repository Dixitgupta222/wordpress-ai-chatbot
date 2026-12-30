"""Unit tests for the new-document knowledge ingestion workflow."""

import hashlib
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from app.services.knowledge_ingestion_service import (
    DocumentContentChangedError,
    IngestionResult,
    ingest_document,
)


def make_integrity_error(constraint_name: str, sqlstate: str = "23505") -> IntegrityError:
    """Create an IntegrityError with PostgreSQL-style diagnostic metadata."""
    original_error = SimpleNamespace(
        sqlstate=sqlstate,
        diag=SimpleNamespace(constraint_name=constraint_name),
    )
    return IntegrityError("test insert", {}, original_error)


class RecordingTransaction:
    """Minimal context manager recording transaction success or rollback."""

    def __init__(self) -> None:
        self.exited = False
        self.rolled_back = False

    def __enter__(self) -> "RecordingTransaction":
        return self

    def __exit__(self, exception_type: object, exception: object, traceback: object) -> bool:
        self.exited = True
        self.rolled_back = exception_type is not None
        return False


class KnowledgeIngestionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.transactions: list[RecordingTransaction] = []
        self.session = Mock()
        self.session.begin.side_effect = self._begin_transaction

        self.document_repository_class = patch(
            "app.services.knowledge_ingestion_service.KnowledgeDocumentRepository"
        ).start()
        self.chunk_repository_class = patch(
            "app.services.knowledge_ingestion_service.KnowledgeChunkRepository"
        ).start()
        self.chunk_text = patch(
            "app.services.knowledge_ingestion_service.chunk_text",
            return_value=["First chunk.", "Second chunk."],
        ).start()
        self.generate_embedding = patch(
            "app.services.knowledge_ingestion_service.generate_embedding",
            side_effect=[[0.1, 0.2], [0.3, 0.4]],
        ).start()
        self.addCleanup(patch.stopall)

        self.document_repository = self.document_repository_class.return_value
        self.document_repository.get_by_source.return_value = None
        self.document_repository.create.return_value = SimpleNamespace(id=41)
        self.chunk_repository = self.chunk_repository_class.return_value

    def _begin_transaction(self) -> RecordingTransaction:
        transaction = RecordingTransaction()
        self.transactions.append(transaction)
        return transaction

    def _ingest(self, **overrides: object) -> IngestionResult:
        values: dict[str, object] = {
            "source_type": "faq",
            "source_identifier": "faq-unique-1",
            "title": "Shipping FAQ",
            "content": "fresh content",
            "source_url": "https://example.test/shipping",
        }
        values.update(overrides)
        return ingest_document(self.session, **values)

    def test_ingests_new_document_with_hash_chunks_and_metadata(self) -> None:
        def generate_after_read_transaction(chunk: str) -> list[float]:
            self.assertTrue(self.transactions[-1].exited)
            return [0.1, 0.2] if chunk == "First chunk." else [0.3, 0.4]

        self.generate_embedding.side_effect = generate_after_read_transaction
        result = self._ingest()

        expected_hash = hashlib.sha256(b"fresh content").hexdigest()
        self.assertEqual(result, IngestionResult(41, 2, "created"))
        self.document_repository.create.assert_called_once_with(
            source_type="faq",
            source_identifier="faq-unique-1",
            title="Shipping FAQ",
            content_hash=expected_hash,
            source_url="https://example.test/shipping",
        )
        self.assertEqual(self.generate_embedding.call_args_list, [call("First chunk."), call("Second chunk.")])
        self.assertEqual(
            self.chunk_repository.create.call_args_list,
            [
                call(
                    document_id=41,
                    chunk_index=0,
                    content="First chunk.",
                    embedding=[0.1, 0.2],
                ),
                call(
                    document_id=41,
                    chunk_index=1,
                    content="Second chunk.",
                    embedding=[0.3, 0.4],
                ),
            ],
        )
        self.assertEqual(len(self.transactions), 2)
        self.assertTrue(all(transaction.exited for transaction in self.transactions))
        self.assertFalse(self.transactions[1].rolled_back)

    def test_unchanged_document_is_skipped_without_embeddings(self) -> None:
        content_hash = hashlib.sha256(b"fresh content").hexdigest()
        self.document_repository.get_by_source.return_value = SimpleNamespace(
            id=19, content_hash=content_hash
        )

        result = self._ingest()

        self.assertEqual(result, IngestionResult(19, 0, "unchanged"))
        self.chunk_text.assert_not_called()
        self.generate_embedding.assert_not_called()
        self.document_repository.create.assert_not_called()
        self.assertEqual(len(self.transactions), 1)

    def test_changed_existing_document_raises_documented_exception(self) -> None:
        self.document_repository.get_by_source.return_value = SimpleNamespace(
            id=19, content_hash="old-hash"
        )

        with self.assertRaisesRegex(DocumentContentChangedError, "different content"):
            self._ingest()

        self.generate_embedding.assert_not_called()
        self.document_repository.create.assert_not_called()

    def test_empty_content_is_rejected_before_database_or_embedding_work(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-whitespace"):
            self._ingest(content=" \n  ")

        self.session.begin.assert_not_called()
        self.chunk_text.assert_not_called()
        self.generate_embedding.assert_not_called()

    def test_embedding_failure_happens_before_any_write_transaction(self) -> None:
        self.generate_embedding.side_effect = [RuntimeError("embedding failed")]

        with self.assertRaisesRegex(RuntimeError, "embedding failed"):
            self._ingest()

        self.assertEqual(len(self.transactions), 1)
        self.assertTrue(self.transactions[0].exited)
        self.document_repository.create.assert_not_called()
        self.chunk_repository.create.assert_not_called()

    def test_database_write_failure_rolls_back_document_and_chunk_transaction(self) -> None:
        self.chunk_repository.create.side_effect = [
            None,
            SQLAlchemyError("database write failed"),
        ]

        with self.assertRaisesRegex(SQLAlchemyError, "database write failed"):
            self._ingest()

        self.assertEqual(len(self.transactions), 2)
        self.assertTrue(self.transactions[1].rolled_back)
        self.assertEqual(self.chunk_repository.create.call_count, 2)

    def test_write_transaction_recheck_skips_a_document_created_in_race(self) -> None:
        content_hash = hashlib.sha256(b"fresh content").hexdigest()
        self.document_repository.get_by_source.side_effect = [
            None,
            SimpleNamespace(id=52, content_hash=content_hash),
        ]

        result = self._ingest()

        self.assertEqual(result, IngestionResult(52, 0, "unchanged"))
        self.document_repository.create.assert_not_called()
        self.chunk_repository.create.assert_not_called()
        self.assertEqual(self.document_repository.get_by_source.call_count, 2)
        self.assertEqual(len(self.transactions), 2)

    def test_identity_unique_violation_with_same_content_returns_unchanged(self) -> None:
        content_hash = hashlib.sha256(b"fresh content").hexdigest()
        self.document_repository.create.side_effect = make_integrity_error(
            "uq_knowledge_documents_source_identity"
        )
        self.document_repository.get_by_source.side_effect = [
            None,
            None,
            SimpleNamespace(id=63, content_hash=content_hash),
        ]

        result = self._ingest()

        self.assertEqual(result, IngestionResult(63, 0, "unchanged"))
        self.assertEqual(self.document_repository.get_by_source.call_count, 3)
        self.assertTrue(self.transactions[1].rolled_back)

    def test_identity_unique_violation_with_changed_content_raises(self) -> None:
        self.document_repository.create.side_effect = make_integrity_error(
            "uq_knowledge_documents_source_identity"
        )
        self.document_repository.get_by_source.side_effect = [
            None,
            None,
            SimpleNamespace(id=64, content_hash="different-hash"),
        ]

        with self.assertRaisesRegex(DocumentContentChangedError, "different content"):
            self._ingest()

        self.assertEqual(self.document_repository.get_by_source.call_count, 3)
        self.assertTrue(self.transactions[1].rolled_back)

    def test_unrelated_integrity_error_is_reraised_without_recheck(self) -> None:
        error = make_integrity_error("uq_another_constraint")
        self.document_repository.create.side_effect = error

        with self.assertRaises(IntegrityError) as raised:
            self._ingest()

        self.assertIs(raised.exception, error)
        self.assertEqual(self.document_repository.get_by_source.call_count, 2)
        self.assertTrue(self.transactions[1].rolled_back)

    def test_identity_conflict_without_matching_document_reraises_original_error(self) -> None:
        error = make_integrity_error("uq_knowledge_documents_source_identity")
        self.document_repository.create.side_effect = error
        self.document_repository.get_by_source.side_effect = [None, None, None]

        with self.assertRaises(IntegrityError) as raised:
            self._ingest()

        self.assertIs(raised.exception, error)
        self.assertEqual(self.document_repository.get_by_source.call_count, 3)


if __name__ == "__main__":
    unittest.main()
