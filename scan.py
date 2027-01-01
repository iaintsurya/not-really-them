"""Finds out whether scammers can fake email from Indian colleges and universities.

python3 scan.py college.ac.in   check one or more colleges
python3 scan.py                 check every college in docs/colleges.json
"""
import collections
import datetime
import http.client
import json
import re
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
RESOLVERS = ["https://dns.google/resolve", "https://cloudflare-dns.com/dns-query"]
RECORD_TYPES = {"MX": 15, "TXT": 16}
SECOND_LEVEL = {"ac", "co", "com", "edu", "ernet", "firm", "gen", "gov", "ind", "info", "net", "nic", "org", "res"}
# Only educational institutions can register these, so they are very unlikely to have changed hands.
RESERVED = (".ac.in", ".edu.in", ".res.in", ".ernet.in", ".edu")
PROTECTED = {"reject", "quarantine"}
UNPROTECTED = {"none", "missing", "conflict", "broken"}
MAX_FAILED = 0.1  # a normal scan fails on about 2% of domains


def college_domain(host):
    """cs.iitb.ac.in -> iitb.ac.in, because that is where a college sets its rule."""
    parts = host.lower().split(".")
    keep = 3 if len(parts) > 2 and len(parts[-1]) == 2 and parts[-2] in SECOND_LEVEL else 2
    return ".".join(parts[-keep:])


def lookup(name, kind):
    """Return the DNS records for a name, or None if the name does not exist."""
    query = urllib.parse.urlencode({"name": name, "type": kind})
    for resolver in RESOLVERS * 2:
        request = urllib.request.Request(f"{resolver}?{query}", headers={"Accept": "application/dns-json"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                reply = json.load(response)
        except (OSError, ValueError, http.client.HTTPException):
            continue
        if reply["Status"] == 3:
            return None
        if reply["Status"] == 0:
            answers = [a["data"] for a in reply.get("Answer", []) if a["type"] == RECORD_TYPES[kind]]
            return [a.replace('" "', "").strip('"') for a in answers]
    raise LookupError(f"could not look up {name}")


def dmarc_rules(records):
    return [r for r in records if re.match(r"[vV]\s*=\s*DMARC1\s*(;|$)", r)]  # RFC 9989: the value is case sensitive


def read_tags(rule):
    tags = {}
    for part in rule.split(";"):
        key, _, value = part.partition("=")
        tags[key.strip().lower()] = value.strip().lower()
    return tags


def verdict(records):
    """Turn the TXT records found at _dmarc.<domain> into one word."""
    rules = dmarc_rules(records)
    if not rules:
        return "missing"
    if len(rules) > 1:
        return "conflict"  # email apps ignore DMARC completely when there are two rules
    tags = read_tags(rules[0])
    policy = tags.get("p")
    if policy not in ("none", "quarantine", "reject"):
        return "broken"
    percent = tags.get("pct", "100")
    limited = tags.get("t") == "y" or (percent.isdecimal() and int(percent) < 100)
    return "partial" if limited and policy != "none" else policy


def subdomains_open(records):
    """True if a protected domain's rule takes no action on fakes from its subdomains, such as mail.college.ac.in."""
    return verdict(records) in PROTECTED and read_tags(dmarc_rules(records)[0]).get("sp") == "none"


def check(domain):
    try:
        mail = lookup(domain, "MX")
        if mail is None:
            return {"domain": domain, "email": False, "verdict": "no such domain"}
        if all(m.endswith(" .") for m in mail):  # no mail server, or "0 ." which refuses all email
            return {"domain": domain, "email": False, "verdict": "no email"}
        rule = lookup("_dmarc." + domain, "TXT") or []
    except LookupError:
        return {"domain": domain, "email": None, "verdict": "lookup failed"}
    return {"domain": domain, "email": True, "verdict": verdict(rule), "records": rule}


def summarise(results):
    counts = collections.Counter(r["verdict"] for r in results if r["email"])
    return {
        "colleges": sum(counts.values()),
        "protected": sum(counts[v] for v in PROTECTED),
        "subdomainsOpen": sum(subdomains_open(r.get("records", [])) for r in results),  # already counted as protected
        "partial": counts["partial"],
        "unprotected": sum(counts[v] for v in UNPROTECTED),
        "reasons": {v: counts[v] for v in sorted(UNPROTECTED)},
        "lookupFailed": sum(r["email"] is None for r in results),
    }


def main(domains):
    if domains:
        hosts = [urllib.parse.urlsplit(d if "://" in d else "//" + d).hostname or d for d in domains]  # links work too
        for result in map(check, map(college_domain, hosts)):
            note = " (but not its subdomains)" if subdomains_open(result.get("records", [])) else ""
            print(result["domain"], "->", result["verdict"] + note)
        return
    colleges = json.loads((HERE / "docs/colleges.json").read_text())
    with ThreadPoolExecutor(80) as pool:
        results = list(pool.map(check, sorted({c["domain"] for c in colleges})))
    failed = sum(r["email"] is None for r in results)
    if failed > len(results) * MAX_FAILED:  # usually no internet; writing this would wipe the last good scan
        sys.exit(f"{failed} of {len(results)} lookups failed, so nothing was saved. Check your connection and try again.")
    today = datetime.date.today().isoformat()
    private = HERE / "private"
    private.mkdir(exist_ok=True)
    (private / f"results-{today}.json").write_text(json.dumps(results, indent=1))
    summary = {
        "date": today,
        "reserved": summarise([r for r in results if r["domain"].endswith(RESERVED)]),
        "all": summarise(results),
    }
    (HERE / "docs/summary.json").write_text(json.dumps(summary, indent=1) + "\n")
    print(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
