"""extract_inventory: a lone lowercase "then" or "when" inside a Given is prose, a whole inline
scenario is still split, and Traces to / Needs lines are kept (Quadrant 12b, 21 Dec 2026)."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import extract_inventory as ei  # noqa: E402


class InlineSplit(unittest.TestCase):
    def test_lone_then_stays_prose(self):
        line = "**Given** the Stint stand-in does not answer within 3 seconds and its status then shows no timer"
        self.assertEqual(ei.split_inline(line), [line])

    def test_lone_when_stays_prose(self):
        line = "**Given** a board that was hidden when the day started"
        self.assertEqual(ei.split_inline(line), [line])

    def test_then_before_when_stays_prose(self):
        line = "**Given** the timer then pauses when the lid closes"
        self.assertEqual(ei.split_inline(line), [line])

    def test_whole_inline_scenario_splits(self):
        out = ei.split_inline("Given a task, when Barry ticks it, then it is done")
        self.assertEqual(out, ["**Given** a task", "**When** Barry ticks it", "**Then** it is done"])


class TraceLines(unittest.TestCase):
    def test_trace_line_pattern(self):
        self.assertTrue(ei.TRACE_LINE.match("Traces to: FOC-R63, D47  "))
        self.assertTrue(ei.TRACE_LINE.match("Needs: US-04"))
        self.assertFalse(ei.TRACE_LINE.match("**Given** a task"))


if __name__ == "__main__":
    unittest.main()
