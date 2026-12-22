import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from fastapi.testclient import TestClient
from workspace import Workspace
from audit import audit
from evidence import screen, citations_valid
import api


class EvidenceTests(unittest.TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.enterContext(patch("api.db", return_value=Workspace(Path(folder)/"test.db")))
        self.client = self.enterContext(TestClient(api.app))

    def ask(self, **kwargs):
        return self.client.post("/api/search", json=dict(
            question="majority quorum", method="bm25", rag=True, **kwargs))

    def test_threshold_and_tokenization(self):
        hit = [1, "one", 1, 0, "majority"]
        result = screen("Majority majority quorum", [hit], .5)
        self.assertEqual(result["support"][0]["missing"], ["quorum"])
        self.assertEqual(screen("majority quorum", [hit], .51)["excluded"], 1)
        self.assertEqual(self.ask(minimum=1.01).status_code, 422)

    def test_missing_source_blocks_generation(self):
        with patch("api.generate") as generate:
            result = self.ask(sources=["quorum.md","fees.md"], minimum=1).json()
            generate.assert_not_called()
        self.assertEqual(result["hits"][0][1], "quorum.md")
        self.assertIn("warning", result)

    def test_citation_numbers(self):
        for text in ("none", "[0]", "[1] [2]", "[1,2]", "[abc]"):
            self.assertFalse(citations_valid(text, 1))
        with patch("api.generate", return_value="See [1]"):
            self.assertEqual(self.ask().json()["answer"], "See [1]")
        with patch("api.generate", return_value="See [99]"):
            result = self.ask().json()
            self.assertNotIn("answer", result)
            self.assertIn("warning", result)

    def test_audit(self):
        rows = audit("bm25")
        self.assertEqual([r["rejected"] for r in rows], [1,1,6,15,16])
        self.assertEqual([r["correct"] for r in rows], [12,12,11,9,6])
