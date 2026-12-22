import unittest
from engine import *


class Tests(unittest.TestCase):
    def test_recovery(self):
        idx = Index(read("docs"))
        self.assertEqual(idx.search("replica crash recovery")[0][1], "recovery.md")

    def test_unknown(self):
        self.assertEqual(Index(read("docs")).search("zzzzzzzz"), [])

    def test_bilingual(self):
        self.assertEqual(Index(read("docs")).search("交易费用")[0][1], "fees.md")
