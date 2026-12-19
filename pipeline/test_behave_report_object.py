"""A behave report written as an object (no front end) must not break the fix round (CM run 7, 19 Dec 2026)."""
import json
import sys
import unittest
from pathlib import Path
import tempfile

sys.path.insert(0, str(Path(__file__).parent))
import failure_groups  # noqa: E402


class BehaveReportObject(unittest.TestCase):
    def test_object_report_reads_as_no_features(self):
        self.assertEqual(failure_groups.behave_features('{"note": "no front end", "features": []}'), [])

    def test_list_report_is_kept(self):
        feats = [{"keyword": "Feature", "elements": []}]
        self.assertEqual(failure_groups.behave_features(json.dumps(feats)), feats)

    def test_empty_file(self):
        self.assertEqual(failure_groups.behave_features(""), [])

    def test_failures_skip_object_report(self):
        with tempfile.TemporaryDirectory() as d:
            ui = Path(d) / "ui.json"
            ui.write_text('{"note": "no front end", "features": []}')
            self.assertEqual(list(failure_groups.failures([ui])), [])


if __name__ == "__main__":
    unittest.main()
