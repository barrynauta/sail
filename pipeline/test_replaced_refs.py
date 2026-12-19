"""replaced_refs: code citing a replaced decision is found (CM run 7 F5, 19 Dec 2026)."""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import replaced_refs  # noqa: E402

DEC = [{"id": "D28", "status": "replaced", "replaced_by": "D60"}, {"id": "D60", "status": "approved"},
       {"id": "D2", "status": "approved"}]


class ReplacedRefs(unittest.TestCase):
    def tree(self, files):
        d = tempfile.mkdtemp()
        for name, text in files.items():
            p = Path(d) / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        return d

    def test_finds_a_citation_of_a_replaced_decision(self):
        d = self.tree({"src/GateFilter.java": "// order of D28: 415 before 403\nclass X {}\n"})
        hits = replaced_refs.find(DEC, d)
        self.assertEqual([(h[0], h[1], h[2], h[3]) for h in hits], [("src/GateFilter.java", 1, "D28", "D60")])
        self.assertIn("Replaced decisions cited in the build: 1", replaced_refs.to_md(hits))

    def test_ignores_live_decisions_lookalikes_and_correct_mentions(self):
        d = self.tree({"a.java": "// D60 order; D280 is not D28x\n",
                       "b.md": "D28 was replaced by D60\n",
                       "target/c.java": "// D28\n"})
        self.assertEqual(replaced_refs.find(DEC, d), [])

    def test_nothing_replaced(self):
        self.assertEqual(replaced_refs.find([{"id": "D1", "status": "approved"}], self.tree({"a.py": "# D1\n"})), [])


if __name__ == "__main__":
    unittest.main()
