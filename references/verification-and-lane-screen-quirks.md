# Verification pass & lane-screen quirks

Operative details for the ONE-PASS deadline verification and the one-call lane
screen. Each rule below exists because the naive form fails in a way that reads
like a real-world answer (portal empty, vacancy withdrawn) rather than an error.

## Venv invocation: `unset PYTHONPATH` on EVERY call, not only on waves

The `hasattr(yaml,'CLoader')` leak is not wave-specific. A foreign
`site-packages` on `PYTHONPATH` shadows the venv's own `yaml` on every
invocation of `~/.venv/bin/python3`: the single-shot backup
one-liner, the tracker aligner, a heredoc verification pass, and the wave
alike. Prefix `unset PYTHONPATH && ` on every command that runs that
interpreter. A contaminated run still passes HTTP/Taleo portals and loses only
the camoufox-class ones at import — so the failure surfaces far from its cause.

## Workday cxs detail endpoint is GET-only

`https://<tenant-host>/wday/cxs/<tenant>/<branch>/job/<path>_<reqId>` answers a
plain **GET** with `jobPostingInfo.endDate` / `startDate` / `title`. POSTing a
search payload (`appliedFacets`, `limit`, `offset`) to that same detail URL
returns **HTTP 400**, which reads like a dead posting. Reserve the POST form for
the listing endpoint; use GET for the one-requisition deadline check.

`endDate` equals the portal's displayed closing date, so the INSPIRA −1 day rule
does not apply. A carried-over tracker row that disagrees with it is a
CORRECTION of that row — existing rows may have been built with the −1 rule
applied to a Workday date — not a disagreement to leave in place.

## Deadline labels that need a RAW-HTML slice

Never regex a tag-stripped page for a portal's deadline label. These portals put
the value in the next element behind an attribute blob, so tag-stripping first
collapses the gap and the pattern silently answers NOT FOUND on a live posting:

| Portal | Rendered shape |
|---|---|
| ECB | `Closing date</strong></span><span data-map="item-value"> 30.11.2026` — `Closing date\D{0,40}(\d{2}\.\d{2}\.\d{4})` fails tag-stripped, matches on the raw slice |
| CSOD (World Bank) | label + value in adjacent elements; markup escaped as `\u003c`/`\u003e` — unescape first, then `find(label)`, slice ~400 raw chars, strip tags on the slice. `ValidThrough` is exactly +1 day: corroboration only |
| ICMPD | `Closing Date DD/MM/YYYY` behind a long `style=` blob |
| UNESCO | `Application deadline (Midnight UTC±N Time)` in adjacent tags; the offset varies per posting, so grep the label, not a fixed offset |

Method that works for all four: locate the label, slice 300–400 characters of RAW
HTML after it, strip tags on that slice, parse the date.

ECB carries a second trap on the same page: the first `\d{2}\.\d{2}\.\d{4}` in the
document can be the contract END date (`31.03.2028`) standing ahead of the real
closing date. Take the date adjacent to the `Closing date` label; regexing the
whole page returns the wrong date with no error.

## FAO detail pages are signed-out shells; the listing does not carry the id

`jobdetail.ftl?job=<id>` answers HTTP 200 with a shell (`Welcome. You are not
signed in`) and no date anywhere in the body, and `jobsearch.ftl` does not
contain the requisition id at all, so neither route yields a deadline. Verify
the row with one browser tab, or mark it `QUEUED-VERIFY` and keep the stored
date — an empty shell is not evidence that the vacancy closed.

## INSPIRA enumeration item keys

Enumeration rows carry `jobId` and `endDate`; they do **not** carry a usable
title under `title` or `name` (both answer `None`). Print `list(item.keys())`
once when a verification pass needs titles instead of assuming a key name — an
`item.get('title') or item.get('name')` lookup returns `None` for every row
while the deadline fields are read correctly, so the miss is easy to overlook.

## Lane-screen shell hygiene

Build the one-call lane screen's field greps as `grep -E '<alternation>'`.
`grep -mE '<pattern>'` is an argument error (`-m` demands a NUM); inside the
per-file loop it prints the title line and then aborts every metadata grep
after it, so the sweep collapses to filenames with no grade, duty station or
deadline. The symptom looks like missing JD metadata, not like a typo.

**A label grep returns the LABEL, not the VALUE.** INSPIRA JDs print `**Grade:**`
with nothing after it, and UNOPS saves the Avature card as bare labels whose
values sit on later lines, so a one-line `grep -E 'Grade|Duty|Deadline'` answers
`-` on a complete JD and reads as missing metadata. Extract each label WITH a
window (label + next 200–400 characters, then strip tags/whitespace) and treat
an empty label line as a format artifact — never as evidence the JD lacks a
grade, duty station or deadline.

**An INCLUSION filter written with `\b` fails on underscore-delimited
filenames.** `_` is a word character, so `\bapi\b` does not match
`289580_API_Developer`, `\bdata\b` does not match `UN_289420_Data_Governance`,
and an ICT stem filter built that way answers **zero candidates on a real
backlog** — indistinguishable from a quiet market. The token-boundary warning
above is about not swallowing false positives; this is its mirror image. Strip
the `<AGENCY>_<id>_` prefix, then `re.split(r'[^A-Za-z0-9]+', base)` and
intersect a lowercased token set (`api`, `data`, `digital`, `information`,
`systems`, `platform`, `product`, `architect`, `engineer`, `telecom`) instead of
regexing with `\b`.

## Pre-today triage: bound by mtime, not by the script's default window

Immediately after a wave, `audit_unscored.py` reports every file the wave itself
just saved as unscored — that is not a backlog. For the genuine pre-wave slice,
bound it by mtime (`find JD_FILES -name '*.md' -newermt '<previous day>' ! -newermt
'<wave start>'`); a multi-day `--days N` window also lists the PREVIOUS session's
wave and hands back ~200 already-triaged files that read like a neglected
backlog and invite a pointless re-triage.

A second, cheaper slice is a basename-set difference: the auditor's `open_unscored`
files MINUS `find JD_FILES -name '*.md' -newermt '<wave start>'` — the difference
is exactly the carried-over set a previous session dropped, and it needs no id
arithmetic.

**Never launch the auditor while a wave is still writing.** A JD whose
`**Scraped:**` stamp falls inside the current wave is that wave's own output and
will appear at the top of `open_unscored` looking like a neglected backlog. Run
it after the wave exits, and when a name in the list looks important, read its
`**Scraped:**` line before calling it a miss.

## Batched verification shape that covers the whole carried-over set

One venv heredoc can verify every carried-over row in a single pass:
INSPIRA enumerated once into `id -> endDate` (apply the −1 day rule), Workday
cxs GET per requisition, ICMPD/ECB/UNICEF detail pages by plain curl.
**PCA needs no scraper and no tab either:** `pca.int/en/about/employment/<slug>/`
states the date in prose — `The deadline for applications is 18 December 2026` —
so one GET plus a `deadline` keyword window settles it. Two calls verified 15 rows. Reserve Camoufox tabs for the JS-rendered UNOPS/Avature
set, and prefer `web_extract` on the numeric JobDetail URL first — it returns
the complete General Information card (duty station, seniority, ICS level,
contract type, posting end date) with no browser at all, so an expired or
LICA-local row is caught without spending a tab.

When parsing the SAVED card from file, print at least ~1600 characters after
`General Information`: the values sit in a second cell, so a ~700-character
slice ends at the bare `Contract Type` label with its value invisible — and that
value decides LICA vs IICA. An unattributed `Duty Station: Home based` on a LICA
card names no country, so it cannot be read as international: legal UNKNOWN →
HOLD → no row.

## IAEA: no id in the filename, and the deadline is the LAST ISO token

IAEA JD files are named `IAEA_<year>_<Title>.md` with **no vacancy id anywhere in
the name**, so every filename-based look-up (`find`, `ls | grep`, the usual
`<VID>` glob) returns nothing on a live tracker row and reads as "never
scraped". Reverse-look it: `grep -rl '<numeric id>' JD_FILES/UN_IAEA/`, then take
the `**URL:**` line, which is the only place the id survives
(`jobdetail.ftl?job=2026/0299%20(014144)`).

That same URL is curl-able and answers HTTP 200. It prints **two ISO dates** —
the publication date and the closing date, often identical in shape — so take
the last distinct token (`re.findall(r'\d{4}-\d{2}-\d{2}', txt)[-1]`), not the
first, or you will record the publication date as the deadline.

## Tracker VID set: accept the bracketed generated ids

A tracker row may carry a generated id in square brackets (`[GEN-C4C823]` — used
when the portal exposes no id). A VID regex of the shape `\w+_\w+` silently
skips those rows, so a 19-row tracker yields 18 VIDs and the "no row in both
tracker and archive" gate is quietly incomplete. Match
`\[?[A-Za-z][A-Za-z0-9_.-]*\]?\s+(?:NO|YES)\s*$` and confirm the extracted count
equals the numbered-row count before trusting the set.
