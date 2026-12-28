# Not Really Them

[![Tests](https://github.com/iaintsurya/not-really-them/actions/workflows/test.yml/badge.svg)](https://github.com/iaintsurya/not-really-them/actions/workflows/test.yml)

**Can someone fake an email from your college?** Type its name and find out: **[iaintsurya.github.io/not-really-them](https://iaintsurya.github.io/not-really-them/)**

![The Not Really Them home page, with a search box and the latest totals](docs/screenshot.png)

## Results

Checked on 28 December 2026: 2,771 Indian college and university email domains reserved for education, such as `.ac.in` and `.edu.in`.

| | Domains | Share |
|---|---:|---:|
| **Not protected** | **2,365** | **85%** |
| Partly protected: test mode, or only some messages | 22 | 1% |
| Protected: fakes are blocked or sent to spam | 384 | 14% |

| Why a domain isn't protected | Domains |
|---|---:|
| It has no rule | 1,492 |
| Its rule does nothing | 817 |
| It has several rules, so all are ignored | 54 |
| Its rule is written incorrectly | 2 |

Counting `.com` and `.org` too, 5,723 of 6,523 (88%) aren't protected. That figure is less certain, because some of those domains may have changed owners.

Unprotected colleges aren't named here, so they have a chance to fix it first.

## How it works

Anyone can type any sender address on an email. A domain can publish a public DNS record, called DMARC, that tells email apps what to do with the fakes.

| Record | What email apps are told | Result |
|---|---|---|
| `p=reject` | Block fakes | Protected |
| `p=quarantine` | Send fakes to spam | Protected |
| `p=none` | Do nothing, only report | Not protected |
| None, or more than one | Nothing | Not protected |

A `p=reject` or `p=quarantine` rule in test mode, or covering only some messages, counts as partly protected.

The project only reads public DNS records. It never sends email or connects to a college's servers.

## Run it yourself

You need Python 3. There is nothing to install.

```bash
git clone https://github.com/iaintsurya/not-really-them.git
cd not-really-them
python3 scan.py college.ac.in         # check one domain (replace with a real one)
python3 scan.py                       # check the whole list, in about 4 minutes
python3 build_list.py                 # rebuild the list, in about 5 minutes
python3 -m http.server -d docs 8000   # open the site at http://localhost:8000
```

A full scan saves named results in `private/`, which Git ignores. Only the totals go in `docs/summary.json`.

To run the tests, you also need Node.js:

```bash
python3 -m unittest
node --test test_site.mjs
```

| File | What it does |
|---|---|
| `scan.py` | Checks domains and writes the totals |
| `build_list.py` | Builds the college list |
| `cases.json` | Test cases shared by the Python and JavaScript checkers |
| `docs/` | The website, in plain HTML, CSS and JavaScript |

## Limits

- **Not protected doesn't mean hacked.** Email apps may still catch some fakes.
- **Protected doesn't stop lookalikes,** such as a Gmail account with a college's name.
- **The list isn't complete.** It has 10,528 colleges on 8,992 domains and hasn't been checked against the official UGC list. Some entries may be wrong or out of date.
- **The totals leave some domains out.** They cover only domains that accept email, and 228 lookups failed. Some colleges share a domain.

Found a mistake? [Open an issue](https://github.com/iaintsurya/not-really-them/issues). Please don't send fake emails to test a college.

## Next

- [ ] Compare the list with the official UGC list
- [ ] Send unprotected colleges a guide to fixing it
- [ ] Scan again 60 days later and publish how many did

## Credits

- College data: [Wikidata](https://www.wikidata.org) (CC0) and [university-domains-list](https://github.com/Hipo/university-domains-list) (MIT)
- Font: [Anek](https://github.com/EkType/Anek) ([SIL Open Font License](docs/fonts/OFL.txt))
- Code: [MIT](LICENSE)
