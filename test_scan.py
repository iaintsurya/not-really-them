import http.client
import io
import json
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import build_list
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

    def test_only_colleges_are_added(self):
        for name in ["Patna Law College", "Tagore Mahavidhalaya, Tonk", "IIT Delhi", "Ahalia School of Engineering", "Malwa Business School"]:
            self.assertTrue(build_list.is_college(name), name)
        for name in ["Delhi Public School", "Gandhi Inter College", "Gramodaya Trust", "National Award", "St. Paul's Higher Secondary School"]:
            self.assertFalse(build_list.is_college(name), name)

    def test_fake_universities_are_left_out(self):
        for name in ["Usha Latchumanan College of Education", "St. John’s University, Kerala", "Daksha University (Vocational)"]:
            self.assertTrue(build_list.is_fake(name), name)
        self.assertFalse(build_list.is_fake("ITM Vocational University"))

    def test_links_and_subdomains_are_accepted(self):
        with patch("scan.check", side_effect=lambda d: {"domain": d, "verdict": "reject"}), redirect_stdout(io.StringIO()) as out:
            scan.main(["https://www.iitb.ac.in/about", "www.iitb.ac.in", "iitb.ac.in"])
        self.assertEqual(out.getvalue(), "iitb.ac.in -> reject\n" * 3)

    def test_cut_off_reply_does_not_stop_the_scan(self):
        with patch("urllib.request.urlopen", side_effect=http.client.IncompleteRead(b"")):
            self.assertEqual(scan.check("a.in")["verdict"], "lookup failed")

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
