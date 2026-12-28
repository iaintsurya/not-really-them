"""Counts how many domains in docs/colleges.json have a college name that official records also list.

Compares names only, so a match does not prove that the website is right.
"""
import collections
import html
import json
import re
import unicodedata

from build_list import LIST, get

UGC = "https://www.ugc.gov.in/colleges"
AISHE = "https://raw.githubusercontent.com/BrahmjotSingh0/aishe-institutions-list/main/data/institutions.json"


def simplify(name):
    name = unicodedata.normalize("NFKD", html.unescape(name)).lower().replace("&", " and ")
    name = re.sub(r"\(.*?\)|['’]", "", name)
    name = re.sub(r"(?<=\b[a-z])[. ]+(?=[a-z]\b)", "", name)  # "k. j. somaiya" -> "kj somaiya"
    name = re.sub(r"\bgovt\b", "government", name)
    name = re.sub(r"\bmaha ?vi[dh]+[yh]*al\w*", "mahavidyalaya", name)
    return " ".join(w for w in re.findall(r"[a-z0-9]+", name) if w not in ("the", "autonomous"))


def keys(name):
    """The name with and without its town, skipping names too general to mean one college."""
    found = {simplify(name), simplify(name.split(",")[0])}
    return {k for k in found if len(k) > 6 and not re.fullmatch(r"(government|college|university|institute|polytechnic)( \w+)?", k)}


def main():
    rows = re.findall(r"<tr.*?</tr>", get(UGC).decode("utf-8", "replace"), re.S)
    cells = [re.findall(r"<td[^>]*>(.*?)</td>", row, re.S) for row in rows]
    names = {re.sub("<.*?>", "", cell) for row in cells for cell in row[1:3]}  # the college and its university
    names.update(college["name"] for college in json.loads(get(AISHE)))
    official = {key for name in names for key in keys(name)}
    matched = collections.defaultdict(bool)
    for college in json.loads(LIST.read_text()):
        matched[college["domain"]] |= not keys(college["name"]).isdisjoint(official)
    print(f"{sum(matched.values())} of {len(matched)} domains match one of {len(names)} official names")


if __name__ == "__main__":
    main()
