# UNICEF LISTING PORTAL CHANGE — 2026-11-16

## Symptom
`run_unicef.py` printed, on a live portal:

```
PHASE A — Listing pages
  Page 1: 0 jobs found, stopping
  Total scanned: 0, ICT-title candidates: 0
  Jobs scanned (new): 0 ... No problems.
DONE: 0 saved, total: 145
```

A live UNICEF WCARO vacancy (**596975 Data and AI Governance Consultant, Dakar, remote with travel**, closing 20 Nov 2026) was on listing page 2 and was **invisible** to the scan, while the orchestrator recorded `unicef: OK — DONE: 0 saved`.

**Rule: `Page 1: 0 jobs found` is a portal change, never a quiet market.** If the listing parser returns 0 on page 1, stop and compare against the portal's own census before accepting the result.

## Root cause
UNICEF moved the career site:

| Before | After |
|---|---|
| `https://jobs.unicef.org/en-us/listing/?page=N` (307-redirects now) | `https://jobs.unicef.org/jobs/search?page=N` |
| `<h4><a href="/en-us/job/<id>/<slug>">` | `<h3 class="card-title job-search-results-card-title"><a href="https://jobs.unicef.org/jobs/<slug>">` |
| job id in the URL | job id only on the detail page |

Raw HTTP fetches of `/jobs/search` frequently answer **202 with a 0-byte body** (AWS WAF). `StealthyFetcher` gets 200 — keep the browser fetcher.

## Fix (applied to WORKDIR `scripts/run_unicef.py`)

1. **Listing URL** → `https://jobs.unicef.org/jobs/search?page={pn}`.
2. **Parser** → match the `job-search-results-card-title` `<h3>` anchor; title text is `html.unescape`d and whitespace-collapsed; skip `jobs/search` links.
3. **Job number → detail page.** After the fetch, take a standalone 5–7 digit line from the first ~25 lines of `document` text. **Never take the slug's trailing number as the job id** — `...-fixed-term-3074-cote-d-ivoire` carries a POST number, and `#00138959`-style codes appear as zero-padded strings. Wrong ids corrupt the VID, the filename and the tracker row.
4. **Dedup on the card URL.** `jid` is empty until the detail fetch, so a jid-keyed filter marks `""` as seen on page 1 and reports `0 new` for every later page — the listing then silently stops after 30 cards. Keep a `seen_urls` set.
5. **End the walk only on an empty page.** The old `len(jobs) < PER_PAGE` break truncates the listing whenever the site's page size differs from `PER_PAGE`.
6. **Do not title-filter in Phase A.** The local `HARD_REJECT` regex dropped 75 of 206 cards before the shared 10-context gate could see them — a silent-drop site. Pass every card and let `should_fetch_jd` decide in Phase B, where each drop prints a `DROPPED` line.

## Census check (mandatory post-scan)

The bottom pagination prints:

```
Displaying 1 - 30 of 206 in total
```

Compare that N with the number of cards actually enumerated. Verified 2026-11-16: **N=206, enumerated 206/206** across 7 pages (30×6 + 26). A shortfall means the walk or the parser degraded — report it, never record it as a quiet market.

## Yield observed

206 open postings → 131 pre-filter titles → after removing the Phase A title gate, all 206 reached `should_fetch_jd` and **75 new JDs** were saved that the old gate would have hidden. Full UNICEF corpus on disk: 297 files.
