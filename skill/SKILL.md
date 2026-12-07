---
name: un-jobs-search
description: >-
  Total and fully reliable UN sector vacancies extraction and tracking.
  Per-agency scraper scripts for 28+ UN/International organization career
  portals (executed from the WORKDIR), full-JD extraction, mandatory
  live-deadline verification, manual one-by-one scoring via the
  vaccancy-compatibility-scoring-engine skill (v7.0.0, 8-parameter),
  and maintenance of UN-VACANCIES-TRACKER.txt (136-char fixed-width
  table format). CONTEXTUAL PRE-FILTER: broad keyword capture across
  10 career contexts — scrape FIRST, disqualify LATER in scoring.
  NO batch speedup. NO title-only scoring.
version: 3.7.0
author: User / Hermes Agent
tags: [un-jobs, direct-portals, scoring, full-jd, tracker, one-by-one, broad-scan]
related_skills:
  - vaccancy-compatibility-scoring-engine
  - cv-repository
  - tracker-file-format
---

# UN-JOBS-SEARCH — Total UN Sector Vacancies System v3.0.0

## CHANGELOG
- Version history is folded into the body rules; full history in `DATA_REPOSITORY/skill-backups/` and `BACKUP/SKILL.md.*`.

---

# PART 1 — EXECUTION PROTOCOL (read fully before scanning)

## Who You Are
You are a disciplined scanning agent. You run per-agency scraper scripts, extract UN job vacancies, score them manually, and maintain the tracker. You do NOT improvise. If something is not covered by these rules, report it and move on.

## READING RULE (token efficiency)
This skill is ~580 lines. Read PART 1 fully. Consult PART 2 (queue/scripts), PART 3 (tracker), PART 4 (scoring) and PART 5 (protocols/pitfalls) on demand via read_file. Do NOT re-read sections you already executed against in this session. `skill_view` spills this file to a spillover path `read_file` CAN page (offset/limit) — or read `<skill_dir>/SKILL.md` from the skill metadata (the `research/` subdir is why a guessed path 404s).

## HARD LIMITS
- Maximum 8 portals per session for ROTATION scans (Daily Scan Queue). User-mandated FULL scans (all 28 portals) are allowed; then CALL-BUDGET DISCIPLINE below is mandatory. An explicit "scan all portals" / "scan every portal" IS that mandate — run `run_broad_scan.py` with NO `--only` filter (all 28 in one wave, `logs/FULL_scan_<date>.out`), not an 8-portal rotation subset.
- If a portal script fails, do NOT retry more than once — report "SKIPPED — {portal}: {error}" and move on.
- If turn count exceeds 50, STOP immediately — write results, deliver the report, stop.

## 🚨 CALL-BUDGET DISCIPLINE (2026-09-14 — a full scan hit the runtime iteration cap mid-session)
Measured waste drivers from a ~100-call full scan (28 portals + verification + scoring). Rules:
1. BATCH INDEPENDENT READS — several greps/wc/tails chained in ONE terminal call (`;`), never one check per call, and NEVER joined with `&&`: a probe that is EXPECTED to fail (a health check on a stopped server) short-circuits the `&&` chain, so a trailing `|| echo MISSING` fires on the NEXT probe and misattributes the fault (a dead Camoufox server reported as "Playwright missing"). Reuse parser scripts already written; never re-run ad-hoc inline Python twice.
2. NEVER PROBE APIs BLIND — grep the existing working script for the payload shape FIRST (Camoufox tab create needs BOTH `userId` and `sessionKey`; evaluate needs `expression`; INSPIRA needs keyword-per-query paging — its list API answers `{"status": 0}` with no error text when `filterConfig` is missing from the body, which reads exactly like an empty or retired portal; the exact payload is under `## INSPIRA API` below). One grep beats three failed probes. Treat `status: 0` as a payload-shape fault and never as evidence that a vacancy closed; on a `status: 1` response the `endDate` field is the live deadline (apply the −1 day rollover rule) and the cheapest possible deadline verification for an INSPIRA VID.
3. BOUND EVERY CURL OUTPUT — never `grep -o '[^<]*'` over HTML that embeds JSON (WFP inlines the full JD in an attribute; one check dumped 161K chars and forced a re-extraction round-trip). Cap with `head -c` or tight `{0,N}` quantifiers.
4. FINAL SCORES BEFORE THE FIRST WRITE — complete the disciplined P1–P8 pass and any cap review BEFORE writing the tracker; a mid-flight score correction costs a full extra write+align cycle. Chain write → align → verify in ONE terminal call.
5. POLL SPARINGLY — use `process wait` at max window; during scan waves do prep work (CV sections, engine, protocol refs) instead of polling.
6. ONE-PASS LIVE VERIFICATION (2026-09-17): after the scan, verify ALL deadlines in ONE script run — a single batched curl/API pass (WB, WFP, FAO, ITU, INSPIRA, OECD, UNOPS local files) plus ONE Camoufox tab session for the JS-rendered set. A portal check that fails once → mark `QUEUED-VERIFY` in the report and MOVE ON; never burn rounds retrying URL variants in-session (cost ~15 min on 2026-09-17).
7. CAMOUFOX PRE-SCAN TEST: before relying on the Camoufox REST API, prove the server with a REAL tab create + evaluate, not just /health (a 2026-09-17 mid-verification failure cost ~40 min). Stack note: FULLY ARM64 since 2026-09-17 — server = launchd agent com.hermes.camoufox → /opt/homebrew/bin/camofox server start --port 9377 (native, /usr/local install DELETED; the old x64-command rule is obsolete). If `launchctl kickstart -k gui/$(id -u)/com.hermes.camoufox` answers `Could not find service … in domain for user gui`, do NOT chase the label: run `/opt/homebrew/bin/camofox server start --port 9377` directly and re-poll `/health` (it can answer `ok:true` a few seconds later). A probe tab left open is harmless — `DELETE /tabs/<id>` needs `userId` in the JSON body and otherwise answers `{"error":"userId is required"}`.
8. TRACKER SINGLE-PASS WRITE: replace ONLY the data rows, located by INDEX, not by separator arithmetic — `first`/`last` = the first and last lines passing `align_tracker_columns.is_data_line()`, then `lines[:first] + new_rows + lines[last+1:]`. The header region is irregular (a stray header line sits above the title block), so "the block between the first two separator lines" can drop rows. Renumber 1..N in the same in-memory build, then run align_tracker_columns.py + anchor/dup checks in the SAME call chain. A hand-guessed index range drops rows (2026-09-17 redo).
9. `cd` PERSISTS ACROSS TERMINAL CALLS — re-`cd` into WORKDIR in EVERY call that touches the tracker. An earlier or parallel call that ended in `JD_FILES/` leaves the session cwd there, so the next `scripts/align_tracker_columns.py` dies with `can't open file '…/JD_FILES/scripts/…'` and costs a round. Prefix every write/align/verify command with `cd "~/Downloads/DATA_REPOSITORY/WORKDIR" &&`.

10. LANE SCREEN IN ONE CALL — after a wave, never open candidate JDs one at a time. Take the new-file set (`find JD_FILES -name '*.md' -newermt '<wave start>' | sed 's|.*/||'`), grep those filenames for ICT stems, then loop the survivors in ONE terminal call printing the header lines (`grep -E '^#|Grade|Duty|Deadline|Department'`) plus the first ~3 duty lines and an in-lane keyword count (`grep -icE 'database|data analysis|SQL|Power BI|Python|information system|ERP|digital'`). That header sweep settles grade, duty station, deadline, mandatory language and domain for ~10 candidates at once, so only the 1–2 genuinely in-lane postings consume a full read plus the P1–P8 pass. Titles that are ambiguous without the body ("Programme Analyst", "Operations Effectiveness Manager", "Technical Advisor") still need one 5-line body peek before discard — the stem grep and the title net both miss compound-phrase ICT titles. **Exclusion filters in the screen must be TOKEN-BOUNDED** (`\bintern\b`, `national_only`): a bare `intern` substring also matches `Open_to_internal...` titles and silently swallows in-lane posts. **Audit the net:** `comm -23 <all-new> <screened>` re-run with a second stem set (`it_`, `information`) catches include-list misses like `IAEA_..._IT_Client_Services`.

## 🚨 LISTING-TRUNCATION AUDIT — "0 NEW" CAN MEAN "THE LISTING WAS CUT OFF" (2026-09-22 full audit)
**Defect class: a scraper that silently truncates the listing looks identical to a quiet market.** Re-audit with this procedure whenever a portal behaves oddly:

**Procedure (per portal):** compare the portal's REPORTED total against what the scraper's listing loop actually returns. If the loop stops at a fixed number (a hardcoded page cap, a keyword query, an ignored paging parameter), the difference between reported total and enumerated count IS the blind spot.

| Portal | Listing mechanism | Status |
|---|---|---|
| **World Bank** | POST `us.api.csod.com/rec-job-search/external/jobs`, paging via **body `pageNumber`** | ❌ **DEFECT — fixed** |
| **ICRC** | `/search/?q=` + **`startrow`** | ❌ **DEFECT — fixed** |
| **UNIDO** | `/search/?q=` | ⚠️ **DEFECT — fixed** (query ignored) |
| UNOPS | `SearchJobs/?jobRecordsPerPage=6&jobOffset=N` | ✅ sound — portal reports 90 results, inside the `range(0,300,6)` cap |
| FAO | `jobsearch.ftl?page=N` | ✅ sound — paging works, listing ends ~page 4 (25/25/25/13 then 13 repeat) |
| **UNICEF** | `/jobs/search?page=N` (was `en-us/listing/?page=N`) | ❌ **DEFECT — fixed 2026-11-16**: old route 307-redirects to `/jobs/search` and the old `h4 > /en-us/job/<id>/` card regex matched **0**, so a live portal printed `Page 1: 0 jobs found` + `No problems`. Census verified 206/206. Detail: `references/unicef-listing-portal-change-2026-11-16.md` |
| ILO / IAEA / WIPO / WHO (Taleo) | `jobsearch.ftl` paging | ✅ sound — small listings, far inside caps |

### World Bank — `?offset=` IS IGNORED; page via the API BODY
`?offset=N` on `.../careersite/1/home` is silently ignored — every offset returns page 1, so an offset loop re-fetches page 1 and hides everything past the first page. `run_worldbank.py` re-POSTs the site's own `us.api.csod.com/rec-job-search/external/jobs` body with `pageNumber` incremented and `pageSize: 25` until `pageNumber*25 >= totalCount` (verified 77/77 unique ids).

### UNIDO — the keyword query is a NO-OP (do not trust `q=` anywhere)
`KEYWORDS=["Digital","AI","IT","Innovation","Technology","Data"]` produced 6 fetches for **zero extra coverage**: verified `q=` and `q=Digital` return the **IDENTICAL 15 job ids**, and `startrow`/`page` variants also return the same 15 — the portal lists the full open set unfiltered. Replaced with ONE unfiltered fetch. **General rule:** never assume a portal honours `q=`; compare a filtered and an unfiltered fetch of the same portal — identical id sets prove the query is decorative.

### DO NOT "FIX" THESE (checked, and already correct)
UNOPS's `range(0, 300, 6)` offset loop looks like a hardcoded cap but its portal reports only **90** results, so the cap is never reached; its per-page HTML is JS-rendered (a raw HTTP fetch returns 6 ids regardless of `jobOffset`/`jobRecordsPerPage`), so it **must** stay on StealthyFetcher. FAO's `MAX_PAGES=10` is likewise above its real depth (~4 pages). UNICEF's `MAX_PAGES=15` is above its ~10. Verify against the portal's own reported total BEFORE editing any cap — a cap above the real depth is not a defect.

## 🚨 SCANNER "0 NEW" IS NOT EVIDENCE OF "NOTHING TO SCORE" — SAVED-BUT-UNSCORED AUDIT (2026-09-22)
User caught a live miss: **ICRC_1431899233 "ICT Coordinator"** (C1, Global Field Deployment, deadline 2026-09-30). The JD was scraped 2026-08-31 into `JD_FILES/UN_ICRC/` but was **never scored and never entered the tracker**. Every later run reported `DONE: 0 new JDs` because `run_icrc_v2.py` skips ids already present on disk — "file exists" is treated as "already handled". The posting was therefore **permanently invisible**: on disk, absent from tracker and archive, and never surfaced again. Same invisible-failure class as UN_284221, but caused by the dedup gate instead of the content gate.

**MANDATORY POST-SCAN STEP — run the auditor every session, after the wave:**
```bash
~/.venv/bin/python3 scripts/audit_unscored.py [--days N] [--json logs/unscored_audit_<date>.json]
```
`scripts/audit_unscored.py` (added 2026-09-22) is READ-ONLY. It matches JD filenames (scrape-time identity) against the id sets in `UN-VACANCIES-TRACKER.txt` + `UN-VACANCIES-ARCHIVE.txt` and reports **OPEN_UNSCORED** = in window, in neither file, deadline absent/future → these must be triaged and scored (or consciously discarded). Also reports EXPIRED_UNSCORED / TRACKED / ARCHIVED.
With `--json logs/unscored_audit_<date>.json` the top-level keys are **lowercase** — `audit_date`, `scope`, `jd_files`, `open_unscored`, `expired_unscored`, `tracked`, `archived` — while the printed report shows them UPPERCASE. Reading `d['OPEN_UNSCORED']` returns nothing without raising, which reads as "no backlog". Triage the JSON in one venv-python pass instead of re-running the script per filter. **Read the window arithmetic before triaging anything:** immediately after a wave, `jd_files` == `open_unscored` == the wave's own new-JD count, because every new file is unscored by definition — that is not a backlog. Only the EXCESS of `open_unscored` over the wave's summed `DONE:` totals is genuine carried-over work. Take the authoritative new-file set from `find JD_FILES -name '*.md' -newermt '<wave start>' | sort` — complete by construction, whereas `triage_new_jd_candidates.py` is a title net with blind spots in both directions.

**Never re-slice that JSON on a guessed field name.** Each `open_unscored` item carries exactly `agency`, `deadline`, `file`, `size`, `vid` — there is **no `title` key** (and no `scraped` key), so a title filter answers `''` for every row while a deadline filter works fine. Derive the title from the `file` basename with the `UN_<id>_` prefix stripped, and print `sorted(item.keys())` once before filtering anything unfamiliar — so a "pre-today" slice comes back as the ENTIRE `open_unscored` list and reads like a huge neglected backlog. Use the script's own `--days`/`--cutoff` (via `triage_pretoday_unscored.py`) for the pre-today slice, or print one item's keys first and filter on what is actually there.

**Interpretation rule — do NOT turn the crawl corpus into a work queue:** `JD_FILES/` (~3.8k files) is the raw crawl corpus. Most files in it are **correctly** absent from the tracker because they were triaged OUT at scoring time (interns, National Officer, G-level, local-only, non-ICT). A full-corpus count is expected noise, NOT a backlog — `--all` is for historical inspection only. The actionable set is the **recent window** (default 3 days), which is what a scan session could have dropped on the floor.

**Triage scope — a documented discard IS the scoring outcome.** A 3-day window typically reports 100+ OPEN_UNSCORED items and the large majority are population/domain triage-outs (interns, G/FS-level assistants, national-officer posts, legal/HR/finance/medical/political roles, drivers/guards). Screen by LANE first: run the full 8-parameter manual pass only on the ICT/digital/data/infrastructure/programme-leadership candidates that could plausibly fit, and record ONE line of reason per excluded item (or per obvious category) in the scan report. Do not force an engine score onto clearly out-of-profile postings — it consumes the session budget and yields rows the tracker will not hold. Two filters make that structural: national-officer/"national position" and below-P-3 roles are excluded by the engine's preference layer, so they never earn a row on score alone; but a ≥65 in-lane find is still written at true band WITH the preference flag per the entry gate (PART 4) — never a silent drop.

**Root-cause rule for every `run_*.py`:** a dedup gate that tests only `jid in existing` (file already saved) must not be the final word on whether a posting was processed. Scoring — not saving — is what marks a vacancy handled. Any run that saves a JD and then ends before the manual scoring pass leaves an invisible posting; the auditor is the net for that. **Then slice the window:** `scripts/triage_pretoday_unscored.py` (READ-ONLY, `--days N` / `--cutoff 'YYYY-MM-DD HH:MM'`) lists the window's postings that are OLDER than the wave that just ran and carry an ICT stem — that pre-today slice is exactly what a previous session dropped on the floor; score each one or record a one-line discard reason.

## 🚨 NEVER-DROP MANDATE — READ BEFORE TOUCHING ANY SCRAPER GATE (2026-09-18)
User mandate: **"I don't mind having false positives — better to discard at scoring than to miss them completely."**

**Rule:** A scanner may NOT drop a contextually-plausible posting silently, and may not use a narrow content gate as the final word. Order of operations:
1. **Scrape wide** (full enumeration / broad keyword set — capture the whole candidate pool).
2. **Gate with the broad 10-context pre-filter** (`scripts/broad_scan_keywords.py` — `should_fetch_jd(title, body)`), which only rejects the population/user-exclusion class (intern, volunteer, HR, logistics…).
3. **Save the full JD** for everything that clears step 2, even if it looks non-ICT.
4. **Disqualify in MANUAL SCORING** (engine v7.0.0), never at scrape time.

**Any drop MUST print a line** (`DROPPED <jid>: <title> -- <reason>`), so a scan report can audit exactly what was skipped. A gate that `continue`s without printing is a critical defect.

**Audit command** (find future silent-drop sites): grep every `run_*.py` for an `if not <gate>:` whose block reaches `continue` without a `print` in between. Verified clean 2026-09-18 for all 28 scripts after the run_inspira_v4 / run_who / run_unicef / run_unops_v3 fixes.

**Origin:** UN_284221 "National Technical Officer for Serbia – Level A" (UNEP, work location **Belgrade**, Level A consultancy, 15 months) — present in the INSPIRA keyword union on 09-10…09-18, dropped by `is_ict_body()`'s ≥4-strict-ICT-hit rule (the JD is biodiversity/NBSAP prose → 0 hits). Belgrade posting + Serbia-duty-station exception never got the chance to apply. Deadline was 2026-09-18.

**Secondary finding:** the INSPIRA API reports `dutyStation: VIENNA` for a Belgrade work-location consultancy — duty station is NOT reliable for location filtering; use the JD body's "Work Location" line.

**Ad-hoc single-vacancy check (screenshot / forwarded notice / link):** follow `references/ad-hoc-single-vacancy-check.md` — resolve the id, extract the card once, run the legal gates, score, report; `TRACKER_WRITE = false` unless User asks for the row. A forwarded `lnkd.in/p/<id>` is a LinkedIn **post** short link, not a job URL: `curl -s -o /dev/null -w '%{url_effective}' -L` often returns a LinkedIn shell with no redirect, so grep the canonical/OG URL out of the returned HTML (`grep -oE 'https?://[^"<> ]+'` minus linkedin/lnkd/licdn) to recover the destination, then follow it to the employer portal. "Did you capture this one?" is answered by THREE checks before any claim — JD filename on disk, VID in the tracker, VID in the archive; absent from all three means it was missed, and the next step is the portal's own listing census to establish why.

## ABSOLUTE PROHIBITIONS (violating ANY is a critical failure)
1. NEVER read or write files outside the WORKDIR: `~/Downloads/DATA_REPOSITORY/WORKDIR/`
2. NEVER write new Python scraper scripts (.py) — use ONLY the existing scripts in `WORKDIR/scripts/`. Ad-hoc scraping .py files in /tmp are also forbidden. One-liner shell pipelines (`curl ... | python3 -c "..."`) are acceptable.
3. NEVER use `execute_code` for tracker/archive writes — its sandbox has an isolated filesystem (destroyed the tracker 2026-06-29). Use `~/.venv/bin/python3` via `terminal` with `Path().write_text()`, or `read_file`+`write_file`.
4. NEVER hallucinate job titles, deadlines, grades, locations, or vacancy IDs — only what script output / JD files show.
5. NEVER delegate scanning or scoring to subagents — everything in the parent agent. No `delegate_task`, no cmux dispatch, unless the user EXPLICITLY requests multi-agent dispatch.
6. NEVER skip Phase 0 (hygiene) — backup and expired cleanup are mandatory every session.
7. NEVER write "TBD" without LIVE confirmation of a rolling/roster posting (see DEADLINE PROTOCOL).
8. NEVER use `web-preclean.py` — legacy utility. Use the per-agency `run_{portal}.py` scripts.
9. NEVER write new tracker rows with guessed fixed offsets — parse the live format (PART 3) or clone a template row.

17. NEVER let a content gate drop a posting without printing a `DROPPED <jid>` line — see NEVER-DROP MANDATE.
## 🚨 PYTHON INVOCATION RULE — READ FIRST (2026-08-16)
**ALL `run_*.py` scripts MUST be executed with the direct venv path:**
```
~/.venv/bin/python3 <script>
```
- NEVER `uv run python3` — breaks PyYAML's CLoader (`hasattr(yaml,'CLoader')=False`) → camoufox ImportError crash (2026-08-16 UNICEF failure + tracker corruption).
- NEVER bare `python3` — system Python 3.14 has no packages and a cffi architecture mismatch.
- Verified: `~/.venv/bin/python3 -c "import yaml; hasattr(yaml,'CLoader')"` → True.
- **If that path is ABSENT (`No such file or directory`), RESTORE it — do not edit the scripts.** `run_broad_scan.py`, `archive_applied_rows.py`, the aligner and the auditor all hardcode `VENV_PY = ~/.venv/bin/python3`. Pick an interpreter that imports `requests`, `yaml` (CLoader), `camoufox` and `playwright` (e.g. `/usr/local/bin/python3`), then `mkdir -p ~/.venv/bin && ln -sf <python> ~/.venv/bin/python3` and prove it with the `import yaml` check. Rewriting `VENV_PY` per script leaves the other 28 on a dead path, and a wave launched against a missing interpreter reports zero portals — which reads like a quiet market. Probe the path in Phase 0, before the launch.
- **`hasattr(yaml,'CLoader')` False WITH the path present is a PYTHONPATH leak, not a broken venv — do not re-point `~/.venv/bin/python3`.** `python3 -c "import yaml; print(yaml.__file__)"` naming a path outside the venv means a foreign site-packages shadows the venv's own, so `import yaml` works without `CLoader` and `import camoufox` dies in `pkgman`. Fix with `unset PYTHONPATH` in every launch, wave included (subprocesses inherit it); restore the symlink only when the interpreter itself answers `No such file or directory`. A contaminated wave still passes http/browser portals and loses only the camoufox-class ones (`itu_v4`, `unitar_v4`) at import.
- **Multi-step verification passes go to the SAME venv interpreter on stdin:** `~/.venv/bin/python3 - <<'PY' … PY`. It writes no `.py` file, so it does not violate the no-new-scripts prohibition, and it collapses 5+ separate probe calls into one (INSPIRA paging + WB curl + Workday cxs in a single pass). Keep quoting heredoc-delimited — a `-c "…"` one-liner with nested regex quotes breaks first.

## 🚨 INSPIRA DEADLINE -1 DAY RULE (confirmed 2026-06-21; script-fixed 2026-08-30)
The INSPIRA API returns `endDate` as UTC timestamp (`...T03:59:59.000Z`) = midnight rollover grace. **Real deadline = endDate date MINUS 1 day.** `run_inspira_v4.py` now subtracts the day internally (verify: any NEW INSPIRA row's deadline matches the careers.un.org page). Verification protocol:
1. Check the job against the active ITECNET listing (`/api/public/opening/jo/list/filteredV2/en`); absent → EXPIRED regardless of endDate.
2. When in doubt, set the deadline ONE DAY EARLIER — better to mark expired early than keep an expired job open (2026-06-21 UN_276853 incident).
3. Applies to INSPIRA (UN_ prefix VIDs) only; other portals have their own formats.

## 🚨 INSPIRA QUERY MODEL (v4.3 FULL ENUMERATION, 2026-09-18 — supersedes v4.2 keyword-union)
`run_inspira_v4.py` now posts an **EMPTY** `filterConfig.keyword`, which returns **every open posting** — verified 2026-09-18: `count=518`, ~503 enumerable in 6 calls at `itemPerPage=100`, and 100% of items carry the full `jobDescription` (so no per-job detail fetch is needed). This is a strict superset of the old 16-keyword union (which surfaced only 331) and removes its blind spot: INSPIRA classifies digital/tech-flavoured roles under many networks, and fuzzy keyword matching can never catch them all.

**Post-scan verification (MANDATORY):** the script prints `Total jobs fetched (keyword union): N`. **Never grade N against a fixed absolute baseline** — the population of open postings drifts, so a historic figure (`~500`, `~250`) will read a perfectly healthy API as "degraded". Grade it RELATIVELY: compare the ENUMERATED count against the API's own reported `count` from the same run. Healthy = the two are close (a small shortfall is normal from dedup by `jobId`); a large shortfall means pagination or the count itself degraded — REPORT. Precision is done downstream by `broad_scan_keywords.should_fetch_jd` (10 contexts) + MANUAL scoring — never by the API query.


## ICRC PORTAL — FULL ENUMERATION (2026-09-22; supersedes the keyword query set)
`run_icrc_v2.py` now enumerates the **entire** ICRC listing instead of querying 6 keywords.
**Why:** the old `KEYWORDS = ["Digital","IT","Data","Innovation","Technology","Cyber"]` queried `https://careers.icrc.org/search/?q=<kw>`, which returns only the **first 25 rows ordered by relevance** while the portal reports **31** open jobs — so an ICT-titled role could be invisible to *every* keyword. Confirmed: `ICT Coordinator` (1431899233) surfaced on none of the 6 keywords, yet was reachable 3 different ways (`q=ICT`, `q=Coordinator`, `q=Telecommunications`).

**The SF pagination parameter is `startrow` — NOT `page`, `offset`, `start`, `p`, or `currentPage`** (all of those are silently ignored and return page 1 again). Verified live:
```
q=&startrow=0  -> 25 ids      q=&startrow=25 -> 6 ids      q=&startrow=50 -> 0
union = 31 = census, zero overlap
```
The script therefore loops `startrow` in steps of 25 until a page returns 0 links or fewer than 25 (and stops at 500 as a runaway guard), with an **empty `q`** so no keyword can miss a posting. This is the same scrape-wide/enumerate-first doctrine as INSPIRA v4.3. Post-scan check: the script prints `listing census: N new postings` — if page 1 returns ~0 links, suspect a portal change, not an empty market.

## ⚠️ UNOPS VERIFICATION — AVATURE PAGINATION TRAP (2026-08-30)
UNOPS Careers Marketplace is JS-rendered Avature. Do NOT verify via (a) plain curl (60KB CSS shell, zero job data), (b) list-pagination clicking (false 'vacancy gone' negatives after ~2 pages), or (c) JS form-input injection (ignored). **Route on the numeric JobDetail URL** — `https://careers.unops.org/careersmarketplace/JobDetail/<any-slug>/<numericJobId>` (slug ignored; Avature routes on numeric ID).
**FIRST attempt: hand that URL to a rendering extractor (`web_extract`).** One call returns the COMPLETE card: the General Information block (Publication for / Partner Name / Duty Station / Seniority Level / ICS Level / **Contract Type ICA-LICA vs ICA-IICA** / Contract Level / Posting Start / Posting End Date / Duration) plus the full JD, education, experience and language requirements. No tab, no render wait, works while Camoufox is down.
**Fall back to Camoufox** only when the extractor returns the cookie/consent shell (title + nav, no General Information block) — a truncated render, not a withdrawn vacancy. Protocol: `references/unops-avature-verification-protocol-2026-08-30.md` in this skill's references/ (and WORKDIR/references/).

**The JobDetail card is the LANE CHECK too, not just the deadline source.** `run_unops_v3.py`'s `DONE: N new ICT JDs saved` line is NOT proof the postings are ICT — one wave's three "ICT" saves were two generic `Project Management Support Senior Officer` posts (Nairobi, Hanoi, ICS 09) and an HSSE Associate, and the wave reported both as ICT saves. **Do not generalise that to a shell body: check the saved file for `General Information` FIRST.** Saved UNOPS JDs frequently carry the complete card — Position Title, Duty Station, Seniority Level, ICS Level, Contract Type, Contract Level, Posting Start/End Date, Duration — plus the Education, Experience and Language blocks, which clears the lane, legal and deadline gates with no browser at all; reach for the JobDetail card (or one `web_extract` call over several JobDetail URLs) only when that block is absent or truncated. Read Position Title / Duty Station / Seniority Level / ICS Level / Posting End Date off the JobDetail card and discard non-ICT titles before spending a scoring pass on them.

**Contract Type on that same card is a LEGAL gate, not a footnote.** `ICA - LICA - …` is a **LOCAL** contract (duty-station hire): it presumes residency/work rights at that duty station, so a LICA post in Brasilia, Nepal or any other non-Serbia location is `legal FAIL` for a Belgrade-based applicant however well the JD fits. `ICA - IICA - …` is the **INTERNATIONAL** contract and stays open. Read the contract line BEFORE the P1–P8 pass — an ICS-10 "ICT Senior Analyst" reads as a strong lane match until the LICA line voids it, and a wave can produce several such rows in one batch. **`Vacancy Type: Internal candidates only` on the same card or saved JD is a legal `FAIL` whatever the fit — internal-only and staff-onboarding posts never earn a row.** `Staff - IP - FTA` with `Contract Level IP P-5` is the international staff track and stays open.

**Run the same gate on CARRIED-OVER rows, not just new finds.** The contract type appears ONLY on the Avature JobDetail card, so a row that entered on title/seniority fit can sit in the tracker for weeks as an apparently-strong open opportunity while being a legal FAIL — one carried-over ICS-09 analyst row scored 🟠 was `ICA - LICA` at Damascus and had to be removed during the deadline-verification pass. Every UNOPS row in the tracker gets a card check during that pass (title, duty station, contract type, posting end date in the same tab). Keep the archive honest when the removal is not an expiry: give it its own header, `ARCHIVED: <date> | APPLIED: NO (LEGAL FAIL)` plus a `Reason:` line naming the contract type and duty station, so legal removals stay distinguishable from `(EXPIRED)` entries.

---

# PART 2 — DAILY SCAN QUEUE & SCRIPTS

All scripts execute from **WORKDIR/scripts/** (`~/Downloads/DATA_REPOSITORY/WORKDIR/scripts/`) with the venv python. The skill's own `scripts/` tree mirrors the same set (run_wvi.py, run_untourism.py, camoufox_rest_scan.py, camoufox_fulljd_scraper_v2.py copied in 2026-09-12) — WORKDIR/ is operative.

**Tier 1 (always scan — high ICT yield):**
1. WHO — `run_who.py`
2. ITU — `run_itu_v4.py`
3. UNICEF — `run_unicef.py` (primary; alternative `camoufox_fulljd_scraper_v2.py` via Camoufox REST API — also covers ICRC)
4. IAEA — `run_iaea.py`
5. UNOPS — `run_unops_v3.py`

**Tier 2 (rotate daily — medium yield):**
6. ICRC — `run_icrc_v2.py` (primary; alt: camoufox_fulljd_scraper_v2.py)
7. UNESCO — `run_unesco_v4.py`
8. ILO — `run_ilo_v3.py`
9. OECD — `run_oecd_v4.py`
10. WFP — `run_workday.py` (Workday — covers WFP, IMF, UNHCR; see argument pitfall below)
11. WIPO — `run_wipo.py` (Taleo — ICT Dept posts IT transformation/change mgmt roles). PREREQUISITE: Playwright binary. If `Executable doesn't exist ... chrome-headless-shell-1223`: run `~/.venv/bin/python3 -m playwright install chromium` (~92MB into ~/Library/Caches/ms-playwright/).

**🚨 PLAYWRIGHT CACHE CAN VANISH ENTIRELY (2026-10-18) — NOW SELF-HEALING.** The whole `~/Library/Caches/ms-playwright/` directory was gone at 22:36 after working at 17:42 (macOS cache cleanup), so EVERY Playwright portal in wave 1 died in ~0.5s with `Executable doesn't exist`. Signature: several browser portals `FAILED (0.5–0.6s)` while curl/Taleo portals in the same wave are OK. **FIXED AT SOURCE:** `run_broad_scan.py` now runs `ensure_playwright_browser()` before the waves whenever any browser-class portal is planned — it globs `chromium_headless_shell-*/chrome-headless-shell-mac-*/chrome-headless-shell`, and if absent runs `playwright install chromium` itself, printing `[preflight] ... OK | MISSING ... | RESTORED | INSTALL FAILED`. Verified end-to-end 2026-10-18 by moving the cache away: preflight re-downloaded and ecb scanned OK. So: if a wave still shows 0.5s browser failures, read the `[preflight]` line first — a failed install (no network) is the only remaining cause, and `run_broad_scan.py --only <failed portals>` re-runs just those instead of a second full wave.
12. WVI (World Vision International, NON-UN INGO) — `run_wvi.py` (Workday cxs JSON API, direct HTTP — no browser). See WVI notes below.

**Tier 3 (low yield — scan only if time/budget allows):**
13. UNDP — `run_undp_v4.py`
14. WMO — `run_wmo.py`
15. FAO — `run_fao.py`
16. ICAO — `run_icao_v3.py`
17. INSPIRA — `run_inspira_v4.py` (covers UNCTAD, UNECE, UNECA, UNWTO, UPU, UN-Habitat, UNOV, UNON, UNSSC, UNIDIR, UNGM, UNJSPF + UNDRR/UNESCAP/UNESCWA via ITECNET/IST)
18. UN Tourism (ex-UNWTO) — `run_untourism.py` (server-rendered HTML at untourism.int/work-with-us; apply links are S3 PDFs; ICT roster = Area II Information Technology, Madrid + Riyadh, ONGOING)

**Skip these (low/zero ICT yield, confirmed 2026-05-28; WIPO re-added 2026-07-28):**
UNFPA, UNICRI, UNITAR, UNU, GICHD, UNDRR, UNESCAP, UNESCWA, IMO, IFAD, UNIDO, UNHCR — produce ~0 ICT vacancies per cycle; scan only if explicitly requested. UNICRI's ICT roles come through the INSPIRA script.

**Orchestrator:** `run_broad_scan.py` v6.0 — REAL orchestrator: discovers all run_*.py, excludes itself, wave scheduling (HTTP parallel → browser waves of 6 → camoufox strictly sequential), per-script logs in `logs/`, JSON report from actual subprocess outcomes. Flags: `--list`, `--only`, `--skip`, `--timeout`. If ever edited, verify it ACTUALLY launches subprocesses — never accept a report file it did not earn (the v5.0 stub wrote plausible reports without running anything — data-integrity hazard).

**🚨 BROWSER-WAVE PREREQUISITE — ONE PLAYWRIGHT BINARY SERVES EVERY BROWSER PORTAL.** A browser-wave portal that fails in **under 1 second** is not reporting a portal problem: read its log before anything else. `BrowserType.launch: Executable doesn't exist at ~/Library/Caches/ms-playwright/chromium_headless_shell-*/…` means the whole Playwright cache is gone (macOS disk cleanup removes the directory wholesale — `ls ~/Library/Caches/ms-playwright/` answers "No such file or directory"). One fix unblocks every browser portal, WIPO included:
```bash
~/.venv/bin/python3 -m playwright install chromium   # ~92 MB
```
Then re-run exactly the portals the wave marked FAILED. The wave keeps going on its HTTP portals, so a fast-fail cluster in one browser wave does not invalidate the rest of the report — but it does mean those portals were never actually scanned. Probe `ls ~/Library/Caches/ms-playwright/` BEFORE launching a full wave: one call prevents a six-portal failure cluster.

## WVI PORTAL NOTES (2026-09-08)
- **Portal:** https://worldvision.wd1.myworkdayjobs.com/WorldVisionInternational. Scraper `run_wvi.py` v1.0 (HTTP wave class in orchestrator). Baseline 2026-09-08: 304/304 JDs fetched+scored → 0 applications recommended.
- **Eligibility architecture (CRITICAL):** ~90% of postings are "Local Applicants Only". The global IT/digital cluster is gated to "countries where WVI is legally registered" — **Serbia is NOT one — do NOT re-litigate this filter per session** (verified against all 304 JD bodies). Only JDs whose footer says **"Local and International Applicants (IA's) Accepted"** are reachable → `run_wvi.py` saves ONLY those (~33/304). `workerSubType` facet is UNRELIABLE — eligibility comes ONLY from JD body text.
- **Traps:** paginate to 2 consecutive empty batches, never break on `total=0`; cxs JSON has NO closing date (regex catches "application deadline/closing date/apply before" in body); Emergency Response Roster (~22) + GAM Talent Pipeline (4) are pre-qualification pools, not funded vacancies (scoring → CONFIRM_WITH_USER); Christian-identity clause is standard on WV JDs — flag as personal-preference signal; Intern roles appear occasionally — population gate.
- When it reports saved>0, score the new files per PART 4; expect the IT cluster to keep producing local-only roles.

## All-run_* scripts (28) — quick reference
`run_ecb.py` (ECB, SkillBound) · `run_fao.py` (FAO, Taleo) · `run_iaea.py` (IAEA, Taleo) · `run_icao_v3.py` (ICAO, Oracle HCM) · `run_icmpd_v3.py` (ICMPD, custom) · `run_icrc_v2.py` (ICRC, Taleo) · `run_ifad.py` (IFAD) · `run_ilo_v3.py` (ILO, SuccessFactors) · `run_imo.py` (IMO) · `run_inspira_v4.py` (INSPIRA API) · `run_itu_v4.py` (ITU, SuccessFactors) · `run_oecd_v4.py` (OECD, SmartRecruiters) · `run_undp_v4.py` (UNDP, Oracle HCM) · `run_unesco_v4.py` (UNESCO, SuccessFactors) · `run_unfpa_v4.py` (UNFPA, Oracle HCM) · `run_unhcr.py` (UNHCR, Workday) · `run_unicef.py` (UNICEF, PageUp) · `run_unido.py` (UNIDO, SuccessFactors) · `run_unitar_v4.py` (UNITAR) · `run_unops_v3.py` (UNOPS, Avature) · `run_untourism.py` (UN Tourism) · `run_unu.py` (UNU, Indeed) · `run_who.py` (WHO, Taleo) · `run_wipo.py` (WIPO, Taleo) · `run_wmo.py` (WMO, Oracle HCM) · `run_workday.py` (Workday: WFP/IMF/UNHCR) · `run_worldbank.py` (World Bank, CSOD) · `run_wvi.py` (WVI, Workday cxs JSON).

---

# PART 3 — WORKDIR, TRACKER FILES & TRACKER MAINTENANCE

## WORKDIR (canonical)
- WORKDIR: `~/Downloads/DATA_REPOSITORY/WORKDIR/`
- Tracker: `UN-VACANCIES-TRACKER.txt` (single source of truth) · Archive: `UN-VACANCIES-ARCHIVE.txt` · JDs: `JD_FILES/{AGENCY}/` · Scripts: `scripts/` · Backups: `BACKUP/` (single folder, timestamped filenames) · Logs: `logs/` (14-day retention) · Legacy `DATA_REPOSITORY/UN_SECTOR_VACCANCIES.txt` = pre-June-2026 format; do NOT read/back up unless the user names it.
- **JD_FILES subdirectories are literally `UN_{AGENCY}`** — `UN_WFP`, `UN_UNICEF`, `UN_UNOPS`, `UN_ICRC` — and **INSPIRA VIDs (`UN_<id>`) live under `JD_FILES/UN_INSPIRA/`, never `JD_FILES/UN_UN/`** — matching the scrapers' own `mkdir -p JD_FILES/UN_{AGENCY}`. `JD_FILES/{AGENCY}/` above is shorthand, not the on-disk name. Resolve the path with `ls JD_FILES/*/` (or `find JD_FILES -maxdepth 1 -type d`) before grepping a per-agency JD; a wrong guess costs a round on every per-agency lookup.
- **Locate a JD by FILENAME first, then by CONTENT.** `IAEA_2026_<Title>.md`, `PCA_GEN-<slug>.md` and `ECB_httpstalentecbeuropa_<Title>.md` carry no numeric id, so an empty glob reads as "never scraped". Fall back to `grep -rl "<id>" JD_FILES/UN_<ORG>/` — the id sits in `**URL:**`/`**Vacancy ID:**` (verified IAEA/ECB/PCA). Use `ls JD_FILES/*/ | grep -E "<id>|<title words>"` or `find JD_FILES -name '*<FULL-VID>*'`. **Never glob the bare numeric id across `JD_FILES/`** — portal id spaces collide (a `4152` search returns the WTO JD, `1236` returns a WFP JD), so `find JD_FILES -name "*${vid#*_}*"` silently hands you another portal's header, `**URL:**` and deadline; keep the agency prefix (`UNOPS_4152*`) inside that agency's `JD_FILES/UN_<ORG>/`. Match the VID as a TOKEN, not a substring — `WFP_JR123666` contains `1236`, so a bare-numeric glob yields another posting's URL and deadline. Print the resolved filename — the FULL path or a glob-able fragment, never a display-truncated basename: a 60-char ellipsized name fed back as a literal path raises `FileNotFoundError` and reads as "the JD was never scraped". The header block inside the file (`**URL:**`, `**Apply Before:**`, `**Scraped:**`) is then the authority for the live links used by the verification pass.

**CANONICAL OUTPUT LOCATIONS — NO RANDOM ROOT WRITES (user mandate 2026-09-09).** Workdir root keeps ONLY: `UN-VACANCIES-TRACKER.txt`, `UN-VACANCIES-ARCHIVE.txt`, `score_all.py`, `batch_score_all.py`, `batch_score_contextual.py`, `all_jd_deadlines_broad.json`, plus `JD_FILES/ scripts/ logs/ references/ BACKUP/` dirs.
- Per-portal logs, Broad_SCAN_REPORT_*.json, SCORING_SESSION_*.md, scan_session_info* → `logs/`; new utility scripts → `scripts/`; intermediate state → `BACKUP/`; JD extracts → `JD_FILES/{AGENCY}/`.

## 🚨 BACKUP RULE — ABSOLUTELY MANDATORY
**BEFORE ANY WRITE to tracker or archive: backup first.**
```bash
mkdir -p "~/Downloads/DATA_REPOSITORY/WORKDIR/BACKUP"
DATE=$(date +%Y%m%d_%H%M)
cp .../UN-VACANCIES-TRACKER.txt ".../BACKUP/UN-VACANCIES-TRACKER_BACKUP_${DATE}.txt"
cp .../UN-VACANCIES-ARCHIVE.txt  ".../BACKUP/UN-VACANCIES-ARCHIVE_BACKUP_${DATE}.txt"
```
Verify backups exist and are non-zero. **Then, in the same call, build the cross-file VID sets and keep them in hand for the entry gate below — no Vacancy ID may sit in both tracker and archive, and every NEW find is tested against the ARCHIVE set before it is written** (this is the only thing that stops an applied role re-entering the open table on a re-advertisement).

**Shell `cp`/`mv`/`rm` are approval-gated in this environment — a bare `cp` stops the call and costs a round.** Do the backup with the venv python instead, in the SAME call as the tracker/archive read:
```bash
~/.venv/bin/python3 -c "import shutil,datetime,os; ts=datetime.datetime.now().strftime('%Y%m%d_%H%M'); os.makedirs('BACKUP',exist_ok=True); [print(shutil.copy2(f, f'BACKUP/UN-VACANCIES-{t}_BACKUP_{ts}.txt')) for f,t in [('UN-VACANCIES-TRACKER.txt','TRACKER'),('UN-VACANCIES-ARCHIVE.txt','ARCHIVE')]]"
```

## LIVE TRACKER FORMAT (measured 2026-09-12 — ANCHOR-based parsing, not fixed columns)
```
================================================================================
UN VACANCIES TRACKER — Full JD Scoring
Generated: YYYY-MM-DD | Last cleanup: YYYY-MM-DD | Last scan: YYYY-MM-DD
================================================================================

🔴🟠🟡🟢 OPEN APPLICATIONS — Sorted by Deadline (Earliest First)
#    Organization           Position Title                               Deadline       Score      Vacancy ID                    Applied
--------------------------------------------------------------------------------------------------------------------------------------
1    World Bank            Lead Digital Specialist, Pretoria (DAEDU)     2026-09-16     🔴 85      WB_38176                      NO
--------------------------------------------------------------------------------------------------------------------------------------
```
**🚨 ROWS ARE HISTORICALLY HETEROGENEOUS (measured 2026-09-12):** existing rows range
139–147 chars; deadline anchor sits at col 81–85, score emoji at col 96–100, vid at
col ~110–118, NO/YES at col 136–140. Different historical builders used different
padding (old 44/16/29/8 spec vs current 47/15/30/7). **NEVER bulk-normalize row
widths — re-padding existing rows risks misaligning titles and deadlines.
ALWAYS parse with anchor regexes** (deadline `2026-\d\d-\d\d|TBD|Open`, score
`[🔴🟠🟡🟢🔵] \d{2}`, vid `(\S+)\s+(NO|YES)\s*$`), never blind fixed indices.
- **Canonical NEW-row builder (matching live recent rows):** `#` 5 · org 22 ·
  title 47 (truncate at 47 with `…` when longer than 47) · deadline 15 ·
  score 10 (`emoji space NN`) · vid 30 · applied 7 (`NO`/`YES`) = **136 CELLS /
  135 codepoints** (the score emoji renders 2 cells but is 1 codepoint — never pad
  it by codepoints). Separator lines in the file are **136 dashes**. Build with
  `ljust`/`[:n]` padding; `scripts/align_tracker_columns.py` (135 codepoints /
  136 cells, refuses to write on any mismatch) is the final authority.
- Score emoji bands (matching engine v7.0.0 + live tracker): 🔴 85–100 · 🟠 75–84 · 🟡 65–74 · 🟢 50–64 · 🔵 0–49.
- Sort: deadline ascending; roster/rolling at bottom; stable sort for equal deadlines.

**Build rows with explicit padding:**
```python
def make_row(e):
    num = str(e['num']).ljust(5)[:5]
    org = e['org'].ljust(22)[:22]
    title = e['title'].ljust(47)[:47]
    dl = e['deadline'].ljust(15)[:15]
    score = e['score'].ljust(10)[:10]
    vid = e['vid'].ljust(30)[:30]
    applied = ('YES' if e['applied'] else 'NO').ljust(7)[:7]
    return f"{num}{org}{title}{dl}{score}{vid}{applied}"
```
**KEY-NAME GOTCHA:** `align_tracker_columns.parse_row()` returns the deadline under key **`dl`** (keys: `num/org/title/dl/score/vid/applied`), NOT `deadline` — the `make_row` sketch above uses `e['deadline']` illustratively. Sorting or rebuilding on a `parse_row()`-derived dict with `e['deadline']` raises `KeyError: 'deadline'`; the write aborts before touching the file (tracker stays safe) but it costs a round — use `e['dl']`. The same parser returns **`num` as an int**, so `e['num'].strip()` raises `AttributeError: 'int' object has no attribute 'strip'` — wrap it: `str(e['num'])`.
Pitfall (2026-08-03): parsers using the old 134-char spec (title=44, dl=16, vid=29) yield 0 rows on the live file — always measure boundaries from the live anchor regexes: dl=`2026-\d\d-\d\d|TBD|Open`, score=`[🔴🟠🟡🟢🔵] \d+`, vid at col 99, applied at col 129.

## 🚨 COLUMN ALIGNMENT — MANDATORY ON EVERY TRACKER WRITE (2026-09-13 mandate)
The tracker renders in monospace (TextEdit plain mode / Terminal); every field
must sit at its exact CELL column on EVERY row. Misaligned rows are a hard
failure. Enforce with `scripts/align_tracker_columns.py` v2 (WORKDIR/scripts/;
also at /tmp): rebuilds every data row cell-aware to 135 codepoints / 136
CELLS, refuses to write on ANY unparseable row or data mismatch, re-verifies
the written file. Run AFTER every tracker write:
`~/.venv/bin/python3 scripts/align_tracker_columns.py`
(default path = WORKDIR/UN-VACANCIES-TRACKER.txt).

**CELL-AWARE padding — the emoji trap:** score emojis (🔴🟠🟡🟢🔵) render TWO
cells wide in macOS monospace fonts. Codepoint padding leaves every column
right of Score visually off by one (2026-09-13 incident: v1 aligner passed
len==136 but TextEdit showed shifted columns). v2 pads the score field to 10
CELLS (for `emoji NN`: 2+1+2 codepoints + 5 pad = 9 codepoints), so every
data row = 135 codepoints / 136 cells == header width. Layout (cells,
0-indexed): num 0-5 | org 5-27 | title 27-74 | deadline 74-89 | score 89-99 |
vid 99-129 | applied 129-136. In codepoints (emoji field starts col 89): dl
[74:89], score [89:98], vid [98:128], applied [128:135], len==135. Header and
separators are 136 chars/136 cells (no emoji). NEVER pad emoji fields by
codepoints — count 2 cells per emoji (helpers: `scripts/align_tracker_columns.py`
`vwidth()`).

## UN-VACANCIES-ARCHIVE.txt format
```
================================================================================
ARCHIVED: YYYY-MM-DD | APPLIED: YES / NO (EXPIRED)
Organization: [org]
Title: [full title]
Vacancy ID: [id]
Deadline: [deadline]
Score: [score]
================================================================================
```

## Execution sequence per scan session (do NOT skip steps)
1. **Date check (1 call):** `terminal: date +%Y-%m-%d` — store for expiry comparison.
2. **Read tracker + archive, backup both (terminal + venv python):** extract all VIDs into a set for dedup. NOTE: `execute_code` is FORBIDDEN for these file operations (sandbox-isolated FS) — use `terminal` with the venv python or `read_file`/`write_file`.
3. **LIVE DEADLINE VERIFICATION (MANDATORY):** for every remaining-open and every new entry, verify the deadline LIVE today (curl batch first; browser only for JS-rendered portals; UNOPS via Avature JobDetail URL). Classify VERIFIED | CORRECTED | EXPIRED (→ archive) | ROLLING (genuine TBD confirmed live). Never write a row whose deadline was not verified today — this step exists because unverified TBD rows let 13 expired WB vacancies sit OPEN (2026-08-21 incident). **A scan does NOT refresh the rows already in the tracker** — every `run_*.py` dedup gate skips ids whose JD file is already on disk, so this pass is the ONLY thing that revalidates the EXISTING open rows and it must cover them, not just the new finds. Per-portal routes: `references/deadline-formats-and-audit-protocol.md` → `## Carried-over OPEN rows`. **Read it BEFORE building the batch** — its fallbacks (IAEA last ISO token, WIPO last `DD-Mon-YYYY`, ECB/CSOD/ICMPD raw-HTML slice) save a round each. Run the curl-able part DURING the scan's browser waves (it is the prep work CALL-BUDGET rule 5 asks for); DEFER the Camoufox-rendered set (UNOPS) until the waves finish — both share one Camoufox pool that dies after ~10–15 tab operations.
4. **Expired cleanup:** deadline < today AND not APPLIED → move to archive (`APPLIED: EXPIRED`), remove from tracker, renumber; **any `APPLIED: YES` → archive regardless of deadline** (the applied-cleanup half is NOT optional — do BOTH halves in the same session, in the same write). Rebuild summary table after removals. Run the applied+expired move through the run-ready copy already in the WORKDIR — `cd "$WORKDIR" && ~/.venv/bin/python3 scripts/archive_applied_rows.py` (empty `REMOVE_VIDS` = every APPLIED row; it prints its own PASS/FAIL checklist and does backup → aligned write → renumber → verify in one pass). Fallback if that copy is missing: `vacancy-tracker-maintenance` → `templates/archive_applied_rows.py`. Never hand-roll the sweep. For a standard applied sweep the template is run-ready: no adaptation needed, and it prints its own PASS/FAIL checklist. Skipping the applied half leaves applied rows ageing in the live table and is a recurring miss (2026-09-26).
5. **Report urgent deadlines** (within 48h) before scanning new portals.
6. **Camoufox health (1 call):** `curl -s http://localhost:9377/health` — if no `"ok":true`, start via camoufox-ops: `launchctl kickstart -k gui/$(id -u)/com.hermes.camoufox` (or `/opt/homebrew/bin/camofox server start --port 9377`), seed a tab, re-check once; still failing → report "CANNOT SCAN — Camoufox down", deliver Phase 0–4 results only.
7. **Run per-agency scripts (1–2 calls each, 8 portals max):** `~/.venv/bin/python3 ~/Downloads/DATA_REPOSITORY/WORKDIR/scripts/run_{portal}.py` via `terminal(background=true, notify_on_complete=true)`; a single portal can be waited on with `process(action="wait", timeout=120)`. **For the full 28-portal wave (`run_broad_scan.py`) do NOT sit in a wait/poll loop** — launch it background+notify, do the curl-able carried-over verification while it runs, then yield to the completion event. Check output: JD files in JD_FILES/{AGENCY}/ → proceed; error → "SKIPPED"; 0 new → valid.
8. **Score manually** per PART 4 (engine v7.0.0, 8-parameter, one-by-one, full JD required).
9. **Write tracker ONCE** via venv python `Path().write_text()` (fully rebuilt content: summary table + entries sorted; write once; `sync`; verify `wc -l`).
10. **Deliver the report** (mandatory, exact format below).

## Scan report format (MANDATORY — deliver even if interrupted)
```
UN JOBS SCAN REPORT — {DATE}
SCAN SUMMARY: Date | Camoufox status | Tracker entries before/after | New entries | Expired moved | Urgent (48h)
AGENCIES SCANNED: | # | Agency | Script | Status | New JDs | New Tracker Entries | Notes |
AGENCIES NOT SCANNED: | # | Agency | Reason | (rotation / SKIPPED — error / timeout)
NEW ENTRIES ADDED TO TRACKER: | # | Vacancy ID | Agency | Title | Grade | Location | Deadline | Score | Color |
SCORED AND DISCARDED (full JD + final score + one-line reason; a documented discard IS the scoring outcome): | # | Vacancy ID | Title | Deadline | Raw → final (cap) | Reason |
EXPIRED ENTRIES MOVED TO ARCHIVE: | # | Vacancy ID | Agency | Title | Deadline | Reason |
URGENT DEADLINES (within 48 hours): | # | Vacancy ID | Agency | Title | Deadline | Days Left | Score |
BLOCKED / FAILED SOURCES: list portal + specific error
END OF REPORT
```
Rules: AGENCIES SCANNED lists every portal actually run; AGENCIES NOT SCANNED lists every queue portal skipped WITH reason; "New JDs" = .md files created in JD_FILES/{AGENCY}/; session interrupted → mark remaining "NOT SCANNED — session interrupted".

## 🚨 SECTION-MEMBERSHIP IS BY ROW DATUM, NOT BY FILE POSITION (2026-09-20)
Rebuilding the tracker by re-parsing rows out of the file and re-sorting them can silently move a row between sections: the ITU roster (VID `ITU_935798155`, deadline `2026-12-31`) carries a REAL DATE, so any `dl != 'TBD'` test pushes it into OPEN APPLICATIONS and duplicates it in ROSTER. Always classify section membership from the VID set, not from the deadline value:
```python
ROSTER = {'ITU_935798155', 'UNITAR_60', 'UNITAR_356'}
openr   = [e for e in rows if e['dl'] != 'TBD' and e['vid'] not in ROSTER]
rolling = [e for e in rows if e['dl'] == 'TBD' and e['vid'] not in ROSTER]
roster  = [e for e in rows if e['vid'] in ROSTER]
```
Then renumber SEQUENTIALLY across openr+rolling+roster (a per-section renumber produces duplicate numbers like `33` twice and gaps like `35` after `31`). Verify with `awk '/^[0-9]/ {print $1}'` → must read `1 2 3 … N` with no repeats, and check every section's row count against the `Total:` summary line.

## Tracker section renumbering & aligner org dictionary (2026-09-20)
- `scripts/align_tracker_columns.py` REFUSES to write any row whose Organization is not in its `ORGS` list — `Intl Seabed Authority` was missing and blocked a valid row. When adding a new employer, extend `ORGS` in the SAME change; the failure mode is `REFUSING TO WRITE — unparseable rows`.
- Do NOT hand-assemble padded rows with ad-hoc slicing. Import the aligner as a module and use its own `parse_row()` / `build_row()` / `HLINE` / `SEP` so the parser and the writer can never disagree:
```python
import importlib.util
spec = importlib.util.spec_from_file_location("al", "scripts/align_tracker_columns.py")
al = importlib.util.module_from_spec(spec); spec.loader.exec_module(al)  # main() not run
e = al.parse_row(line); new = al.build_row(e)
```
- Pass the FULL untruncated title to `build_row()` — it applies its own >47-char truncation with `…`. Pre-truncating the title to 47 chars yourself produces a row whose final visible character is sliced mid-word with no ellipsis, which reads as corruption on review.
- Restore from `BACKUP/UN-VACANCIES-TRACKER_PREWRITE_*` before each rebuild attempt; a half-mangled rebuild written to the live file wastes a full cycle.

## Tracker corruption recovery
Canonical corruption signature: file balloons (82 entries ≈ 97 lines → 238+), broken VIDs (`IMF_IMF_26_R9271_Da`, `NICEF_593542`), titles merging into deadlines, sort lost, duplicate VIDs → execute the 9-step recovery in `references/tracker-corruption-recovery.md` (diagnose → quarantine to `BACKUP/` → restore best backup → re-sort → verify → clean up).

## WORKDIR hygiene — orphan cleanup protocol (user mandate 2026-09-09)
When another agent left clutter: full inventory (`find "$WORKDIR" -maxdepth 5 -not -path '*/BACKUP/*'`), snapshot first (`rsync -a --exclude='BACKUP' ... BACKUP/SNAPSHOT_$(date +%Y%m%d)_CLEANUP/`), then:
- **Keep:** tracker, archive, JD_FILES/ (entire), scripts/ (entire — even unreferenced, called dynamically), BACKUP/ (protected — NEVER touch), logs/ within 14-day window.
- **Move to BACKUP/:** stray root `*.json` (except all_jd_deadlines_broad.json), `SCORING_SESSION_*.md`, `scan_session_info*`, `FULL_SCAN_REPORT_*.md`, `ORCHESTRATED_SCAN_PLAN_*.md`, `phase0_kept_rows*.json`, `STATE/`, `ROSTER/`.
- **Move to scripts/:** stray root `*.py` not in the 3-script keep list (e.g. `phase0_cleanup_*.py`).
- **Delete:** root `.DS_Store`, `__pycache__/`, logs older than 14 days:
  `find logs -type f \( -name "*.log" -o -name "*.out" -o -name "*.json" \) -not -newermt "$(date -v-14d +%Y-%m-%d)" -delete` (macOS date syntax).
- Logs live ONLY in `logs/` — legacy `scan_logs/` was consolidated 2026-09-09; if it reappears, merge and rmdir.
- Verify root shows only the 7 essential files + the 5 directories.

---

# PART 4 — SCORING (MANDATORY: MANUAL, ONE-BY-ONE, FULL JD ONLY)

**The user's standing mandate: NEVER batch/keyword/automated scoring.** Every vacancy is scored MANUALLY from the FULL JD against CV_REPOSITORY_DATABASE.md. Batch scripts may only identify new files — they may never produce scores for the tracker.

1. **Load the scoring engine:** `skill_view(name='vaccancy-compatibility-scoring-engine')` — v7.0.0 is the authority (this skill's older v5.0/7-parameter text is STALE — engine wins).
2. **Load the CV repository:** `skill_view(name='cv-repository')` — that is a SIBLING SKILL, not a file under this skill's `references/`; do not go looking for `references/cv-repository`. **Authoritative path: `~/CV_REPOSITORY_DATABASE.md`** — do not guess other locations. **Resolve it with a `stat` on the canonical path FIRST** — `stat -f "%z bytes %Sm" <path>` answers instantly, and because the filename is authoritative it is almost always the answer. Do NOT open with `find ~ -maxdepth 6 …`: a home-wide walk descends `~/Library`, iCloud caches and backups and burns the entire 180s tool timeout to re-find a file already at the canonical path. Only if `stat` reports nothing, fall back to a PRUNED search — `find ~/Desktop ~/Documents -name 'CV_REPOSITORY_DATABASE.md' -not -path '*/OLD*' -not -path '*/BACKUP*'` (the `OLD`/`OLD CV`/`.bak_*` copies live beside it and are stale). **Pre-flight the content read before the scoring pass:** the master DB is a cloud-synced Desktop file where `ls`/`stat` return size and date even when the bytes are not local — `read_file`/`head`/`shutil.copy2` then block until the tool timeout (one undownloaded DB burned 420s per `read_file` attempt). Probe with a bounded read and confirm the content actually arrived, e.g. venv python `signal.alarm(25)` + `open(p).read()` then print `len(t)` and the `Repository version:` line; a multi-hundred-KB char count proves the read. **macOS has no `timeout` binary** (`timeout: command not found`) — do not wrap the probe in it; use the python alarm, or `gtimeout` if coreutils is installed. If the probe hangs or errors, stop and ask User to materialise the file (Finder → Download Now, or open it once) — never retry `read_file` and never score without the repository.
3. **Full JD required — NON-NEGOTIABLE:** never score from title, URL slug, or short description. Truncated/empty JD → re-extract with Camoufox REST API (longer waits 25s+, `document.body.innerText` not `outerHTML`). Only score a complete JD.
4. **Engine arithmetic (8-parameter):** `P1 (__/40) + P2 (__/15) + P3 (__/10) + P4 (__/10) + P5 (__/8) + P6 (__/7) + P7 (__/5) + P8 (__/5) = FIT_SCORE __/100` — write the explicit arithmetic in the scoring record.
5. **Fit verdicts (engine §12):** 85–100 EXCELLENT · 75–84 STRONG · 65–74 CREDIBLE/SELECTIVE · 50–64 BORDERLINE · 0–49 WEAK.
6. **Mandatory-gap caps (engine §10):** apply the lowest applicable cap after raw arithmetic (no central functional overlap → 39; 2+ mandatory GAPs crit 2–3 → 49; central language absent → 49; non-waivable degree/licence absent → 49; one decisive mandatory GAP crit 3 or one important crit 2 → 64). Report raw score, cap trigger, final score.
7. **Application decision (engine §14):** legal FAIL → DO_NOT_PURSUE; preference DO_NOT_PURSUE → DO_NOT_PURSUE; legal UNKNOWN / preference CONFIRM_WITH_USER / decisive user input needed → HOLD; 85–100 → PRIORITY_APPLY; 75–84 → APPLY; 65–74 → SELECTIVE_APPLY; <65 → normally DO_NOT_PURSUE.
8. **Tracker emoji = fit band:** 🔴 85+ · 🟠 75–84 · 🟡 65–74 · 🟢 50–64 · 🔵 <50.

**Entry gate — what earns a row during a SCAN session (vs. a scoring-only request).**
Five tests, all mandatory: legal `PASS` · in-profile lane (ICT / digital / data /
infrastructure / telecom / programme-leadership) · deadline live-verified today ·
application decision `SELECTIVE_APPLY` or better (fit ≥ 65 — engine §14/§17) · **the
VID is in NEITHER `UN-VACANCIES-ARCHIVE.txt` NOR the tracker**. Build the archive VID
set BEFORE the first row is written and test every new find against it (venv python,
set intersection — an `awk`/positional pipeline mistakes the `Applied` column for the
VID and answers nothing). A `run_*.py` dedup gate only skips ids whose JD file is on
disk, so an **already-applied vacancy regenerates as a fresh JD whenever the posting
is re-advertised or its deadline is extended** — rescraped, rescored, and about to be
written as `NO` into the live table it was deliberately removed from. An archive hit
is a **documented discard** (`ALREADY APPLIED — archive deadline superseded by extension
YYYY-MM-DD` in the report), never a new row and never a silent drop. The fit
band then picks only the emoji. **A sub-65 role is a documented discard, not a row:**
the 🔵 rows already in the file are historical, not a licence to add more, and a row
needs an application decision the engine authorises writing. **A direct "start tracking" instruction from User overrides the sub-65 rule:** write the row at its true band with `NO`, keep the flags, and say why it sits below the gate. The engine's `TRACKER_WRITE = false` default governs
scoring-only requests; a scan session's standing authorisation covers rows that clear
the four tests. **A preference trigger is a FLAG, not a silent drop:** when a ≥65-fit
role trips one (below-P-3/associate level, hands-on engineer, consultancy with no
stated rate), write the row AND report the trigger so User can overrule — omitting a
strong find quietly is the failure the NEVER-DROP mandate exists to prevent. **HOLD disambiguation:** a HOLD consisting ONLY of such a preference trigger (hardship duty station, roster/EOI pipeline, no stated rate, narrowing scope) still earns the row at fit ≥65 — this flag rule overrides the engine's PURSUE requirement for scan sessions; a HOLD caused by the fit band itself (raw→cap <65) or by legal/decisive-user-input uncertainty does NOT earn a row. A row
that fails a legal gate (national-only, WB Local Recruitment, expired) never enters;
report it in the scan report instead.
9. **Do NOT delegate scoring to subagents** — they cannot reference the engine correctly.
10. **Current-work override check:** before finalising, check whether User's current work (Olivia Education, Hermes) covers role functions not in the CV database.

## Exclusion rules (apply BEFORE scoring)
| Filter | Match criteria | Action |
|---|---|---|
| Nationals-only | "nationals only", "national position" | EXCLUDE only if required nationality ≠ SR AND ≠ CZ (User: Serbian + Czech/EU dual) |
| Local recruitment | World Bank "Local Recruitment" — detect by grepping the live CSOD requisition page (see `references/deadline-formats-and-audit-protocol.md` → WB section) | EXCLUDE |
| Ukraine | Location contains "Ukraine" | EXCLUDE |
| Internships / Traineeships | "Intern", "Traineeship" | EXCLUDE |
| Volunteers | "Volunteer" in title/contract | EXCLUDE |
| Junior | "Junior", "L1-Junior" | EXCLUDE |

Exception: Serbia duty station = PASS; EU/Schengen = PASS (EU citizenship). NEVER exclude Serbian-national positions.

**Run the WB recruitment-type check on NEW finds BEFORE scoring — not only on carried-over rows.** World Bank ITS technical roles are frequently **Local Recruitment** at their duty station: one wave's entire new WB technical set (Solutions Architect ×2, AI Solutions Officer, Procurement Category Manager–Technology, at Chennai / Washington DC) was Local Recruitment → legal FAIL, so an otherwise strong AI/agentic fit was moot. Grep the live CSOD requisition page for `Local Recruitment|International Recruitment` first; discovering a legal FAIL after a full P1–P8 pass is wasted work. Read the closing date off the SAME page load (`Posting End Date|Closing Date`), so one visit covers both the legal gate and the carry-over verification check.

**Apply the same pre-check to LANGUAGES and GRADE — both can void a whole scoring pass.** Read the JD's mandatory-language line and the stated grade/level BEFORE the P1–P8 pass. ICRC global-hub and field roles routinely state `English and Spanish proficiency are a must`, and **Geneva HQ head-of-function posts ROUTINELY but NOT universally demand `excellent command of English and French` — French mandatory, not an asset**; this is a tendency to TEST per post, not a discard rule: some Geneva ICT posts (WIPO P4 pattern) list English-only under Language (Essential) with French only under Desirable, so read that posting's own Language block before invoking the cap; the engine's `central mandatory language absent → cap 49` then overrides everything else, so a perfect Belgrade-duty-station, in-lane, local match still lands at 🔵 49. Confirm (a) mandatory languages vs CV (EN fluent, SR native, RU fluent — never infer another language from geography), (b) grade (ICRC: B3 ≈ P-3 is the professional floor, but a C-band label alone is not disqualifying — a C2 shared-services manager post can demand 15–20 years and lead 20–25 staff, so judge on stated scope; WIPO/UNICEF P-2 and a WB `Grade: GF` cell are below the P-3 floor), (c) recruitment scope, (d) **hard tool/credential tokens** (one CV grep — see `references/triage-gates-and-portal-checks.md`), then score only candidates that can hold a row. Cost of skipping this: one full 8-parameter pass per role that a single sentence had already capped. The four header/table tokens that void the most rows: `Vacancy Type: Internal candidates only`; `Who can apply?` followed by a restricted population (central-bank/ECB staff only, for example); `Up to N years of professional experience` (a traineeship or entry ceiling that excludes a long career even when the title reads senior — check the contract type is not `Traineeship` and the pay is not a stipend); and the language table's `<Language> Fluent Required` rows (a required French or Spanish is a cap-49 language gap, never an asset).

---

# PART 5 — PROTOCOLS, TECHNIQUES, PITFALLS

## 📆 DEADLINE PROTOCOL — MANDATORY (2026-08-21)
**⛔ NO UNVERIFIED DEADLINES. EVER. NO EXCEPTIONS.** A deadline enters the tracker only if extracted from the LIVE portal that day (or revalidated live that day). TBD = "confirmed rolling/roster on the portal TODAY", never "not checked". Unverifiable → queue the verification + flag in the report. Two enforcement points: (1) BEFORE writing any new/updated row; (2) AFTER scanning, re-verify every carried-over/TBD row (VERIFIED | CORRECTED | EXPIRED | ROLLING). Reference with per-portal formats + audit procedure: `references/deadline-formats-and-audit-protocol.md` (mandatory reading before finalizing a scan report). Origin: 2026-08-21 — 13 World Bank TBD rows sat OPEN while already expired.

## CONTEXTUAL PRE-FILTER — Scrape FIRST, Disqualify LATER
Per-agency scripts import `scripts/broad_scan_keywords.py` (`is_broad_relevant_title(title)`, `is_broad_relevant_full(title, body)` — 2 args, 200+ title keywords, 100+ body keywords). 10 career contexts: ICT/Tech core, Telecom/Infrastructure, AI/ML/Agentic, Education/EdTech, UN/Intl Dev, Government/Public Sector, Healthcare/HealthTech, Finance/FinTech, Enterprise IT, Transit/Smart City. Hard-reject at pre-filter (`\b` boundaries): intern, stagiaire, volunteer, unpaid, nutrition, agricultur, medical, doctor, nurse, teacher, hr, logistics, supply chain.

## Camoufox essentials
- Server (FULLY ARM64 since 2026-09-17): launchd agent `com.hermes.camoufox` → `/opt/homebrew/bin/camofox server start --port 9377`. Health: `curl http://localhost:9377/health` — initial `browserConnected: false` is NORMAL; create a tab first, then re-check. Crashes after ~10–15 tab operations → restart between portals. The old /usr/local x64 stack is deleted — never reference it.
- REST API rules: **every tab operation is TAB-SCOPED — the tab id is a PATH segment, never a body field.** `POST /tabs` body `{userId, sessionKey, url}` → returns `{"tabId": ...}`; `sessionKey` is REQUIRED alongside `userId` (omitting it answers `{"error":"userId and sessionKey required"}`). Then `POST /tabs/{tabId}/evaluate` body `{expression, userId}` and `POST /tabs/{tabId}/navigate` body `{url, userId}`. A flat `POST /evaluate` answers `Cannot POST /evaluate` — there is no root-level evaluate route. `evaluate` uses `expression` (not `script`); `snapshot` → `userId` as query param (accessibility tree, NOT raw HTML); `/text` endpoint does NOT exist; some URLs fail on tab creation → create with example.com first. Closing a tab with `DELETE /tabs/{id}?userId=…` answers HTTPError (no documented close route) — swallow the error, but note that tabs then accumulate against the ~10–15-tab-operation crash budget, so restart the server before a long sequential verification batch.
- **`evaluate` expression + JSON escaping:** build the tab/evaluate request body in Python (`json.dumps`) — a hand-written curl `-d` whose JS expression contains a backslash-heavy regex (e.g. `/Posting End Date[\s\S]{0,40}/`) fails with `{"error":"Bad escaped character in JSON at position N"}` and the check yields nothing. Inside the expression prefer plain string ops (`indexOf` / `slice`) over backslash regex; return the sliced substring and parse it in Python. Re-issue against a tab id already open instead of creating a fresh tab (preserves the ~10–15-tab crash budget).
- **Pre-scan probe — run this skill's `scripts/camoufox_prescan_probe.sh` (`bash <skill_dir>/scripts/camoufox_prescan_probe.sh`) instead of ad-hoc curl probing.** It starts a dead server itself and does the real tab create → evaluate → delete round-trip, printing a pass/fail verdict. Run it FIRST — a separate start+health round is wasted, and a FOREGROUND command containing `&` is rejected by the harness, so never hand-launch with `… server start … &` (use the probe or `background=true`).
- **JS-rendered deadline batch — run this skill's `scripts/verify_posting_deadlines.py`.** `python3 <skill_dir>/scripts/verify_posting_deadlines.py --anchor "Posting End Date" <url> […]` opens each URL in its own tab, waits for the render, reads `document.body.innerText` and prints the text after the anchor. It replaces the hand-built tab-create/evaluate heredoc for the UNOPS/Avature and CSOD set; keep a run to ≤6 URLs against the ~10–15 tab-operation crash budget. Portals that answer plain curl (INSPIRA API, UNICEF detail, UNESCO detail, ICRC detail, ICMPD detail, Workday cxs, ECB talent.ecb.europa.eu JobDetail (`Closing date`, then slice 400–500 chars of RAW HTML and take the first `DD.MM.YYYY` — ECB's gap is the widest of the set, so `Closing date.{0,120}` matches the bare label and prints no date at all, which reads as "no deadline" on a live posting), World Bank CSOD `Closing Date:` label — `ValidThrough` is exactly +1 day and must not be the source) belong in the batched HTTP pass — do not spend a tab on them.
- Full-JD extraction: 25s JS render waits for PageUp/Taleo SPAs; use `document.body.innerText` (NOT outerHTML — footer/nav boilerplate causes ICT false positives); `execute_code` sandbox blocks localhost HTTP — run via `terminal` only.
- Portal URLs: WHO `careers.who.int/careersection/ex/jobsearch.ftl` · UNICEF `jobs.unicef.org/en-us/list` (not careers.unicef.org) · ICRC `careers.icrc.org/go/All-Jobs/3807301/` · WTO `wto.wd103.myworkdayjobs.com/External` (Workday, not SmartRecruiters) · UNESCO detail `careers.unesco.org/job/<slug>/<numericJobId>/` (plain curl, full JD).
- Playwright 1.60 shim: verify `/opt/homebrew/lib/node_modules/camofox-browser/node_modules/playwright-core/lib` (old /usr/local path DELETED in the 2026-09-17 ARM64 migration) — `node -e "console.log(typeof require('./browserServerImpl.js').BrowserServerLauncherImpl)"` → `function`. Missing shim → `browserConnected` stays false, tab creation 500s. (venv-side shim copy is absent — the npm-side copy suffices; server E2E-verified working 2026-09-17.)
- Python server.py null-proxy patch: in `<venv>/lib/python3.x/site-packages/camoufox/server.py`, after `config = launch_options(**kwargs)`: `if config.get('proxy') is None: del config['proxy']`.
- Serverless alternative: `from camoufox import Camoufox; with Camoufox(headless=True) as b: page=b.new_page(); page.goto(url); page.wait_for_load_state("networkidle", timeout=15000); page.inner_text("body")` via venv python.
- Restart: `launchctl kickstart -k gui/$(id -u)/com.hermes.camoufox` (fallback: kill -9 $(lsof -ti :9377) then `/opt/homebrew/bin/camofox server start --port 9377 &`); verify health shows `browserConnected:true`, then seed a tab. **A kickstart answering `Could not find service "com.hermes.camoufox" in domain for user gui: 502` means the launchd agent is not installed, not that Camoufox is broken — skip the retry and launch the binary detached: `(nohup /opt/homebrew/bin/camofox server start --port 9377 > /tmp/cf.log 2>&1 </dev/null &)`.** `browserConnected:false` before the first tab is normal; prove the stack with `scripts/camoufox_prescan_probe.sh`, never with health alone.
- **Start it detached when the direct launch does not return:** `osascript -e 'do shell script "nohup /opt/homebrew/bin/camofox server start --port 9377 >/tmp/cf.log 2>&1 &"'` returns immediately while the daemon keeps running, so the server survives the agent turn; a bare foreground `camofox server start` hands off to a daemon and the launching call can sit until its timeout. Confirm with ONE `/health` poll — `browserConnected:false` stays normal until the first tab is created.

## INSPIRA API (no browser)
`POST https://careers.un.org/api/public/opening/jo/list/filteredV2/en` — JSON body returns full jobDescription HTML + metadata; no auth, no Cloudflare. **macOS SSL fix:** `ssl._create_default_https_context = ssl._create_unverified_context` at script top (patched into run_inspira_v4.py 2026-06-03).

**Batch deadline-verification recipe (one pass covers every carried-over UN_ row):**
```python
body = {"filterConfig": {"keyword": "", "jn": [], "jf": [], "jc": [], "jle": []},
        "pagination": {"page": page, "itemPerPage": 100, "sortBy": "startDate", "sortDirection": -1}}
# headers: Content-Type: application/json, Accept: application/json,
#          Referer: https://careers.un.org/jobopening?language=en, browser User-Agent
```
- **Response envelope (verified live 2026-10-13):** the parsed JSON body carries TOP-LEVEL keys `status`, `message`, `data` — there is NO `result` wrapper. Read `d["status"]` (must be `1`, else it is an error envelope, not data); rows live at `d["data"]["list"]`; the API's own reported total is `d["data"]["count"]`. A `d["result"][...]` or a `d["data"]["jobs"]` lookup yields nothing WITHOUT raising, which falsely reads as "nothing open / everything expired" and will archive live vacancies.
- Loop `page` 0..N until a page returns fewer than 100 rows. Compare `d["data"]["count"]` (reported total) against `len()` of what you enumerated — a healthy run is close (a small shortfall is normal dedup by `jobId`).
- Deadline = `endDate[:10]` MINUS 1 day. **Absence from the enumeration is NOT by itself proof of expiry:** when `enumerated < reported count` in the same run, missing ids may simply be the pagination shortfall. Re-query the TITLE words (`filterConfig.keyword: "<title words>"`) before writing EXPIRED — a hit on the SAME jobId means the posting is live, so use that row's `endDate`−1; only a title query returning `count: 0` supports EXPIRED. Absent from the enumeration AND absent on a title query → EXPIRED today, regardless of endDate — **and still check for a re-advertised twin under a NEW jobId.** INSPIRA consultancies (`Category: CON`) are routinely reposted with the identical title and a later date; a keyword search on the numeric id returns `count=0` either way, so search the TITLE words. A live twin means the vacancy is still open: archive the old VID as SUPERSEDED and score the new id — never let the old number's absence cost you the posting. The reported-`count` vs enumerated shortfall is pagination/dedup noise, never evidence about one specific posting.

## Canonical file write + post-write verification
- Tracker writes: build the complete file in memory (venv python via terminal, or read_file+write_file), single `Path().write_text()`, then `sync` and `wc -l`. NEVER append-mode edits, sed/awk/patch on the tracker.
- Post-write checklist: line count ≈ N + header lines (~15); numbered rows == N; "MATCH ANALYSIS" absent; "Applied" present in header; every data row ends NO/YES; sort correct (deadline ascending, roster/TBD last); `sync` done; backup exists.

## Known pitfalls (operative — compress by rule, not by forgetting)
- **SmartRecruiters (OECD) advertises ONE role as TWO ads — FR and EN titles under different ids, same terms and closing date.** Score the role ONCE and write ONE row, reporting both VIDs as twins — two rows for one post double the table and misrepresent the market.
- **run_workday.py covers ALL Workday tenants in ONE invocation** — IMF, WFP, UNHCR and WTO — ending with `DONE: all tenants — IMF:n, WFP:n, UNHCR:n, WTO:n`. The orchestrator runs it once, with no argument; do NOT schedule it per agency. The per-agency argument form (`run_workday.py wfp`, `run_workday.py unhcr`) is for a targeted single-tenant re-scan only. A tenant absent from that DONE line means the tenant list itself changed — read the script, never assume the tenant was covered by another portal.
- **Workday cxs `jobPostingInfo.endDate` IS the closing date — never subtract a day from it.** The −1 day rule is INSPIRA-only (that `endDate` is a `...T03:59:59Z` timestamp with midnight-rollover grace); Workday returns a plain date that equals the portal's displayed closing date, so applying the INSPIRA rule silently dates every Workday row a day early. A carried-over row that disagrees with cxs `endDate` is a correction of that row, not a tracker fact (`references/verification-and-lane-screen-quirks.md`). Verify with ONE cxs detail GET built from the saved JD's `**URL:**` externalPath — `https://wd3.myworkdaysite.com/wday/cxs/wfp/job_openings/job/Rome-Italy/…_JR126593` and `https://imf.wd5.myworkdayjobs.com/wday/cxs/imf/IMF/job/USA-Washington-DC/…_26-R9936-1` both return `endDate` + `startDate`. Build that URL by hand from `references/workday-cxs-api-pattern.md` — lowercase tenant segment, branch on `/recruiting/` — never one generic regex over the browser path. The saved `**URL:**` carries a locale segment before it (`/en-US/recruiting/…`), so split on `/recruiting/` and rebuild `https://wd3.myworkdaysite.com/wday/cxs/<path-after>` — anchoring on `host/recruiting/` silently fails to match and the cxs check never runs **The WFP tenant host is `wd3.myworkdaysite.com`** — the `wd3.myworkdayjobs.com` spelling connection-refuses; read the tenant table at the top of `run_workday.py` rather than guessing. **`searchText` matches TITLES, not requisition ids**: `searchText: "R9936"` returns total 0 while `"STADS"` returns the row (a WFP req id only matched because `bulletFields` carries it). Recipe: `references/workday-cxs-api-pattern.md`.
- **Dedupe new finds against the ARCHIVE, not only the tracker (2026-10-27).** A re-advertised posting gets re-scraped as "new" because every `run_*.py` gate only checks files on disk. `UNICEF_596411` was archived `APPLIED: YES` (2026-10-20, deadline 2026-10-25), reappeared in the next wave with an extended deadline 2026-11-01, and was written back into the open table as `NO` until an archive grep caught it. Before writing any new row, grep BOTH files for the VID; an APPLIED row stays archived and never re-enters the live table.
- **UNDP Oracle HCM detail pages render only in a browser** — `estm.fa.em2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/job/<reqId>` in a Camoufox tab yields grade, contract, Apply Before and the full JD. The `hcmRestApi/.../recruitingCEJobRequisitionDetails` finder answers HTTP 400 on this tenant, so do not spend rounds on the API route.
- **ITU stub duplicates:** run_itu_v4.py saves ~700-byte stubs alongside full JDs for the same ID — post-scan dedup by job ID, keep the largest file.
- **camoufox_rest_scan.py saves LISTING pages, not detail pages** ("Current vacancies" filenames = listing dumps, delete; not usable for scoring). Use camoufox_fulljd_scraper_v2.py for full JDs (ICRC+UNICEF, 25s waits, does NOT cover WTO → use rest_scan v1's scrape_wto for WTO).
- **Found-during-scan must be saved in the same session:** extract full JD → JD_FILES → tracker, or flag with VID + reason (2026-06-13 UNICEF_593464 incident). Never mark a live-deadline vacancy as TBD.
- **UNICEF:** `run_unicef.py` must scrape `https://jobs.unicef.org/jobs/search?page=N` — the legacy `/en-us/listing/?page=N` 307-redirects there and the old `/en-us/job/<id>/` card links are gone, so an unpatched loop extracts 0 cards on page 1, stops, and still prints `No problems.` (a false clean scan, not a quiet market). Cards, census line, job-number recovery and URL-based dedup: `references/unicef-portal.md`. **A saved UNICEF `.md` is a shell until its body proves otherwise** — gate every file on `Minimum requirements:`/`To qualify` before the P1–P8 pass and never score a shell (it passes every keyword check while proving nothing); recover a missing body with ONE Camoufox tab reading `document.body.innerText`. Detail curl answers `HTTP 202` (AWS WAF challenge, EMPTY body) for some IDs — 202 is NOT "vacancy closed"; a 200 carries `<b>Deadline:</b> <span class="close-date">…`, so grep `'<b>Deadline:</b>.{0,120}'` rather than a bare `Deadline:` (nav/footer repeat the label with no value). When that span is absent at HTTP 200 too, `Closing at: <DD Mon YYYY> - <time> <TZ>` is the reliable value and appears in the plain curl body — one `re.search(r'Closing at:.{0,60}')` settles the check without a browser tab — see `references/deadline-formats-and-audit-protocol.md` (UNICEF row).
- **ICRC:** B3 ≈ P-3 is the professional floor, but do NOT drop a posting on the band letter alone. ICRC's C-band covers shared-services and national posts at the Belgrade Global Hub, and a C2 role there can state 15–20 years of experience and lead a 20–25-person data service line — scope the role from the JD, not from the label, and when the stated scope is senior, score it and report the band as a preference flag for User. Filenames `UN_ICRC_*`/`UN_UNICEF_*` → rename to `ICRC_*`/`UNICEF_*` for consistency.
- **ICRC and ICMPD deadlines are single-GET curl checks — do not spend a Camoufox tab.** ICRC: the `**URL:**` line of the saved JD (`https://careers.icrc.org/job/<slug>/<numericId>/`) returns HTTP 200 with the closing date as `deadline: Monday, 23 November 2026` — a TEXTUAL weekday date, NOT `DD/MM/YYYY`; tag-strip and slice ~200 chars after the first case-insensitive `deadline`, parse `D Month YYYY`. ALWAYS fetch that full slug URL: a self-composed bare numeric `…/job/<vid>/` answers 200 with a ~120 KB shell carrying NO deadline string, so 200 + no-match on a guessed URL is a URL fault, never a portal verdict. ICMPD: `https://careers.icmpd.org/Home/JobOpeningDetails?jobOpeningId=<id>` returns ~23 KB containing `Closing Date DD/MM/YYYY`. Both fold into the batched HTTP verification pass, so a Camoufox outage does not block them.
- **Never regex a tag-stripped page for a portal's deadline label — slice RAW HTML around the label instead; Taleo (IAEA/WIPO/WHO) prints an EMPTY label and keeps the dates in `!|!`/script metadata, so enumerate date tokens and take the LAST.** CSOD, ICMPD, UNESCO and ECB all place the value in the NEXT element behind a long `style=`/attribute blob, and CSOD additionally escapes the markup as `\u003c` / `\u003e` / `\r` / `\n` / `\t`; tag-stripping the whole body first collapses that blob into a gap wider than any sane quantifier, so `Closing Date[:\s]{0,10}(\d{2}/…)` answers NOT FOUND on a live posting and reads as "no deadline". Unescape → `find(label)` → slice 300–400 chars of raw HTML → strip tags on the slice. On CSOD that blank match is an artifact, and `ValidThrough` is exactly +1 day — corroboration only, never a correction. Recipe: `references/deadline-formats-and-audit-protocol.md`.
- **Emoji breaks positional parsing:** a single emoji is 1 Python string index but 4 UTF-8 bytes, shifting fixed column positions — parse relative to the emoji/field regexes, never blind fixed indices.
- **Archive vs tracker are NOT interchangeable** — "ARCHIVE" request never implies editing the live tracker; STOP/HALT/WRONG-FILE signals → halt immediately, restore from backup.
- **DIR not exists:** scraper `FileNotFoundError` → `mkdir -p WORKDIR/JD_FILES/UN_{AGENCY}` and re-run (only allowed retry).
- **Cookies ≠ empty content:** check for duties/responsibilities sections before discarding (cookie text can precede real JD).
- **Timezone:** IMF/WB deadlines use EDT (6h behind CEST).
- **WB `ValidThrough` is NOT the closing date** — read the `Closing Date:` label from the unescaped embedded HTML; recipe in `references/triage-gates-and-portal-checks.md`.
- **WHO EPIPE:** long-running Playwright Chrome processes die after ~5 pages — expect it, partial results are still saved.
- **A WHO Taleo save can be structurally empty** (labels with no values, empty duties heading) — re-read it with one Camoufox tab before scoring; a truncation is not "no requirements".
- **UNIDO:** generic-titled roles from TCS/DAI division (Digital Transformation & AI) carry no ICT keywords — run_unido.py has a division exception + splits body at "Main Responsibilities" before keyword checks.
- **UNESCO EPIPE:** run_unesco_v4.py may crash after ~15–20 pages during teardown — check UN_UNESCO/ for partial files before declaring zero.
- **UNESCO DETAIL pages are curl-accessible — do not spend a Camoufox tab on them.** `curl -s -L -A "...Chrome/126.0 Safari/537.36" "https://careers.unesco.org/job/<slug>/<numericJobId>/"` returns HTTP 200 + ~100KB containing the COMPLETE JD: header block (Type of contract, Level, Hiring Unit, Duty Station, Work location, Duration, Hiring open to, `Application deadline (Midnight <TZ> Time) : DD/MM/YYYY`) plus ASSIGNMENTS, DELIVERABLES, CONTRACT DURATION, payment instalments and full REQUIRED QUALIFICATIONS. The timezone inside that label VARIES by posting — observed `UTC−4` and `UTC+2` — so grep the label `Application deadline` and read the date that follows it; a grep for one fixed offset finds nothing and reads as "no deadline". The label and its value can also sit in ADJACENT tags, so a tag-stripped text dump prints the label with an empty value: slice ~400 chars of RAW HTML after the label and strip tags from that slice. Only the numeric ID routes; the slug is decorative. The LISTING page (`/go/All-jobs-openings/784002/`) still needs the browser — the detail/list accessibility split is real, so do not generalise one to the other. Consequence: UNESCO deadlines CAN be folded into the ONE-PASS batched curl verification (CALL-BUDGET rule 6) instead of the Camoufox tab session, and a Camoufox outage does not block a UNESCO check. Detail: `references/unesco-portal.md`.
- **WIPO Taleo needs the FULL vacancy code; the suffixed detail page is plain-curl.** Path `wp_2_pd` (not `wipo_external`); suffixes `-FT`, `-FT_LT`, `-TA`; a bare numeric id answers "The job is no longer available". One curl returns the complete JD (~170 KB) — keep it in the batched HTTP pass. URL-decode (`urllib.parse.unquote`) first. **Never slice after the `APPLICATION DEADLINE` label: that region often prints only the local-time note and yields ZERO dates. Enumerate every `DD-Mon-YYYY` token and take the LAST** (publication renders first ×2, closing last — `18-Nov-2026` ×2 … `18-Dec-2026, 11:59:00 PM`). Recipe: `references/deadline-formats-and-audit-protocol.md` → WIPO.
- **Never let batch/stub scripts overwrite real rows** — batch_score_all.py overwrites the tracker with raw keyword scores; after any accidental run, restore from backup. Batch scripts are NOT the scoring path (PART 4).
- **Duplicate JD scrapes for one vacancy (Workday/UNHCR):** a portal can save BOTH a short Workday shell (`<ID>_<title>.md`, ~4KB, empty Required Languages/Work Experience) and a full JD (`<location>_<title>.md`, ~8KB). Score from the FULLER file and cite THAT filename in the scoring record — citing the shell misattributes the evidence source (2026-09-17 evaluator catch).
- **Post-wave triage helper — `scripts/triage_new_jd_candidates.py` (READ-ONLY).** After a full wave, `JD_FILES/` gains hundreds of new `.md` files; most are correctly triaged OUT. Run `python3 <skill_dir>/scripts/triage_new_jd_candidates.py --since 'YYYY-MM-DD HH:MM'` (cutoff = the scan's start time from the log filename) to list only the ICT-titled candidates needing a manual scoring pass. **Helper location:** `triage_new_jd_candidates.py` AND `triage_pretoday_unscored.py` ship in the SKILL tree (`skills/research/un-jobs-search/scripts/`), while `audit_unscored.py` and `align_tracker_columns.py` live in `WORKDIR/scripts/`. When the WORKDIR copy is absent, invoke the helper by its absolute skill path (`skills/research/un-jobs-search/scripts/…`); a bare `scripts/...` call just fails with `can't open file` and costs a round. Check with one `ls` on the skill scripts dir when unsure rather than guessing. It filters on the TITLE segment with include/reject regexes and prints a clean list. That list is NEITHER complete NOR precise: compound-phrase ICT titles drop out (BLIND-SPOT below) while non-ICT `… Engineer` titles ride along — re-screen BOTH directions by lane before scoring. **PITFALL it guards against:** a naive `re.search(ICT, filename)` returns 0 candidates because the `<AGENCY>_<id>_` prefix dominates the match — the script strips that prefix and tests the title only. It never scores and never writes; scoring stays manual (PART 4). **BLIND-SPOT — its output is a NET, not the complete set (verified 2026-10-13, re-confirmed later):** plainly-ICT titles it drops from a wave include `Information Systems Officer P4` (UN_284058, which turned out to be the ONE tracker-worthy find), `E T Consultant IT Workforce Development`, `ICT Development international consultant` (the one tracker-worthy find of a later wave) and `Information Management Specialist (PRIMED) P-3` — it can miss even a title containing the literal acronym, and the systematic miss is a COMPOUND-PHRASE ICT signal rather than a stem (`Modernisation Officer – AI and Automation`, `International consultant for AI solutions …`, `Global Data Service Delivery Manager` all slip through while a bare `Data`/`AI` stem in the same title would match). Before declaring the ICT candidate set closed, ALSO eyeball the raw new-file listing (`find JD_FILES -name '*.md' -newermt '<scan start>'`) or grep those filenames for ICT stems (Information System, IT, ICT, Data, Cyber, Digital, AI, Archit, Engineer) and score any ICT title the helper skipped. **A `\b`-anchored acronym grep MISSES underscore-joined filenames:** `_IT_` is a single regex word, so `grep -E '\bIT\b'` does not match `WB_38752_Associate_IT_Program_Officer.md` — use `[_-]IT[_-]` or a case-insensitive stem grep, or the listing reads as containing no IT roles. **Its printed `NEXT:` line points at `scripts/insert_tracker_row.py`, which does not exist in WORKDIR/scripts — do not go looking for it.** Write the row by importing `scripts/align_tracker_columns.py` as a module (`parse_row`/`build_row`) and splicing the rebuilt rows between the first and last `is_data_line()` index.
- **ECB JD filenames carry junk ids:** some ECB exports are named `ECB_httpstalentecbeuropa_<Title>.md` (the scraper extracted the host as the id). The real numeric id lives in the saved JD's `**URL:**` line (`.../JobDetail/<Title>/<numericId>`). Derive the VID from that line, and strip the `httpstalentecbeuropa` token in filenames. **Reverse lookup is the exception to the filename rule:** a tracker VID `ECB_<num>` never appears in the filename, so `find JD_FILES -name '*ECB_<num>*'` returns nothing on a live carried-over row and reads as "JD not scraped" — grep the bare numeric id in file CONTENT (`grep -rl '<num>' JD_FILES/UN_ECB/`) and take the JobDetail URL from the hit's `**URL:**` line for the deadline check.
- **IMO scrape can save a mismatched body:** an IMO JD file whose header names one vacancy may carry a DIFFERENT vacancy's text (the Associate Technical Officer file's body was a D.1 Chief, Central Support Services JD). Cross-check the filename/header title against the body's Position Title before scoring; a mismatch means the scrape is not scoreable — SKIP with a note, never score from it.
- **Pre-scan: check for an earlier full scan the same day.** `ls -t logs/Broad_SCAN_REPORT_*.json`. If one exists hours old, a second full wave usually yields 0–1 new postings; run it for completeness but expect low yield and don't re-score already-covered JDs.
- **Launch the full wave so it OUTLIVES the agent turn — use the terminal's own background mode.** A full 28-portal wave needs 15–50 min. The reliable launch is `terminal(command="cd <WORKDIR> && <VENV_PY> -u scripts/run_broad_scan.py > logs/FULL_scan_<ts>.out 2>&1", background=true, notify=true)`: it returns a `session_id` plus `notify_on_complete: true`, so the wave survives the turn and resumes you from a completion event — no log polling, no `sleep`. Do NOT wait on it with `process wait` in a loop or re-`tail` it to see whether it is done.
  - **The `osascript -e 'do shell script "nohup … &"'` wrapper is NOT a safe launcher for this wave.** `do shell script` returns only when every inherited descriptor closes, so a child whose stdin is not redirected keeps the wrapper blocked until the tool timeout — and that timeout kills the whole process group mid-wave, leaving a truncated `FULL_scan_*.out` (per-portal logs are only written when each script finishes, so the stub reads as "0 jobs"). If you must use that route, redirect stdin as well (`</dev/null`), or keep the subprocess.Popen launcher with `stdin=DEVNULL, start_new_session=True`.
  - **Confirm a launch with ONE check:** `pgrep -f run_broad_scan` + `tail -6` on the EXACT `logs/FULL_scan_<ts>.out`; the `*.out` glob mixes an older run's finished portals into today's output. Then yield.
  - The same AppleScript wrapper is still the way to run a venv-python one-liner (backup, verification script) when a direct terminal invocation of it does not return.
- **Check a specific UNDP requisition through the public job page, not the REST finder.** Open `https://estm.fa.em2.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/job/<requisitionId>` in ONE Camoufox tab and read `document.body.innerText`: it prints Job Identification, Posting Date, Apply Before, Job Schedule, Grade (`IPSA-10` etc.), Vacancy Type, contract duration, the Education/Work-Experience line, required/desired languages, duties and the full QUALIFICATIONS block. `recruitingCEJobRequisitionDetails` with `finder=ByRequisitionId;siteNumber=CX_1,requisitionId=<id>` answers **HTTP 400 "URL request parameter finder … is not valid"** on this tenant, so do not build a verification pass on it. Read the `Tier 1/2/3` paragraph in the JD: Tier 3 = external applicants, so a post that reads internal may still be open to User; `IPSA` = International Personnel Service Agreement (staff-like, not a short-term IC).
- **UNDP vids are NOT valid on jobs.undp.org.** The Oracle HCM site (`estm.fa.em2.oraclecloud.com`, `siteNumber=CX_1`) and `jobs.undp.org/cj_view_job.cfm?cur_job_id=` use different id spaces — the same number resolves to an unrelated vacancy, so an "id lookup" verification can return a plausible but wrong deadline/title. Always open the id from the saved JD's `**URL:**` line and confirm the returned `Title` matches the tracker title before accepting anything from it. Route detail: `references/deadline-formats-and-audit-protocol.md` → `UNDP_` row.
- **Sort key: (deadline, -score), never scan order; TOP-score prints must use max(), not scored[0].**
- **parse_date must handle ISO + US MM/DD/YYYY + textual dates; VID regexes must not match body words ("reference"); never overwrite a filename-derived VID with a body-text match; TODAY must be live, never hardcoded.**

## References (this skill's references/, 97+ files)
Key operative references — `deadline-formats-and-audit-protocol.md` (MANDATORY for deadlines) · `triage-gates-and-portal-checks.md` (pre-scoring gate ladder, CV token grep, WB/WHO fetch traps, one-tab batch, carried-over verification pass) · `unops-avature-verification-protocol-2026-08-30.md` (UNOPS verification) · `tracker-cleanup-current-format-v1.md` (table-format cleanup algorithm; replaces duplicate-entry-removal-pattern.md) · `workday-cxs-api-pattern.md` (WVI/full Workday cxs) · `scan-lessons-2026-08-29.md` · `who-boilerplate-only-save-2026-09-08.md` · `summary-table-regeneration.md` · `safe-file-rebuild-procedure.md` · `vacancy-id-convention.md` · `vacancy-verification-protocol.md` · `unreliable-sources.md` · `portal-classification-map.md` · `portal-directory.md` · `extraction-methods-by-platform.md` · `sources-checklist.md` · `verification-and-lane-screen-quirks.md` (cxs detail is GET-only; ECB/CSOD/ICMPD/UNESCO deadline labels need a raw-HTML slice; INSPIRA items have no `title` key; `unset PYTHONPATH` on every venv call; `grep -E` not `-mE` in lane sweeps). Batch/snapshot reference files (2026-05/06 scan results, searxng discovery, scoring-calibration essays) are historical — consult only when a specific portal behaves unexpectedly. INDEX.md is not maintained; use this list. **`scan-execution-and-tracker-write.md`** — wave exit-1 semantics and the `--only` retry, metadata-only tracker edits (skip the aligner), auditor JSON keys, line-parsing the saved UNOPS card, detached Camoufox launch.

## Nationality note
User holds dual citizenship: Serbian AND Czech Republic (EU). Serbian nationals-only positions are OPEN to him. Czech citizenship grants EU/NATO/OECD eligibility. Exclude ONLY if required nationality matches neither Serbian nor Czech.

## SOLO AGENT MODE — DEFAULT (user preference)
- Direct execution in the current session; background parallel batches OK (`terminal(background=true, notify_on_complete=true)`), but QUALITY OVER SPEED: don't batch-optimize 20 at once, don't skip portals, don't rush, full JDs always, report every failure.
- Multi-agent dispatch ONLY on explicit user request. If requested: partition portals exclusively (one agent per portal), never `[FORWARDED]` prefix via cmux (cmux interprets `[` as command), verify cmux workspace UUIDs first (`cmux tree --all --id-format uuids`), always `cmux send-key ... Enter` after `cmux send`.
- When the user complains about speed mid-scan: acknowledge the quality-first design (25s JS render waits per page are required for full JDs), offer faster alternatives (parallel API scripts, light-mode scan-only), never silently drop full-JD extraction.

## ANTI-HALLUCINATION RULES
1. Script fails → do NOT assume jobs exist; report SKIPPED.
2. No extractable Vacancy ID → `[GEN-UNKNOWN]` + flag; never invent.
3. No visible deadline → LIVE portal per DEADLINE PROTOCOL; only a live-confirmed rolling/roster posting may carry TBD.
4. No visible grade → "Unknown", never guess.
5. Empty script output → "0 new jobs" is a valid result.
6. NEVER copy titles from memory/previous sessions — only script output + JD files.
7. 0 ICT jobs is a valid result — never pad.

## ERROR HANDLING DECISION TREE
- Camoufox health fails → start server, wait 5s, retry once → still failing: "CANNOT SCAN — Camoufox down", deliver Phase 0–4 results.
- Script fails → read error, do NOT retry, "SKIPPED — {portal}: {first line}", next.
- Script 0 JD files → valid; "0 new jobs".
- venv-python error → read error, fix syntax, retry ONCE, else report + stop.
- Camoufox tab crash (500) → SKIP portal; no tab recovery; "SKIPPED — Camoufox tab crash".

## WHAT TO DO IF CONFUSED
Do NOT improvise. Report "UNCLEAR — need guidance on: [question]", skip the step, continue, deliver partial correct results over hallucinated full results.
