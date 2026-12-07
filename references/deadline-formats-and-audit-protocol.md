# DEADLINE FORMATS & AUDIT PROTOCOL — Authoritative

**Status: ACTIVE.** Replaces all prior informal deadline guidance. Created 2026-08-21
after the TBD-epidemic incident (13 expired vacancies sat in the tracker with TBD or
stale deadlines because rows were written from stale script scrapes without live
verification).

## ⛔ THE ONE RULE — DEADLINE MEANS VERIFIED

**A deadline is recorded in the tracker ONLY if it was extracted from the LIVE
portal on the day the row is written (or revalidated live).**

- `YYYY-MM-DD` = verified from the portal page/API **today** (or carried over from a
  previous verified value if the portal was re-checked today and still shows it).
- `TBD` = **genuine rolling/roster position** confirmed on the portal TODAY
  (e.g. ITU roster validThrough = Dec 31 of current year, UNITAR rosters).
- `TBD` NEVER means "not checked". "Not checked" is not a valid deadline state.

**If a deadline is not verifiable today: DO NOT record the vacancy as OPEN with an
unverified TBD. Record it only with a verified deadline, or queue it for the
verification protocol below and flag it in the scan report.**

## What "not checked" did — 2026-08-21 incident

13 WB vacancies with `TBD` in the tracker were actually EXPIRED (expired 08-11 …
08-20). They were written as TBD during a scan and never revalidated; the tracker
kept showing them as OPEN. The user applied the audit protocol and all 13 were
archived. Root cause: TBD was used as "unknown", not as "verified rolling".

## Per-portal LIVE deadline extraction (validated)

### World Bank (CSOD) — WARNING: ValidThrough alone is NOT proof of open
```bash
curl -sL --max-time 10 "https://worldbankgroup.csod.com/ux/ats/careersite/1/home/requisition/{id}" | grep -o '"ValidThrough":"[^"]*"'
```
- `ValidThrough` alone does NOT prove the job is open. The job can be removed from
  the active listing (closed) while its stale requisition page still renders with
  ValidThrough. **EXPIRED = absent from the search/listing API, regardless of what
  the requisition page shows.**
- Only record a WB deadline when the requisition page loads WITH ValidThrough AND
  the requisition is still present in the search results.
- Long-term/roster requisitions with ValidThrough far in the future (e.g. 12-31)
  are genuine rolling.
- **Read the `Closing Date:` cell directly — it is plain curl, no browser.** The
  requisition HTML embeds the cell (escaped as `\u003e`):
  `grep -o 'Closing Date: .\{0,90\}' | sed 's/\\u003c/</g'` yields
  `Closing Date: 11/2/2026 (MM/DD/YYYY) at 11:59pm UTC` → stored `2026-11-02`.
  This is the portal's own apply-by date (no −1 shift), so it settles VERIFIED vs
  CORRECTED without guessing from a pair of ISO timestamps elsewhere on the page.
  **The one-line grep above fails whenever the label and value land in ADJACENT
  `<td>`s behind a `style=` blob — the usual CSOD shape. Unescape, slice, then strip
  tags on the slice:**

  ```python
  u = html.unescape(raw.replace('\u003c','<').replace('\u003e','>')
                       .replace('\r','').replace('\n','').replace('\t',''))
  i = u.find('Closing Date')
  print(re.sub(r'\s+',' ', re.sub(r'<[^>]+>',' ', u[i:i+400])))
  # -> Closing Date: 11/2/2026 (MM/DD/YYYY) at 11:59pm UTC  => store 2026-11-02
  ```
- **A blank `Closing Date:` grep is almost always the escape artifact, not a render variance** — the label matches while the date sits behind an adjacent tag, so the unescape-and-slice recipe above recovers it. Only when the slice is dateless too is the cell genuinely absent, and even then absence never justifies changing or removing a row. **Never let that blank push you to `ValidThrough`: it renders exactly ONE DAY LATER than the stored deadline (the grace offset), so recording it as the deadline dates the row a day late** — use the +1 delta only to corroborate that the page is alive, never to correct a deadline.
- **Do NOT "correct" a tracker deadline from ValidThrough alone.** A requisition
  page can legitimately render `ValidThrough` exactly ONE DAY LATER than the stored
  deadline — the same +1 grace-day convention as Workday's `validThrough` and
  INSPIRA's `endDate`. A uniform +1 delta across several rows is the grace offset,
  not a real move: keep the verified deadline, note the observation in the report,
  and rewrite only when the requisition has changed date materially or has left the
  active listing.

### World Bank — `Local Recruitment` is a HARD EXCLUDE; read it from the same page

The CSOD requisition HTML embeds a recruitment-scope cell (`Local Recruitment` /
`International Recruitment`). Check it BEFORE scoring — a WB role can look like a
near-perfect architectural fit and still be a country-office local hire that is not
open to a Belgrade-based applicant. One curl, no browser:
```bash
curl -sL --max-time 20 -A "Mozilla/5.0 Chrome/126.0" \
  "https://worldbankgroup.csod.com/ux/ats/careersite/1/home/requisition/{id}" \
  | grep -oE '.{60}(Local Recruitment|International Recruitment).{80}'
```
`Local Recruitment` → EXCLUDE at triage (do not score, do not write a tracker row).
Verified 2026-10-13: `WB_38367 Senior AI Architect` (Singapore) was `Local Recruitment`
and had to be dropped despite a strong AI-architecture match. Absence of the cell, or
`International Recruitment`, means it clears the gate.

**Read the `Grade:` cell on the same page — it settles the level gate without a scoring
pass.** The requisition HTML carries `Grade:` beside the recruitment scope. `GF` is the
entry professional band, below the P-3 floor: a `Local Recruitment` + `Grade: GF`
requisition is a double hard exclude, so two WB technical roles can cost zero scoring
time once both cells are read.

### ITU — jobs.itu.int
```bash
curl -sL --max-time 10 "https://jobs.itu.int/job/-/{vid}/" | grep -i "Application deadline\|validThrough"
```
- Active: `validThrough` meta + text `Application deadline (Midnight Geneva Time): 31 December 2026`
- Expired: `<strong>Sorry, the deadline for this vacancy has passed.</strong>`
- Rosters: validThrough = Dec 31 of current year → genuine TBD/rolling.

### INSPIRA / careers.un.org (UN_ prefix) — OFF-BY-ONE WARNING
- API `endDate` `2026-06-21T03:59:59.000Z` = UTC midnight grace → displayed deadline
  is ONE DAY EARLIER (`2026-06-20`). **Real deadline = endDate date MINUS 1 day.**
- After extracting endDate, verify the job is still in the ACTIVE listing
  (`/api/public/opening/jo/list/filteredV2/en`). Absent from active listing =
  EXPIRED regardless of endDate.
- When in doubt: set deadline ONE DAY EARLIER. Better a day early than an expired
  job in the tracker.
- **In a batch VERIFIED/CORRECTED diff, apply the −1 shift BEFORE comparing** the
  live `endDate[:10]` to the stored deadline. Diffing the raw timestamp against a
  correctly stored (endDate − 1 day) row marks EVERY healthy row `CORRECTED
  (+1 day)`.
- **A uniform +1 is NOT self-proving — disambiguate it against the RAW `endDate`.**
  If `endDate − stored` is exactly **1 day**, the shift was skipped in the comparison:
  the rows are healthy and nothing is written. If `endDate − stored` is exactly
  **2 days**, the shift was already applied and the whole set is genuinely one day
  stale (INSPIRA postings are routinely extended by a day near closing): write the
  correction from `endDate − 1` and do not touch the −1 rule. Both cases print `+1`
  in the diff, so only the raw-vs-stored gap separates an artifact from an extension.
- **Batch verification recipe + response shape:** SKILL.md → `## INSPIRA API (no
  browser)` carries the exact POST body, the required headers
  (`Referer: https://careers.un.org/jobopening?language=en`), the `status == 1` check
  and the row list at `data["list"]`. A `data["jobs"]` lookup returns empty without
  raising, which falsely reads as "every vacancy closed".

### UNICEF — jobs.unicef.org (JS-rendered listing)
- **The rendered label is `Closing at:` — a live detail page carries NO `Deadline:` string.** The usual shape is `Closing at: 23 Nov 2026 - 23:55 CET`; some posts render `09:55 AEDT` instead. Filter `document.body.innerText` lines with `/closing|deadline|apply by/i` and take the first date token — an anchor search for `Deadline` returns NOTFOUND on a perfectly open posting.
- **Normalise to CENTRAL EUROPEAN time before comparing to the tracker.** `18 Nov 2026 - 09:55 AEDT` closes at 23:55 CET on **17 Nov**, so the stored date legitimately sits one calendar day EARLIER than the displayed one. A uniform one-day delta across AEDT-formatted posts is that timezone, not a wrong row — never "correct" it. Store the CET date of the portal's own closing instant.
- **A 14–17 KB body proves the render succeeded.** `verify_posting_deadlines.py --anchor Deadline` answering `anchor absent (body len=14579)` is a WRONG-LABEL result, not a truncation; only a short or empty body signals a failed render. Fix the anchor, never retry URL variants.
- **When every curl variant answers HTTP 202 (AWS WAF challenge) with an empty body, spend ONE Camoufox tab per id** — 202 is not a closure and not a reason to queue the row. Try the short `/en-us/job/{id}/` and the full slug URL from the saved JD's `**URL:**` line before concluding anything; a 200 response carries the same date inside `<span class="close-date"><time datetime="…T23:55:00Z">`.
- Browser/console extraction required for the LISTING. Look for the closing date in the job detail rendered by the listing page.
- Local JD files often contain the closing date in the body text.
- The host is exactly `jobs.unicef.org` — the `www.` prefix does not resolve, so a DNS/NameResolutionError on `www.jobs.unicef.org` is a URL-composition fault, not a portal outage.

### WHO — careers.who.int
- Detail pages show "Closing Date". Cross-check displayed date on the page, not
  raw API endDate (WHO also has a UTC-midnight offset on some postings).

### UNOPS — jobs.unops.org
- Local JD files: `grep -A2 "Posting End Date" JD_FILES/UN_UNOPS/{vid}_*.md`
  → `28-Jun-2026` (DD-Mon-YYYY). Cross-check with the live job page when the JD
  file is older than the scan.
- **Live check (Camoufox — the listing cannot be curl-checked):**
  `SearchJobs/?jobRecordsPerPage=100&jobOffset=0` returns only ~6 ids no matter the
  paging params (the list is JS-rendered), so a "not in listing" verdict taken from
  raw HTML is meaningless and would archive open vacancies. Use the direct JobDetail
  URL with a placeholder slug segment —
  `https://careers.unops.org/careersmarketplace/JobDetail/j/<numericJobId>` (Avature
  routes on the numeric id; the slug is decorative). One tab per id, ~12 s render
  wait, read `document.body.innerText`, regex
  `Posting End Date[:\s]*(\d{1,2}-[A-Za-z]{3}-\d{4})`, then DELETE the tab.
  Sequential tabs verify a whole UNOPS set in one pass and stay inside the ~10–15
  tab-operation crash budget.
- **The JobDetail card is the eligibility evidence, and `web_extract` returns it one URL per call** — Position Title, Duty Station, Seniority Level, ICS Level, Contract Type, Contract Level, Posting Start/End and Duration. Batch the whole carried-over UNOPS set through `web_extract` while the scan waves run; it consumes no Camoufox tab, and the Contract Type/`Posting End` fields come back with the date so one extract settles deadline and legal gate together.
- **`ICA - LICA` with `Duty Station(s): Home based` is NOT the same gate as a LICA post at a named non-Serbia duty station.** The restriction is a duty-station residency and a home-based card names no duty station, so the contract line alone settles neither `FAIL` nor `PASS`: keep the row and record the ambiguity as a confirmation for User — never auto-archive a home-based LICA posting as a local hire.

### IAEA — iaea.org
- **IAEA JD filenames carry NO vacancy id** — they are `IAEA_<year>_<Title>.md`, so a `JD_FILES/UN_IAEA/{vid}_*.md` glob returns nothing on a live, scraped row and reads as "never scraped". Match the TITLE segment (`ls JD_FILES/UN_IAEA/ | grep -i '<title words>'`) and take `Closing Date` from that file's header (`YYYY-MM-DD, HH:MM:SS PM`).
- **The live Taleo detail page IS curl-verifiable — just NOT through the label.** `iaea.taleo.net/careersection/ex/jobdetail.ftl?job=<YYYY/NNNN (0NNNNN)>&tz=…&tzname=Europe%2FBelgrade` answers HTTP 200 (~90–100 KB), and the tag-stripped page prints `Closing Date : : : :` with EMPTY value cells (the values sit in adjacent tags/scripts). Do NOT read that as "date absent" and do NOT spend a Camoufox tab: regex ALL date tokens on the tag-stripped HTML (`re.findall(r'\d{4}-\d{2}-\d{2}')`) and take the **LAST** one. **Never strip `<script>` blocks before harvesting those tokens — the ISO strings sit inside script/adjacent-tag blobs, so a probe that removes scripts first returns an EMPTY token set that looks exactly like a JS-only page and falsely escalates a curl-able row to a browser tab.** The page carries the publication date first, usually twice, then the closing date twice — `['2026-11-23','2026-11-23','2026-12-14','2026-12-14']` → deadline `2026-12-14`. Grabbing the FIRST token stores the publication date and silently kills the row a month early, so always anchor on the last.

### FAO — jobs.fao.org (Taleo)
```bash
curl -sL --max-time 10 "https://jobs.fao.org/careersection/fao_external/jobdetail.ftl?job={id}" | grep -oE "'[0-9]*/[A-Z][a-z]*/[0-9]*, [0-9]*:[0-9]*:[0-9]* [AP]M'"
```
- `'13/Jul/2026, 2:59:00 PM'` → deadline `2026-07-13`; `'02/Dec/2026, 12:59:00 AM'` → `2026-12-02`.
- **`[AP]M` is mandatory — midnight deadlines render as `12:59:00 AM`, so a `PM`-only pattern returns an empty set on a perfectly live posting.** An empty token set is a regex fault FIRST and only a shell page second; identify the shell by its `Welcome. You are not signed in.` body text, never by a failed token grep alone.
- **Never search the word `deadline` on this page for the value** — the first hits are boilerplate (`deadline date.` inside the client-support help paragraph). The date exists ONLY inside the quoted `DD/Mon/YYYY` token.
- **The DETAIL page is frequently a sign-in shell carrying NO date in any format.** A ~90 KB `jobdetail.ftl?job=<id>` response that opens `Welcome. You are not signed in.` plus `My Account Options` contains no `DD/Mon/YYYY` and no ISO token, raw or URL-decoded — and the scraper can save that same shell as the JD, so reading the saved file's header proves nothing either. Take the date off the `jobsearch.ftl` listing row (its paging is sound and curl-able) or spend ONE Camoufox tab; with neither available, mark the row `QUEUED-VERIFY` after the first attempt. A second regex round on the detail HTML only re-proves the shell.

### UNESCO — careers.unesco.org (detail pages ARE curl-accessible)
- `curl -sL -A "<Chrome UA>" "https://careers.unesco.org/job/<slug>/<numericJobId>/"` returns HTTP 200 with the full JD — no browser tab needed. The slug is decorative for routing, but keep the slug from the saved JD's `**URL:**` line; a bare `/job/x/{id}/` can render the generic careers shell instead of the posting.
- The header block carries `Type of contract`, `Duty Station` and `Application deadline (Midnight <TZ> Time) : DD/MM/YYYY`. **The timezone offset in that label VARIES by posting** (observed `UTC−4` and `UTC+2`), so grep the label `Application deadline` and read the date after it; a grep for one fixed offset finds nothing and reads as "no deadline".
- The label and its value can sit in ADJACENT tags, so a tag-stripped text dump may print `Application deadline (Midnight UTC+2 Time) :` with an empty value. Slice ~400 chars of RAW HTML after the label, strip tags from that slice, then parse the date.
- `Type of contract : Consultant` postings state no grade and no rate — they ask for a financial proposal (monthly fee) in the application. Read that as preference `CONFIRM_WITH_USER`, not as a legal fail, and read the contract period off the same header before scoring.
- **`Service Contract`/`SC` is a LOCAL hire** — header `Type of contract: Service Contract`, or body wording about `Service Contract holders` / a six-month SC extension, means the post is filled at the duty station. A non-Serbia SC posting is a legal FAIL for a Belgrade-based applicant however strong the data/IM duties, so read the contract line BEFORE the P1–P8 pass (body-only UNESCO saves often lack the header; the phrase inside the text is the tell).
- Local file fallback: grep deadline text in `JD_FILES/UN_UNESCO/{vid}_*.md`.
- UNESCO positions can be "closed" on the portal while the JD file still exists. Verify the detail page says applications are open.

### ECB — talent.ecb.europa.eu (JobDetail IS curl-accessible)
- `curl -sL -A "<Chrome UA>" "https://talent.ecb.europa.eu/careers/JobDetail/<slug>/<numericId>"` → `Closing date DD.MM.YYYY` (e.g. `30.11.2026`) near the top of the body; store ISO (`2026-11-30`). Fold into the batched HTTP pass — no tab needed.
- **The slug segment is DECORATIVE — any placeholder routes.** `…/JobDetail/x/14935` answers HTTP 200 with the posting, so an ECB row is verifiable even when NO JD file exists on disk: take the numeric id straight from the VID (`ECB_14935` → 14935). Never report "cannot verify" after a failed `JD_FILES` lookup — ECB exports are named `ECB_httpstalentecbeuropa_<Title>.md` with no id in the filename, so a glob is expected to miss.
- The date sits behind adjacent tags: `find('Closing date')` in the RAW HTML, slice ~400 chars, tag-strip the slice. A tag-stripped whole-page regex prints the bare label `Closing date` with no value and reads as "no deadline".
- The saved ECB JD carries NO closing date (the extract ends at the hiring-manager call line), so the live page is the only deadline source. The VID is the numeric id at the end of the `**URL:**` line, not the scraper's `Job ID:` field. Because scraper junk filenames (`ECB_httpstalentecbeuropa_<Title>.md`) carry NO numeric id, an id glob over `JD_FILES` misses them and reads as "file not found" — glob a TITLE fragment first, then read the id from that `**URL:**` line.

### PCA — pca.int (employment pages, no numeric id)
- The posting lives at `https://pca.int/en/about/employment/<slug>/` and is plain
  server HTML — `web_extract` (or one curl) returns the whole page; no browser tab,
  no API, no id route.
- The deadline is stated in PROSE near the end — `The deadline for applications is
  18 December 2026.` → grep `deadline for applications` and parse `D Month YYYY`
  after it. There is no `Closing date` label or date cell, so every numeric-format
  grep returns nothing on a perfectly live posting.
- No numeric id exists: resolve a carried-over `[GEN-XXXXXX]` row through the saved
  JD's `**URL:**` line (the filename carries the bare bracket-free `GEN-XXXXXX`
  token), re-fetch by title slug, and confirm the title still matches before
  accepting the date.

### ICRC — careers.icrc.org (Taleo)
```bash
curl -sL --max-time 20 "https://careers.icrc.org/job/{slug}/{vid}/" | grep -io "deadline:[^<]\{0,80\}"
```
- The closing date renders as `deadline: Monday, 23 November 2026` — a TEXTUAL
  weekday date, not a DD.MM numeric one. Parse `D Month YYYY` after the label; a
  numeric-format assumption finds nothing on a perfectly live posting.
- Use the slug URL from the saved JD's `**URL:**` line. A self-composed bare
  numeric `…/job/<vid>/` answers HTTP 200 with a ~120 KB shell that carries NO
  `deadline` string at all, while the full-slug URL of the same id returns the
  real page (~170 KB) with the date. 200 + no match on a guessed URL is a URL
  fault, not a portal verdict — never QUEUE or archive from it.
- Tag-strip and slice ~200 chars after the first case-insensitive `deadline`.
  Some pages require browser.

### ICMPD — careers.icmpd.org (custom portal)
```bash
curl -sL --max-time 20 -A "Mozilla/5.0 Chrome/126.0" \
  "https://careers.icmpd.org/Home/JobOpeningDetails?jobOpeningId={id}"
```
- Closing date renders as `Closing Date 22/11/2026` — DD/MM/YYYY, so store `2026-11-22`.
  Grep the label and take the first date token after it; a US-order read silently
  produces an invalid month.
- **Regexing the TAG-STRIPPED whole page fails here** — label and value are separated by
  markup wider than a small `[:\s]{0,N}` quantifier, so the match returns NOT FOUND on a
  live posting and reads as "no deadline". Slice ~300 chars of RAW HTML from
  `body.find('Closing Date')` and strip tags on that slice (same rule as UNESCO and
  CSOD above). ICRC behaves the same way; both are single-GET curl checks.
- **The saved JD carries neither deadline nor duty station.** ICMPD JDs are a functional
  overview plus `REQUIRED EXPERTISE` / `QUALIFICATIONS, EXPERIENCE AND LANGUAGE SKILLS`,
  so the portal page is the only deadline source and the work location may stay UNKNOWN
  even on a live posting (a regional portfolio can name its field offices — Jordan,
  Lebanon, Libya, Tunisia — without stating where the post sits). Treat that as a
  relocation/work-model unknown to confirm, not as a reason to drop the row.
- Grade lives in the title (`… (IP3)`). IP1 is junior; IP3 ≈ P-3 professional.

### WIPO — wipo.taleo.net (careersite `wp_2_pd`)
- The detail URL needs the FULL contract-suffixed code (`?job=26333-FT_LT&lang=en`); a bare numeric id answers "The job is no longer available", which reads exactly like a withdrawn posting. Suffixes observed: `-FT`, `-FT_LT`, `-TA`. Path is `wp_2_pd`, not `wipo_external` (a 1.5 KB shell).
- The suffixed page IS plain-curl (~170 KB, complete JD) — no Camoufox tab needed; fold WIPO into the batched HTTP pass. `Grade - P…` sits in the header block of the same fetch.
- **URL-decode before any regex** (`urllib.parse.unquote`): the JD block is percent-encoded, so a raw-HTML search sees `APPLICATION%20DEADLINE` / `%3Cspan` and returns nothing.
- **Two `DD-Mon-YYYY` dates normally exist — publication and deadline — and BOTH sit BEFORE the `APPLICATION DEADLINE` label** (each rendered twice, attribute-encoded; ~250 chars of span). The FIRST is the publication date; the LAST one before the label is the CLOSING date, so a posting published 18-Nov-2026 that closes 19-Dec-2026 hands you 18-Nov if you grab the first match — a stored deadline one day off the second token is exactly that grab. A slice taken strictly AFTER the label returns NO dates: that is the expected layout, not a failure. Window `label-600 … label+200` and take the final token before the label. **When that window yields no date at all** (the `APPLICATION DEADLINE` slice can print only the local-time note — `…the deadline for applications is indicated in local time…`), scan ALL `DD-Mon-YYYY` tokens on the URL-decoded page and take the **LAST**: the page renders publication then closing, each repeated (`18-Nov-2026` ×2, then `18-Dec-2026, 11:59:00 PM` ×2 → deadline `2026-12-18`).
- When a forwarded vacancy notice names only the number, take the full code from `jobsearch.ftl` in the browser — `a[href*="job="]` yields titles, full codes and deadlines.

### WFP / Workday (wd3.myworkdaysite.com)
- CORRECTED 2026-08-31: curl DOES return the full JD including the deadline —
  no browser needed (verified on 7 live postings):
```bash
curl -s "{detail_url}" -A "Mozilla/5.0" | grep -o 'DEADLINE FOR APPLICATIONS\s*[0-9]\{1,2\} [A-Za-z]* [0-9]\{4\}'
# format: "DEADLINE FOR APPLICATIONS 13 September 2026-23:59-GMT+01:00"
# LD+JSON backup field: "validThrough":"2026-09-14" (= deadline + 1 day)
```
- **NEVER read a WFP deadline out of the saved JD file.** The `Deadline for applications`
  block is frequently saved as the bare label `DEADLINE FOR APPLICATIONS` with the date
  broken onto a later line or missing entirely, while the inline form
  (`DEADLINE FOR APPLICATIONS 14 January 2027-23:59-GMT+01:00`) survives only in the live
  page. The live curl is the evidence; fall back to the JD only if the curl returned the
  full page and the date is still absent.
- **A ~7 KB response body IS the "posting gone" signal.** A live requisition returns the
  full JD (tens of KB) with the `DEADLINE FOR APPLICATIONS …` text; a removed/closed one
  returns a ~7 KB SPA shell with the same HTTP 200 and no deadline string. Judge on
  BODY SIZE + presence of the deadline text, never on the status code. One shell result =
  QUEUED-VERIFY and move on — do not try trailing-slash or `en-US/` variants, they return
  the same shell (CALL-BUDGET rule 6).

### UNITAR — unitar.org (roster)
- Roster positions have NO fixed deadline → GENUINE TBD, keep in Rolling section.
- If the page shows a deadline, record it; otherwise TBD = correct only here.

## Carried-over OPEN rows — separate batch pass (run every scan session)

**A scan never refreshes the rows already in the tracker:** every `run_*.py` skips ids
whose JD file already exists on disk, so revalidating the EXISTING open set is a
SEPARATE pass, run before anything is written. Route each VID prefix through the
cheapest source that actually returns a value:

| VID prefix | Route | Signal / verdict |
|---|---|---|
| `UN_` (INSPIRA) | inline venv-python POST batch — `filteredV2/en`, empty keyword, `itemPerPage=100`, page until a page returns <100 rows | present in the listing → deadline = `endDate[:10]` − 1 day. **Absent → look for a RE-ADVERTISEMENT before archiving:** INSPIRA consultancies (`Category: CON`) are routinely reposted under a NEW jobId with the identical title and a later `endDate`, so search the TITLE words — a keyword search on the numeric id returns `count=0` whether or not the posting exists, so it proves nothing. Twin found → archive the old VID as SUPERSEDED and score the new id (the vacancy is still open, under a different number); no twin → EXPIRED. A shortfall between the API's reported `count` and the enumerated total (476 vs 464 observed) is pagination/dedup noise and is NEVER evidence that a specific posting closed |
| `WB_` | `curl -sL "https://worldbankgroup.csod.com/ux/ats/careersite/1/home/requisition/{id}"` — the `/ux/ats/` segment is REQUIRED; the bare `/careersite/1/home/requisition/{id}` path answers HTTP 404 | HTTP 200 + `"ValidThrough"` = page alive; KEEP the stored date (a +1 delta is the grace offset); still confirm the requisition is in the search listing before declaring OPEN |
| `WFP_JR…` | `curl -sL -A "Mozilla/5.0 …Chrome/126.0"` the myworkdaysite detail URL from the saved JD's `**URL:**` line | `DEADLINE FOR APPLICATIONS D Month YYYY`; a ~7 KB body carrying none = requisition no longer served. Confirm with the WFP cxs endpoint — `POST https://wd3.myworkdaysite.com/wday/cxs/wfp/job_openings/jobs` body `{"appliedFacets":{},"limit":20,"offset":0,"searchText":"<BASE id or title words>"}` (`searchText` is REQUIRED — an empty string returns 0 rows). Search the **BASE** requisition id, NOT the tracker VID: a tracker VID may carry a `-N` suffix (`WFP_JR121289-2`) while Workday keys on the base id (`JR121289`), so a suffixed `searchText` returns `total:0` and falsely reads as CLOSED. When the base-id search also misses, confirm by title words (`"Director Technology"`) and by the detail page before archiving. Absent from the base-id AND title listing AND "page doesn't exist" on the detail URL → CLOSED; one signal alone → QUEUED-VERIFY (HTTP 200 is NOT a signal) |
| `ILO_` | `curl -sL "https://jobs.ilo.org/job/{slug}/{id}-en_GB"` | `deadline (Midnight, <city> time): D Month YYYY` |
| `ICMPD_` | `curl -sL "https://careers.icmpd.org/Home/JobOpeningDetails?jobOpeningId={id}"` (see the ICMPD section above) | `Closing Date DD/MM/YYYY` → store ISO; the saved JD has no deadline and often no duty station |
| `ECB_` | `curl -sL -A "<Chrome UA>" "https://talent.ecb.europa.eu/careers/JobDetail/<slug>/<id>"` (see the ECB section) | `Closing date DD.MM.YYYY` → store ISO |
| `[GEN-` (PCA) | `web_extract` the employment-page URL from the saved JD's `**URL:**` line (see the PCA section) | prose `The deadline for applications is D Month YYYY` → store ISO |
| `UNICEF_` | **detail pages ARE curl-accessible** — `curl -s -L -A "<Chrome UA>" "https://jobs.unicef.org/en-us/job/{id}/"` → HTTP 200 + `Deadline: 21 Oct 2026 11:55 PM` (the `/en-us/listing/` LISTING stays JS; the detail/list split is real) | take the first `Deadline:` that carries a date (nav and footer repeat `Deadline:` with no value). **If the short `/en-us/job/{id}/` form returns tens of KB with NO deadline value at all, retry ONCE with the FULL slug URL from the saved JD's `**URL:**` line** (`/en-us/job/{id}/{title-slug}-{req}-{location}`), which carries `<span class="close-date"><time datetime="2026-10-25T23:55:00Z">`. **curl answers HTTP 202 (AWS WAF) with an EMPTY body for a whole set of ids** — neither a closure nor a truncation, so escalate those ids to ONE Camoufox tab and read `Closing at: <date> - <time> <TZ>` (CET normalisation: see the UNICEF section). Stored date = the portal's CET closing date, no −1 shift |
| `UNFPA_` | Oracle CE **requisitions list** API — `curl -s --compressed "https://estm.fa.em2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitions?onlyData=true&expand=requisitionList.secondaryLocations&finder=findReqs;siteNumber=CX_2003,keyword={id},sortBy=POSTING_DATES_DESC&limit=10"` → `items[0].requisitionList[].PostingEndDate` (`2026-10-21`) | `PostingEndDate` is the real closing date (no −1 shift). `TotalJobsCount: 0` with an empty list = the requisition left the site → EXPIRED |
| `IMO_` | `recruit.imo.org/vacancies/{id}` returns a JS shell | read `Deadline for Applications:` from the saved JD |
| `UNDP_` | Oracle CE **details** endpoint — `curl -s "https://estm.fa.em2.oraclecloud.com/hcmRestApi/resources/latest/recruitingCEJobRequisitionDetails?expand=all&onlyData=true&finder=ById;Id=\"{id}\",siteNumber=CX_1"` (note the `finder=ById;Id="…"` form, semicolons inside the finder value) | `items[0].ExternalPostedEndDate` (`2026-10-29T03:59:00+00:00`) → stored deadline = that date **− 1 day** (`2026-10-28`), which matches the JD header's `**Apply Before:**`. `Title` from the same payload confirms the id still belongs to the vacancy you think it does. Fallback only (details endpoint down): job present in the list API + JD header date = VERIFIED; absent from the list = EXPIRED. The `…RequisitionId=` query form DOES fail (`URL request parameter RequisitionId cannot be used in this context`) — the `finder=ById` form is a different route and works |
| `UNOPS_` | `web_extract` on the JobDetail URL from the saved JD (preferred — one call covers a whole UNOPS set); Camoufox tab only when the card returns the consent shell | `Posting End Date DD-Mon-YYYY`, and the SAME card settles the eligibility gates: Position Title, Duty Station, Seniority Level, ICS Level, Contract Type (`ICA - LICA` local vs `ICA - IICA` international) and `Vacancy Type: Internal candidates only` |

### Listing-page routes beat the API for UNDP and UNFPA

Both agencies' own listing pages are server-rendered and carry the deadline per row,
so ONE curl resolves every carried-over row of that agency — no Oracle CE API call and
no browser:
```bash
curl -s -L --compressed -A "Mozilla/5.0 …Chrome/126.0" "https://jobs.undp.org/cj_view_jobs.cfm" -o /tmp/undp.html   # row: "Job Title … Job Title … Apply by | Oct-28-26"
curl -s -L --compressed -A "Mozilla/5.0 …Chrome/126.0" "https://www.unfpa.org/jobs"   -o /tmp/unfpa.html   # row: "Closing date | 20 October 2026 23:59(America/New_York)"
```
Locate the row by the numeric requisition id, strip tags, and read the date cell —
**but check WHICH SIDE of the id that cell sits on for each site, because the two
differ:**
- **UNFPA** — the id appears in the TRAILING `Apply` button of its own row
  (`…/job/37135/…>Apply View Job`), so its `Closing date` comes BEFORE the id. Read
  the **nearest PRECEDING** `Closing date`: `h.rfind('Closing date', 0, i)`.
  Scanning forward from the id lands on the NEXT vacancy's title and closing date —
  a silent one-row off-by-one that records a plausible but wrong deadline.
- **UNDP — DO NOT trust `jobs.undp.org` for a stored VID.** `jobs.undp.org` and the
  Oracle HCM site (`estm.fa.em2.oraclecloud.com`, `siteNumber=CX_1`) do NOT share an
  id space: `cj_view_job.cfm?cur_job_id=36513` served "Climate Change Finance
  Specialist" while `UNDP_36513` is "AI Hub Campaign & Knowledge Specialist". Opening
  the listing by numeric id therefore "verifies" a completely different vacancy, and
  its deadline/eligibility can silently overwrite a correct row. Resolve every UNDP
  row through the saved JD's own `**URL:**` line (Oracle HCM `/job/<id>`) and confirm
  the `Title` in the payload still matches the tracker title before accepting a
  deadline.
- The date always follows its own `Closing date` / `Apply by` LABEL; the label never
  follows the date. That is what "after the cell label, not before it" means — it is
  a statement about label-vs-date order, NOT about id-vs-date order.
- The `recruitingCEJobRequisitionDetails?…RequisitionId=` endpoint answers HTTP 400 on
  both sites: do not retry it, the listing page is the evidence.

**Store the PORTAL's calendar date; never convert it to local time.** UNFPA prints
`20 October 2026 23:59(America/New_York)`, which is 21 Oct 05:59 CEST — a row storing
`2026-10-21` looks verified while giving a full false extra day, and any 48h-urgency
count built on it is wrong. Record `2026-10-20`, note the timezone in the report.
The same trap applies to every portal that states its own timezone inside the deadline
string (UNICEF "Greenwich Standard Time", UNESCO "Midnight Paris Time") — the stored
date is the portal's, and only the WB/Workday/INSPIRA `endDate` family gets the −1
grace adjustment.

### Eligibility re-checks that belong to the carried-over pass

**A row already in the tracker is not exempt from the eligibility gates.** The scan's
dedup skips any id whose JD file already exists, so this pass is the only place an
ineligible carried-over row can be caught.

- **Check WB `Recruitment Type:` on EVERY carried-over WB row, not only on new finds.**
  One curl prints the escaped cell, so grep the WORDS, never the surrounding tags
  (the HTML arrives as `\u003eLocal Recruitment\u003c`):
  `curl -sL --max-time 20 -A "Mozilla/5.0 Chrome/126.0" "…/ux/ats/careersite/1/home/requisition/{id}" | grep -oE '.{40}(Local Recruitment|International Recruitment).{40}'`
  `Local Recruitment` → the row leaves the tracker and is archived with that reason;
  `International Recruitment` (or no cell at all) → keep.
- **Near-duplicate requisitions are SEPARATE eligibility gates.** The same role is
  often advertised twice with identical JD text but a different recruitment scope —
  one restricted to the duty station (`Additional Information: Recruitment for this
  position is on a local basis…`, → legal FAIL) and one `Work Location: Remote` with
  `Additional Information: Not available` (→ eligible). Read the eligibility block of
  EACH id's own page: never carry one id's local/international status across to its
  twin, and never let a legal FAIL on one twin hide the open one.
- **A `tz=Europe/Belgrade` parameter in a Taleo URL is the scraper's display timezone,
  NOT a duty-station signal** — every WHO/FAO posting carries it. A title such as
  "National Consultant" / "National … Expert" behind that parameter is another
  country's national post: read `Primary Location` / `National of …` in the JD body.
  Only the JD body's location line establishes a Serbia-eligible opening.

Rules:
- **The saved JD header is NOT a deadline source.** Most scrapers leave `**Apply Before:**` empty (a full open set across seven agencies carried `-`), so resolve the portal URL from the `**URL:**` line and read the date from the live page.
- The INSPIRA pass is a one-liner (`~/.venv/bin/python3 -c '…'`),
  which the prohibitions permit — it is not a new `.py` file. Use the venv
  interpreter, never bare `python3`.
- A blank shell page, a 403, or a JS-only page is ONE attempt: mark `QUEUED-VERIFY`
  and move on. Never burn rounds trying URL variants in-session.
- **A dateless LABEL is not a dateless PAGE.** Portals routinely print the deadline
  label with empty value cells while the date sits in an adjacent tag or script
  (IAEA, WIPO both do). Before escalating to a browser tab or `QUEUED-VERIFY`,
  strip tags and regex ALL date tokens: publication renders first (often twice) and
  the closing date LAST. This one fallback keeps a whole carried-over set inside the
  single HTTP pass instead of costing a second round-trip.
- **Workday cxs detail GET works — but only with the site's FULL external path.** You do not have to reconstruct that path: the search POST already returns `jobPostings[].externalPath`, so `GET …/wday/cxs/wfp/job_openings{externalPath}` goes straight from a base id to the detail in one call — preferred over scraping the `**URL:**` line for the path. Read the deadline from `jobPostingInfo.endDate` and store it AS IS (rule at the end of this bullet): `jobPostingInfo.jobDescription` frequently does NOT repeat the `DEADLINE FOR APPLICATIONS` banner, so a banner regex returning nothing is normal, not a closure signal. The bare id
  `GET https://wd3.myworkdaysite.com/wday/cxs/wfp/job_openings/job/Rome-Italy/<slug>_JR126593`
  returns JSON `jobPostingInfo` with `title` + `endDate`. The bare id
  (`…/job/JR126593`) answers `404 S21 not found: Job_Posting_Anchor_ID=JR126593`, which
  reads like "requisition closed" but only means the route was wrong. Build the path by
  stripping the leading `https://wd3.myworkdaysite.com/en-US/recruiting/wfp/job_openings/job/`
  from the saved JD's `**URL:**` line.
  `jobPostingInfo.endDate` is the closing date as a plain `YYYY-MM-DD` — store it
  AS IS. The −1 day rule belongs to INSPIRA alone (timestamp + midnight rollover);
  subtracting from a Workday `endDate` dates every row a day early. A carried-over row written before this rule can still sit one day early, so the pass must CORRECT it rather than tick it VERIFIED — a stored `2026-11-25` against a cxs `endDate` of `2026-11-26` is exactly that signature. When the JD body
  prints an explicit deadline datetime exactly one day BEFORE `endDate`, record the
  EARLIER body-stated date and note both values (tie-break in
  `references/workday-cxs-api-pattern.md`) — that is choosing between two stated
  dates, never arithmetic on `endDate`.
- **UNOPS JobDetail accepts ANY slug segment — including the literal word `job`.**
  `https://careers.unops.org/careersmarketplace/JobDetail/job/<numericJobId>` renders
  the card; read `Posting End Date` from `document.body.innerText` after a ~20 s
  render wait. No need to reconstruct the real title slug.
- Sequencing: the curl-able part belongs INSIDE the scan waves (it is the prep work
  to do while a background scan runs). The Camoufox-rendered set must wait until the
  scan's browser waves finish — the server is one shared pool that dies after ~10–15
  tab operations. The INSPIRA batch and every curl route are HTTP-only and can run
  concurrently with the running wave. The UNOPS JobDetail card via `web_extract` belongs in that same concurrent set — it is a remote fetch, not a Camoufox tab, so it consumes none of the ~10–15 tab-operation budget; only a row whose card comes back as the cookie/consent shell is queued behind the wave for a tab.
- Verify the curl-able rows in ONE script run and print `VID | endDate | real | title`
  per row so the report can copy the verdicts straight out. **INSPIRA title caveat:** the enumeration rows carry the title under neither `jobOpeningTitle` nor `title` — a `.get` chain on guessed keys silently prints `?` instead of raising, so dump ONE row's keys on the first pass and read the title from the key actually present; `endDate` never depends on it, so the deadline verdict is unaffected. A batch that prints only
  failures forces a re-run to rebuild the VERIFIED list.
- Resolve each row's saved JD with ONE glob over `JD_FILES/*/*` on the VID and keep the
  LARGEST hit before reading its `**URL:**` line — a portal can save a short shell beside
  the full JD, and the shell carries no usable URL or deadline.

## Audit procedure (run when deadlines are questioned OR before finalizing a scan)

1. Extract every deadline from the tracker summary table (regex on the table rows).
2. Group by agency.
3. For each agency, fetch LIVE deadline via the methods above (curl batch first,
   browser only for JS-rendered).
4. For every entry: VERIFIED (live = tracker, date matches) | CORRECTED (live
   differs — update) | EXPIRED (portal says closed / no longer listed → ARCHIVE).
5. Genuine TBD = portal confirmed rolling/roster TODAY → keep TBD with note.
6. Never guess. Never copy from memory. Never reuse a date from a previous session
   without re-verifying the live portal.
7. Write updates to the tracker ONLY after verification completes (backup first).

## Deadline storage rules in the tracker

- Format: `YYYY-MM-DD` always. No `DD/MM/YYYY`, no `Jul 31`.
- TBD allowed ONLY for confirmed rolling/roster.
- When a verified deadline is written, the row is placed in deadline-sorted
  position (active by deadline, TBD/rolling at bottom).

## When the portal is unreachable

- If the live portal cannot be reached and the deadline cannot be verified, mark
  the entry "TBD — verify" BUT flag it in the report so a revalidation is queued.
- **Do NOT silently keep an unverified date or an unqueued TBD.**

---
Revision log:
- 2026-10-28: CSOD/ICMPD label extraction corrected — a regex over the tag-stripped page
  returns NOT FOUND while the posting is wide open, because the value sits in the next
  element behind a `style=` blob (CSOD also escapes the markup); unescape + raw-HTML
  slice replaces it, and a blank CSOD match no longer points at `ValidThrough` (+1 day).
  Carried-over pass resolves saved JDs by glob on the VID, largest file wins.
- 2026-10-21: INSPIRA re-advertisement rule (consultancies repost under a new jobId; an
  id-keyword search returns 0 either way, so search the title); Workday cxs detail via
  the search result's `externalPath` + `endDate` instead of the JD banner; a blank WB
  `Closing Date:` cell is a render variance, not a closure signal; ICMPD portal route
  (`Closing Date DD/MM/YYYY`, no deadline in the JD body) and the WB `Grade:` cell added.
- 2026-10-20: UNESCO section corrected — detail pages are curl-accessible, the deadline
  label's timezone offset varies by posting (UTC−4 and UTC+2 both seen), and label/value
  can be split across adjacent tags.
- 2026-10-19: UNDP details endpoint corrected to the working `finder=ById;Id="…"`
  form (returns `ExternalPostedEndDate`, −1 day) and the jobs.undp.org vs Oracle
  HCM id-space trap documented; WB `Closing Date:` cell route added; UNOPS
  JobDetail slug may be the literal `job`.
- 2026-10-18: UNICEF detail pages moved to curl (browser no longer needed for the
  deadline); UNDP/UNFPA Oracle CE list-API route added, replacing the QUEUED-VERIFY
  verdict for UNDP; Workday cxs detail-GET corrected to the full external path
  (bare id 404s) with the exclusive-midnight `endDate` convention.
