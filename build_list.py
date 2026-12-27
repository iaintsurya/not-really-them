"""Rebuilds docs/colleges.json from Wikidata (CC0), keeping the colleges already listed.

Run it, then run scan.py. Domains that no longer exist are left out.
"""
import collections
import json
import re
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scan import college_domain, lookup

LIST = Path(__file__).parent / "docs/colleges.json"
KINDS = ["Q38723", "Q3918", "Q189004"]  # higher education institution, university, college
# Free hosts and typing mistakes: none of these belong to one college.
NOT_COLLEGES = {
    "angelfire.com", "blogspot.com", "blogspot.in", "edu.org", "eu5.org", "facebook.com", "google.com", "hpage.com",
    "in.net", "org.com", "tripod.com", "webs.com", "weebly.com", "wix.com", "wordpress.com", "yahoo.com", "yolasite.com",
}


def wikidata(kind):
    query = f"""SELECT DISTINCT ?name ?url WHERE {{
        ?college wdt:P17 wd:Q668; wdt:P856 ?url; wdt:P31/wdt:P279* wd:{kind}; rdfs:label ?name.
        FILTER(lang(?name) = "en") }}"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": query, "format": "json"})
    request = urllib.request.Request(url, headers={"User-Agent": "not-really-them/1.0"})
    with urllib.request.urlopen(request, timeout=60) as response:
        rows = json.load(response)["results"]["bindings"]
    return [(row["name"]["value"], row["url"]["value"]) for row in rows]


def usable(domain):
    return (domain not in NOT_COLLEGES and not domain.startswith("www.")
            and not domain.endswith((".gov.in", ".nic.in", ".nic")))  # shared government portals


def exists(domain):
    try:
        return lookup(domain, "MX") is not None
    except LookupError:
        return True  # unsure, so keep it


def main():
    names = collections.defaultdict(list)
    for college in json.loads(LIST.read_text()):
        names[college["domain"]].append(college["name"])
    with ThreadPoolExecutor(2) as pool:
        rows = {row for kind in pool.map(wikidata, KINDS) for row in kind}
    for name, url in sorted(rows, key=lambda row: (len(row[0]), row)):
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        name = " ".join(name.split()).rstrip(" ,.")
        if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host) and name not in names[college_domain(host)]:
            names[college_domain(host)].append(name)
    domains = sorted(d for d in names if names[d] and usable(d))
    with ThreadPoolExecutor(80) as pool:
        alive = [d for d, found in zip(domains, pool.map(exists, domains)) if found]
    lines = [json.dumps({"name": n, "domain": d}, ensure_ascii=False) for d in alive for n in names[d]]
    LIST.write_text("[\n" + ",\n".join(lines) + "\n]\n")
    print(f"{len(lines)} colleges on {len(alive)} domains; dropped {len(domains) - len(alive)} dead domains")


if __name__ == "__main__":
    main()
