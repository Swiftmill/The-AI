import unittest

from core import algos


class TestAlgos(unittest.TestCase):
    def test_tokenize_removes_stopwords(self):
        tokens = algos.tokenize("The quick brown fox")
        self.assertEqual(tokens, ["quick", "brown", "fox"])

    def test_bm25_ranks_relevant_doc_higher(self):
        docs = [
            ("d1", algos.raw_term_counts(["python", "assistant", "local"]), 3),
            ("d2", algos.raw_term_counts(["tomate", "salade"]), 2),
        ]
        idf = algos.inverse_document_frequency([
            ["python", "assistant", "local"],
            ["tomate", "salade"],
        ])
        scores = algos.bm25_scores(["python", "assistant"], docs, idf)
        self.assertGreater(scores["d1"], scores["d2"])

    def test_textrank_extracts_key_sentence(self):
        text = (
            "Dexter est une IA locale. "
            "Elle apprend des conversations. "
            "Dexter aime les fichiers JSONL."
        )
        sentences = algos.sentence_split(text)
        summary = algos.textrank(sentences, top_n=2)
        self.assertEqual(len(summary), 2)
        joined = " ".join(summary)
        self.assertIn("Dexter", joined)


if __name__ == "__main__":
    unittest.main()
