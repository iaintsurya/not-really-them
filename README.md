# Not Really Them

[![Tests](https://github.com/iaintsurya/not-really-them/actions/workflows/test.yml/badge.svg)](https://github.com/iaintsurya/not-really-them/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Can someone fake an email from your college?** Not Really Them checks whether Indian colleges and universities tell email apps to stop messages that falsely use their address.

**[Check a college](https://iaintsurya.github.io/not-really-them/)**

![The Not Really Them home page, with a search box and the latest totals](docs/screenshot.png)

## Findings

**85% of the college email domains checked aren't protected.** The scan on 28 December 2026 covered 3,590 domains reserved for education, such as `.ac.in` and `.edu.in`.

| Result | Domains | Share |
|---|---:|---:|
| Not protected | 3,069 | 85% |
| Partly protected | 22 | 1% |
| Protected | 499 | 14% |

**Protected covers the main address, not always its subdomains.** Of the 499 protected domains, 46 (9%) have `sp=none`, which tells email apps to do nothing about fakes from subdomains, such as `mail.college.ac.in`, unless a subdomain has its own record. Counting other domains too, it's 81 of 896.

| Why a domain isn't protected | Domains |
|---|---:|
| It has no DMARC record | 1,957 |
| Its policy is `none`, which takes no action | 1,039 |
| It has more than one record, so all are ignored | 69 |
| Its record is invalid | 4 |

Counting other domains too, such as `.com` and `.org`, 6,644 of 7,578 (88%) aren't protected. That figure is less certain, because some of those domains may have changed owners.

These totals leave out domains later removed from the list because they don't belong to a college.

This repository publishes totals only. It doesn't name the unprotected colleges.

## How it works

Email lets a sender put any address in the "From" line. A domain owner can publish a DNS record, called [DMARC](https://www.rfc-editor.org/rfc/rfc9989.html), that tells email apps what to do with messages that fail the check.

| DMARC record | What email apps are told | Result |
|---|---|---|
| `p=reject` | Block the message | Protected |
| `p=quarantine` | Send it to spam | Protected |
| `p=reject` or `p=quarantine`, in test mode or below 100% | Act on only some messages, or none | Partly protected |
| `p=reject` or `p=quarantine`, with `sp=none` | Act on the main address, but not on its subdomains | Protected, with a warning about subdomains |
| `p=none` | Take no action | Not protected |
| Missing, invalid or more than one | Nothing usable | Not protected |

The checker only reads public DNS records. It never sends email or connects to a college's servers. The website runs in your browser and has no backend: each lookup goes straight to [Google Public DNS](https://developers.google.com/speed/public-dns).

## Usage

You need Python 3.9 or later. There are no packages to install.

```bash
git clone https://github.com/iaintsurya/not-really-them.git
cd not-really-them
python3 scan.py college.ac.in
```

Replace `college.ac.in` with a college's website. You can check several at once.

| Command | What it does | Time |
|---|---|---|
| `python3 scan.py` | Scans the whole list and updates the totals | About 9 minutes |
| `python3 build_list.py` | Rebuilds the college list from its sources | About 9 minutes |
| `python3 check_list.py` | Compares the list with official records | Under a minute |
| `python3 -m http.server -d docs 8000` | Serves the website at `http://localhost:8000` | |

A full scan saves results for each domain in `private/`, which Git ignores. Only the totals are written to `docs/summary.json`.

## Project structure

| Path | Purpose |
|---|---|
| `scan.py` | Looks up DMARC records and writes the totals |
| `build_list.py` | Builds the college list |
| `check_list.py` | Compares college names with official records |
| `docs/` | The website, in plain HTML, CSS and JavaScript |
| `cases.json` | Test cases shared by the Python and JavaScript checkers |

Run the tests with Python and Node.js:

```bash
python3 -m unittest
node --test test_site.mjs
```

## Data

The list has 12,546 colleges on 10,141 domains, drawn from [Wikidata](https://www.wikidata.org), [ROR](https://ror.org), [swot](https://github.com/JetBrains/swot) and [university-domains-list](https://github.com/Hipo/university-domains-list).

For 8,103 domains (80%), a college's name matches one in the [UGC college list](https://www.ugc.gov.in/colleges) or a [copy of the AISHE directory](https://github.com/BrahmjotSingh0/aishe-institutions-list). Institutions on [UGC's list of fake universities](https://www.ugc.gov.in/universitydetails/Fakeuniversity) are left out.

## Limitations

- **Not protected doesn't mean hacked.** Email apps may still catch some fakes on their own.
- **Protected may not cover subdomains.** The checker looks at a college's main domain only. It warns about `sp=none`, but doesn't look for records on each subdomain.
- **Protected doesn't cover lookalikes,** such as a similar domain or a Gmail account with a college's name.
- **The list is incomplete.** India has many more colleges, and some entries may be out of date or wrong. Many websites come from Wikidata, which took them from the government's AISHE survey. The comparison with official records covers names, not websites.
- **The totals cover only domains set up to receive email.** Another 238 lookups failed and aren't counted.

## Contributing

To correct a college's name or website, or report a bug, [open an issue](https://github.com/iaintsurya/not-really-them/issues). Please don't send fake emails to test a college.

## License

The code is available under the [MIT License](LICENSE). The website uses [Anek Latin](https://github.com/EkType/Anek) under the [SIL Open Font License](docs/fonts/OFL.txt). Wikidata and ROR data is CC0, and swot and university-domains-list are MIT licensed.
