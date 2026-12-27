# Mohar (मोहर)

**Can a scammer send an email that pretends to be from your college?**

A *mohar* is the seal that shows a letter is genuine. This project checks whether Indian universities have one for their email.

![Mohar checking SRM University, AP](docs/screenshot.png)

## What I found

On 28 December 2026 I checked 357 Indian universities that use email on their own domain:

| | Universities | Share |
|---|---:|---:|
| Protected: fakes are blocked or sent to spam | 107 | 30% |
| Partly protected: test mode, or only some messages | 6 | 2% |
| **Not protected** | **244** | **68%** |

Of the 244 that aren't protected, 164 have no rule, 69 have a rule that does nothing, 10 have several rules that cancel each other out, and 1 has a rule written incorrectly.

This repository doesn't list which colleges are unprotected. They should get a chance to fix it first.

## How it works

Anyone can type any sender address on an email. A domain can publish a public DNS record, called **DMARC**, that tells email apps what to do with the fakes:

| Record says | Email apps should | Result |
|---|---|---|
| `p=reject` | block fakes | Protected |
| `p=quarantine` | send fakes to spam | Protected |
| `p=none` | do nothing, only report | Not protected |
| no record, or more than one | ignore DMARC | Not protected |

Mohar only reads these public records. It never sends email or connects to a college's servers.

## Try it

You need Python 3. There is nothing to install.

```bash
git clone https://github.com/iaintsurya/mohar.git
cd mohar
python3 scan.py srmap.edu.in          # check one college
python3 scan.py                       # check all of them, in under a minute
python3 -m http.server -d docs 8000   # open the web page at http://localhost:8000
```

The full scan saves named results in `private/`, which Git ignores. Only the totals go in `docs/summary.json`.

Run the tests with `python3 -m unittest` and `node --test test_site.mjs`.

## Plan

- [x] Checker, tests and first scan
- [x] Web page that checks any college live
- [ ] Compare the college list with the official UGC list
- [ ] Find the right contact for each unprotected college and send a fix guide
- [ ] Scan again 60 days after the warnings and publish how many fixed it

## Limits

- The list has 427 domains from the community-made [university-domains-list](https://github.com/Hipo/university-domains-list) (MIT). It isn't complete, and some entries may be wrong or out of date. Please open an issue if you spot one.
- "Not protected" means there is no working rule. It doesn't mean a college was hacked, and email apps may still catch some fakes.
- One college's DNS servers give different answers, so it can move between "no rule" and "does nothing" from scan to scan. Both count as not protected.
- DMARC doesn't stop lookalike addresses, such as a Gmail account with a college's name.

**Please don't send fake emails to test a college.** The public record already answers the question.

## Licence

[MIT](LICENSE)
