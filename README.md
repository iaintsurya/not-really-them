# Not Really Them

**Can a scammer send an email that pretends to be from your college?**

This project checks how well Indian colleges and universities are protected against fake emails sent in their name.

**[Check your college](https://iaintsurya.github.io/not-really-them/)**

![The page checking SRM University, AP](docs/screenshot.png)

## What I found

On 28 December 2026 I checked 2,771 college and university email domains reserved for education, such as `.ac.in` and `.edu.in`:

| | Domains | Share |
|---|---:|---:|
| Protected: fakes are blocked or sent to spam | 384 | 14% |
| Partly protected: test mode, or only some messages | 22 | 1% |
| **Not protected** | **2,365** | **85%** |

Of the 2,365 that aren't protected, 1,492 have no rule, 817 have a rule that does nothing, 54 have several rules that cancel each other out, and 2 have a rule written incorrectly.

Counting addresses like `.com` and `.org` too, 5,723 of 6,523 (88%) aren't protected. That number is less certain, because some of those addresses may have changed owners.

This repository doesn't list which colleges are unprotected. They should get a chance to fix it first.

## How it works

Anyone can type any sender address on an email. A domain can publish a public DNS record, called **DMARC**, that tells email apps what to do with the fakes:

| Record says | Email apps should | Result |
|---|---|---|
| `p=reject` | block fakes | Protected |
| `p=quarantine` | send fakes to spam | Protected |
| `p=none` | do nothing, only report | Not protected |
| no record, or more than one | ignore DMARC | Not protected |

This project only reads these public records. It never sends email or connects to a college's servers.

## Try it

You need Python 3. There is nothing to install.

```bash
git clone https://github.com/iaintsurya/not-really-them.git
cd not-really-them
python3 scan.py srmap.edu.in          # check one college
python3 scan.py                       # check all of them, in about 4 minutes
python3 -m http.server -d docs 8000   # open the web page at http://localhost:8000
```

The full scan saves named results in `private/`, which Git ignores. Only the totals go in `docs/summary.json`.

`python3 build_list.py` rebuilds the college list, in about 5 minutes.

Run the tests with `python3 -m unittest` and `node --test test_site.mjs`.

## Plan

- [x] Checker, tests and first scan
- [x] Web page that checks any college live
- [ ] Compare the college list with the official UGC list
- [ ] Find the right contact for each unprotected college and send a fix guide
- [ ] Scan again 60 days after the warnings and publish how many fixed it

## Limits

- The list has 10,528 colleges on 8,992 domains, from [Wikidata](https://www.wikidata.org) (CC0) and [university-domains-list](https://github.com/Hipo/university-domains-list) (MIT). India has many more colleges, and some entries may be wrong or out of date. Please open an issue if you spot one.
- The results only count domains that accept email. Some colleges share one domain, and 228 lookups failed and aren't counted.
- "Not protected" means there is no working rule. It doesn't mean a college was hacked, and email apps may still catch some fakes.
- One college's DNS servers give different answers, so it can move between "no rule" and "does nothing" from scan to scan. Both count as not protected.
- DMARC doesn't stop lookalike addresses, such as a Gmail account with a college's name.

**Please don't send fake emails to test a college.** The public record already answers the question.

## Licence

[MIT](LICENSE)
