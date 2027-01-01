import http.client
import io
import json
import tempfile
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

    def test_subdomains_left_open(self):
        for records, expected in CASES["subdomainsOpen"]:
            with self.subTest(records=records):
                self.assertEqual(scan.subdomains_open(records), expected)
        results = [{"verdict": "reject", "email": True, "records": records} for records, _ in CASES["subdomainsOpen"]]
        self.assertEqual(scan.summarise(results)["subdomainsOpen"], 2)

    def test_college_domains(self):
        for host, expected in CASES["domains"]:
            self.assertEqual(scan.college_domain(host), expected)

    def test_only_colleges_are_added(self):
        for name in ["Patna Law College", "Tagore Mahavidhalaya, Tonk", "IIT Delhi", "Ahalia School of Engineering", "Malwa Business School"]:
            self.assertTrue(build_list.is_college(name), name)
        for name in ["Delhi Public School", "Gandhi Inter College", "Gramodaya Trust", "National Award", "St. Paul's Higher Secondary School"]:
            self.assertFalse(build_list.is_college(name), name)

    def test_every_listed_domain_is_usable(self):
        listed = {college["domain"] for college in json.loads(build_list.LIST.read_text())}
        self.assertEqual([d for d in sorted(listed) if not build_list.usable(d)], [])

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

    def scan_all(self, failures):
        """Scan ten made-up colleges, with this many failed lookups, in a folder that has an older summary."""
        with tempfile.TemporaryDirectory() as folder:
            docs = Path(folder) / "docs"
            docs.mkdir()
            (docs / "colleges.json").write_text(json.dumps([{"domain": f"{n}.ac.in"} for n in range(10)]))
            (docs / "summary.json").write_text("old")
            failed = [f"{n}.ac.in" for n in range(failures)]
            result = lambda d: {"domain": d, "email": None if d in failed else True, "verdict": "lookup failed" if d in failed else "reject"}
            with patch("scan.HERE", Path(folder)), patch("scan.check", side_effect=result), redirect_stdout(io.StringIO()):
                try:
                    scan.main([])
                except SystemExit as stop:
                    self.assertFalse((Path(folder) / "private").exists())
                    self.assertIn("nothing was saved", str(stop))
            return (docs / "summary.json").read_text()

    def test_scan_without_internet_keeps_the_last_results(self):
        self.assertEqual(self.scan_all(failures=10), "old")
        self.assertEqual(self.scan_all(failures=2), "old")

    def test_a_few_failed_lookups_still_save_the_scan(self):
        summary = json.loads(self.scan_all(failures=1))
        self.assertEqual((summary["all"]["protected"], summary["all"]["lookupFailed"]), (9, 1))


if __name__ == "__main__":
    unittest.main()
