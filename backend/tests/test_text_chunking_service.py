"""Unit tests for website text chunking."""

import unittest

from app.services.text_chunking_service import chunk_text


class TextChunkingServiceTests(unittest.TestCase):
    def test_normal_short_content_returns_one_chunk(self) -> None:
        content = "A short paragraph about our services."
        self.assertEqual(chunk_text(content), [content])

    def test_multiple_paragraphs_keep_paragraph_content_and_order(self) -> None:
        first = "First paragraph is short."
        second = "Second paragraph is short."

        chunks = chunk_text(f"{first}\n\n{second}", chunk_size=30, overlap=5)

        self.assertEqual(chunks[0], first)
        self.assertIn(second, chunks[1])
        ordered_text = " ".join(chunks)
        self.assertLess(ordered_text.find(first), ordered_text.find(second))

    def test_long_paragraph_is_split_into_chunks_near_target(self) -> None:
        content = "one two three four five six seven eight nine ten eleven twelve"

        chunks = chunk_text(content, chunk_size=20, overlap=4)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 20 for chunk in chunks))
        self.assertTrue(all(chunk.strip() for chunk in chunks))

    def test_long_paragraph_prefers_sentence_boundaries(self) -> None:
        content = "Alpha one. Beta two. Gamma three."

        chunks = chunk_text(content, chunk_size=26, overlap=4)

        self.assertEqual(chunks[0], "Alpha one. Beta two.")
        self.assertTrue(chunks[1].endswith("Gamma three."))

    def test_consecutive_chunks_share_approximately_requested_overlap(self) -> None:
        content = "alpha beta gamma delta epsilon zeta eta theta iota kappa lambda"

        chunks = chunk_text(content, chunk_size=24, overlap=9)

        self.assertGreaterEqual(len(chunks), 2)
        self.assertTrue(chunks[1].startswith("delta epsilon"))
        self.assertLessEqual(len(chunks[1]), 24)

    def test_sentence_longer_than_target_splits_at_word_boundaries(self) -> None:
        content = "This sentence is intentionally much longer than the small target size."

        chunks = chunk_text(content, chunk_size=20, overlap=5)

        self.assertGreater(len(chunks), 1)
        self.assertTrue(all(len(chunk) <= 20 for chunk in chunks))
        self.assertTrue(all(word in " ".join(chunks) for word in content.split()))

    def test_empty_and_whitespace_only_content_return_no_chunks(self) -> None:
        self.assertEqual(chunk_text(""), [])
        self.assertEqual(chunk_text(" \n\t  "), [])

    def test_rejects_invalid_chunk_size_and_overlap(self) -> None:
        invalid_settings = (
            {"chunk_size": 0, "overlap": 0},
            {"chunk_size": -1, "overlap": 0},
            {"chunk_size": 20, "overlap": 20},
            {"chunk_size": 20, "overlap": 21},
            {"chunk_size": 20, "overlap": -1},
        )
        for settings in invalid_settings:
            with self.subTest(settings=settings):
                with self.assertRaises(ValueError):
                    chunk_text("some content", **settings)

    def test_word_boundaries_are_preserved(self) -> None:
        words = ["amber", "birch", "copper", "dahlia", "ember", "flint"]
        chunks = chunk_text(" ".join(words), chunk_size=12, overlap=3)
        allowed_words = set(words)

        for chunk in chunks:
            self.assertTrue(set(chunk.split()).issubset(allowed_words))

    def test_exact_duplicate_chunks_are_removed(self) -> None:
        chunks = chunk_text("alpha beta\n\nalpha beta", chunk_size=10, overlap=0)
        self.assertEqual(chunks, ["alpha beta"])


if __name__ == "__main__":
    unittest.main()
