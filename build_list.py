"""Rebuilds docs/colleges.json from Wikidata, ROR and swot, keeping the colleges already listed.

Run it, then run scan.py. Domains that no longer exist are left out.
"""
import collections
import http.client
import io
import json
import re
import tarfile
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scan import SECOND_LEVEL, college_domain, lookup

LIST = Path(__file__).parent / "docs/colleges.json"
KINDS = ["Q38723", "Q3918", "Q189004"]  # higher education institution, university, college
# Coaching brands, schools and unrecognised bodies found while checking the list by hand.
REJECTED = {
    "aesl.in", "backstagepass.co.in", "campusk.in", "global.org.in", "hsct.org.in", "ointunialtmed.net", "pacif-ics.com",
    "theabstractmath.com", "uwcmahindracollege.org",
}
# UGC's list of fake universities, February 2026: https://www.ugc.gov.in/universitydetails/Fakeuniversity
FAKE = {
    "adhyatmik vishwavidyalaya", "adr-centric juridical university", "all india institute of public & physical health sciences",
    "bhartiya shiksha parishad", "bible open university of india", "christ new testament deemed university",
    "commercial university ltd", "daksha university", "gandhi hindi vidyapith", "global human peace university",
    "indian institute of alternative medicine", "indian institute of science and engineering",
    "institute of alternative medicine and research", "institute of management and engineering",
    "international islamic university of prophetic medicine", "magic & art university", "mahamaya technical university",
    "mountain institute of management & technology", "national backward krushi vidyapeeth",
    "national institute of management solution", "netaji subhash chandra bose university", "raja arabic university",
    "rajeev gandhi institute of technology & management", "sarva bharatiya shiksha peeth",
    "sree bodhi academy of higher education", "st. john's university", "united nations university",
    "usha latchumanan college of education", "viswakarma open university for self-employment", "vocational university",
    "world peace of united nations university",
}
# Free hosts, shared platforms and typing mistakes: none of these belong to one college.
NOT_COLLEGES = {
    "8k.com", "aaaa.com", "angelfire.com", "bed.com", "blogspot.com", "blogspot.in", "cc.cc", "college.org", "comli.com",
    "degree.com", "digitaluniversity.ac", "edu.org", "education.com", "eu5.org", "facebook.com", "google.com", "hpage.co.in",
    "hpage.com", "hpage.in", "in.net", "in.org", "mp.gov", "my3gb.com", "myq-see.com", "na.com", "ori.co.in", "org.com",
    "page4.me", "synthasite.com", "technology.org", "tripod.com", "ueuo.com", "webnode.com", "webnode.in", "webs.com",
    "weebly.com", "wix.com", "wixsite.com", "wordpress.com", "yahoo.com", "yolasite.com",
}
# Wikidata gives these as an Indian college's website, but they belong to a company, society or school elsewhere.
OTHER_OWNERS = {
    "abmcollege.com", "adss.com", "gama.org", "in.com", "inc.com", "kps.com", "kspr.com", "mssm.org", "rbc.com",
    "siliconindia.com", "sts.org",
}


# Some sources mix in schools, trusts and awards, so there a name has to say it is higher education.
COLLEGE = re.compile(r"coll[ae]ge|universit|\binstit|polytechnic|m[ao]ha ?vid|vidyape+th|vishwa ?vid|higher education|business school"
                     r"|post ?graduate|(school|faculty|academy) of|\bcampus\b|\b(iit|iiit|nit|iim|aiims|iiser)\b", re.I)
SCHOOL = re.compile(r"\binter(mediate)? college|(public|high|secondary|primary|convent|model|international|matriculation|sainik) school(?! of)", re.I)


def get(url, tries=3):
    request = urllib.request.Request(url, headers={"User-Agent": "not-really-them/1.0"})
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except (OSError, http.client.HTTPException):
            if attempt == tries - 1:
                raise
            time.sleep(3)


def wikidata(match):
    query = f"""SELECT DISTINCT ?name ?url WHERE {{
        ?college wdt:P17 wd:Q668; wdt:P856 ?url; rdfs:label ?name. {match}
        FILTER(lang(?name) = "en") }}"""
    url = "https://query.wikidata.org/sparql?" + urllib.parse.urlencode({"query": query, "format": "json"})
    return [(row["name"]["value"], row["url"]["value"]) for row in json.loads(get(url))["results"]["bindings"]]


def ror():
    """Education organisations in India from the Research Organization Registry."""
    url = "https://api.ror.org/v2/organizations?filter=country.country_code:IN,types:education&page="
    pages = -(-json.loads(get(url + "1"))["number_of_results"] // 20)
    with ThreadPoolExecutor(4) as pool:
        found = [item for page in pool.map(lambda n: json.loads(get(url + str(n))), range(1, pages + 1)) for item in page["items"]]
    return [(next(n["value"] for n in item["names"] if "ror_display" in n["types"]), link["value"])
            for item in found for link in item["links"] if link["type"] == "website"]


def swot():
    """Indian domains from the list JetBrains uses to recognise student email. Each file is named after a domain."""
    rows = []
    with tarfile.open(fileobj=io.BytesIO(get("https://codeload.github.com/JetBrains/swot/tar.gz/refs/heads/master"))) as archive:
        for file in archive:
            path = file.name.partition("/lib/domains/in/")[2].removesuffix(".txt")
            domain = ".".join(reversed(["in", *path.split("/")]))
            if path and file.isfile() and college_domain(domain) == domain:
                name = archive.extractfile(file).read().decode("utf-8", "replace").strip().partition("\n")[0]
                rows.append((name, "https://" + domain))
    return rows


def is_college(name):
    return bool(COLLEGE.search(name)) and not SCHOOL.search(name) and len(name) <= 150


def is_fake(name):
    return re.split(r"[,(]", name.lower().replace("’", "'"))[0].strip(" .") in FAKE


def usable(domain):
    return (domain not in NOT_COLLEGES | OTHER_OWNERS | REJECTED and not domain.startswith("www.")
            and domain.split(".")[0] not in SECOND_LEVEL  # a bare ending such as edu.in
            and not re.search(r"\.(ac|edu)\.(?!in$)[a-z]{2}$", domain)  # Indian campuses of foreign universities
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
        rows = {row for found in pool.map(wikidata, [f"?college wdt:P31/wdt:P279* wd:{kind}." for kind in KINDS]) for row in found}
    other_kinds = wikidata('FILTER(REGEX(STR(?url), "[.](ac|edu)[.]in(/|:|$)"))')
    rows.update(row for row in [*other_kinds, *ror(), *swot()] if is_college(row[0]))
    for name, url in sorted(rows, key=lambda row: (len(row[0]), row)):
        host = (urllib.parse.urlsplit(url).hostname or "").lower()
        name = " ".join(name.split("#http")[0].split()).rstrip(" ,.")
        if re.fullmatch(r"[a-z0-9-]+(\.[a-z0-9-]+)+", host) and name not in names[college_domain(host)]:
            names[college_domain(host)].append(name)
    names = {domain: [n for n in found if not is_fake(n)] for domain, found in names.items()}
    domains = sorted(d for d in names if names[d] and usable(d))
    with ThreadPoolExecutor(80) as pool:
        alive = [d for d, found in zip(domains, pool.map(exists, domains)) if found]
    lines = [json.dumps({"name": n, "domain": d}, ensure_ascii=False) for d in alive for n in names[d]]
    LIST.write_text("[\n" + ",\n".join(lines) + "\n]\n")
    print(f"{len(lines)} colleges on {len(alive)} domains; dropped {len(domains) - len(alive)} dead domains")


if __name__ == "__main__":
    main()
