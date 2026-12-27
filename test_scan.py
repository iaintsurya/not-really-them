import json
import unittest
from pathlib import Path
from unittest.mock import patch

import scan

CASES = json.loads((Path(__file__).parent / "cases.json").read_text())


class ScanTest(unittest.TestCase):
    def test_verdicts(self):
        for records, expected in CASES["verdicts"]:
            with self.subTest(records=records):
                self.assertEqual(scan.verdict(records), expected)

    def test_college_domains(self):
        for host, expected in CASES["domains"]:
            self.assertEqual(scan.college_domain(host), expected)

    def test_failed_lookup_is_not_called_unprotected(self):
        with patch("scan.lookup", side_effect=LookupError):
            self.assertEqual(scan.check("a.in")["verdict"], "lookup failed")

    def test_summary_counts_only_domains_with_email(self):
        rows = [("reject", True), ("partial", True), ("missing", True), ("missing", False), ("lookup failed", None)]
        summary = scan.summarise([{"verdict": v, "email": e} for v, e in rows])
        self.assertEqual([summary[k] for k in ("colleges", "protected", "partial", "unprotected", "lookupFailed")],
                         [3, 1, 1, 1, 1])


if __name__ == "__main__":
    unittest.main()
