"""Unit tests for the knowledge document deletion service."""

import unittest
from unittest.mock import Mock, patch

from sqlalchemy.exc import SQLAlchemyError

from app.services.knowledge_deletion_service import (
    DocumentDeletionResult,
    KnowledgeDocumentDeletionNotFoundError,
    delete_document,
)


class RecordingTransaction:
    """Minimal transaction context that records rollback behavior."""

    def __init__(self) -> None:
        self.exited = False
        self.rolled_back = False

    def __enter__(self) -> "RecordingTransaction":
        return self

    def __exit__(self, exception_type: object, exception: object, traceback: object) -> bool:
        self.exited = True
        self.rolled_back = exception_type is not None
        return False


class KnowledgeDeletionServiceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.transactions: list[RecordingTransaction] = []
        self.session = Mock()
        self.session.begin.side_effect = self._begin_transaction
        self.repository_class = patch(
            "app.services.knowledge_deletion_service.KnowledgeDocumentRepository"
        ).start()
        self.addCleanup(patch.stopall)
        self.repository = self.repository_class.return_value
        self.repository.delete.return_value = True

    def _begin_transaction(self) -> RecordingTransaction:
        transaction = RecordingTransaction()
        self.transactions.append(transaction)
        return transaction

    def test_successfully_deletes_document_and_returns_its_id(self) -> None:
        result = delete_document(self.session, 37)

        self.assertEqual(result, DocumentDeletionResult(document_id=37, status="deleted"))
        self.repository.delete.assert_called_once_with(37)
        self.assertEqual(len(self.transactions), 1)
        self.assertTrue(self.transactions[0].exited)
        self.assertFalse(self.transactions[0].rolled_back)

    def test_missing_document_raises_dedicated_exception(self) -> None:
        self.repository.delete.return_value = False

        with self.assertRaisesRegex(KnowledgeDocumentDeletionNotFoundError, "ID 37"):
            delete_document(self.session, 37)

        self.repository.delete.assert_called_once_with(37)
        self.assertTrue(self.transactions[0].rolled_back)

    def test_invalid_document_ids_are_rejected_before_database_access(self) -> None:
        for document_id in (True, False, 0, -1, 1.5, "37", None):
            with self.subTest(document_id=document_id):
                with self.assertRaises(ValueError):
                    delete_document(self.session, document_id)

        self.session.begin.assert_not_called()
        self.repository.delete.assert_not_called()

    def test_database_failure_rolls_back_transaction(self) -> None:
        self.repository.delete.side_effect = SQLAlchemyError("delete failed")

        with self.assertRaisesRegex(SQLAlchemyError, "delete failed"):
            delete_document(self.session, 37)

        self.repository.delete.assert_called_once_with(37)
        self.assertTrue(self.transactions[0].rolled_back)

    def test_service_does_not_manually_delete_chunks(self) -> None:
        result = delete_document(self.session, 37)

        self.assertEqual(result.document_id, 37)
        self.assertEqual(self.repository.delete.call_count, 1)
        # The service imports and calls only KnowledgeDocumentRepository;
        # PostgreSQL's configured foreign-key cascade removes the chunks.


if __name__ == "__main__":
    unittest.main()
