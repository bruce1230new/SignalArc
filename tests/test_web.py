from __future__ import annotations

import unittest

from signalarc.demo.web import _page


class DemoPageTests(unittest.TestCase):
    def test_includes_visible_decision_process(self) -> None:
        page = _page()

        self.assertIn("How SignalArc reached this decision", page)
        self.assertIn("a.decision_process.map", page)
        self.assertIn("VALIDATING THE DECISION", page)


if __name__ == "__main__":
    unittest.main()
