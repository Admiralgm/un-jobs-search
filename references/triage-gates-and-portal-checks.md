# Triage gates and single-pass portal checks

Depth behind four rules in SKILL.md: kill a candidate with ONE cheap check before
the P1–P8 pass, and get every deadline right on the first fetch. Use this file when
a wave produces many in-lane-looking titles and the session budget is the binding
constraint.

## 0. Two-net screen of a wave's new files

A 200-file wave must be narrowed to a handful of scoreable candidates without
dropping a real find. Run BOTH nets in one call and let them divide the work:

- **Completeness net (recall):** every new file's title, grouped by agency, with the
  agency prefix and the leading id stripped from the filename. Cheap, complete by
  construction, and the only net that catches low-keyword in-lane posts.
- **Precision net (ordering):** ICT-stem match plus an in-body keyword count.

The keyword count is noisy in BOTH directions: HR, finance, G-level assistant and
intern JDs rank high on generic `data` / `AI` / `information` tokens, while a plainly
in-lane `Market Infrastructure Specialist in the Project Management Office…` ranks
near zero and appears only in the agency listing. Order candidates with the count,
decide from the union, then run the gate ladder below before spending a full read.

**Derive the wave window from the launch timestamp in the `FULL_scan_<ts>.out`
filename, never from that file's mtime** — the log keeps growing until the wave ends,
so a JD saved earlier in the same wave compares older than the log and mislabels as
carried-over work.

## 1. Pre-scoring gate ladder — run in this order

Cheapest and most decisive first. Any gate that fails ends the candidate without a
scoring pass; record one line of reason in the scan report.

| # | Gate | How to test | Fail action |
|---|---|---|---|
| 1 | Population / level | Grade cell in JD header or card (`G-`, `NO-`, `NPSA`, `P-2`, `GS`) | below P-3 or G/NO/NPSA → discard |
| 2 | Recruitment scope | `Local Recruitment` (CSOD), `ICA - LICA` (UNOPS), `national position`, NPSA/NPO | local contract off-station → legal FAIL. **Home-based LICA is the exception: its duty station is the contractor's own country of residence, so it stays open — keep the row and carry the LICA type as a flag.** |
| 3 | Mandatory language | the JD's own "Language (Essential)" / "Required languages" line | central language absent → cap 49 |
| 4 | **Hard tool / certificate / named platform** | one CV grep, §2 below | zero hit on a named mandatory platform → decisive P1 GAP (cap 49/64) |
| 5 | Deadline | live check, §3–§6 | expired → archive/expired, never a row |

Gates 1–4 cost one terminal call each at most. A full 8-parameter pass costs far
more, and a title that reads in-lane on grade, duty station and language is exactly
the case that hides gate 4.

## 2. The CV token grep — one call, before any scoring

Lift the proper nouns the JD makes **mandatory** (not the desirable list), then in
ONE call:

```bash
cd ~/Desktop/CV && for t in Informatica MDM Kubernetes OpenShift \
  Azure "SAFe" ServiceNow SAP Salesforce "Power BI" DAX TOGAF; do \
  printf "%-14s %s\n" "$t" "$(grep -ci "$t" CV_REPOSITORY_DATABASE.md)"; done
```

Interpretation:

- **Zero hits on a named mandatory platform, product, or certificate is a decisive
  P1 GAP.** Apply the engine's cap (one decisive crit-3 gap → 64; two or more → 49).
- **Do not soften it because an adjacent capability is strong.** Transformation
  leadership, data work, cloud migration and agile delivery do not substitute for
  having operated the named platform — the engine's "a required DOMAIN is not waived
  by adjacent strength" rule covers tools and credentials as much as sectors.
- **Non-zero hits still need a DIRECT/ADJACENT decision.** A keyword's presence in
  the repository is not evidence of ownership or depth; check the section it sits in.
- The user's hard-DENY list is the floor, not the whole test: enterprise data
  platforms (Informatica MDM/IDMC, SAP MDG), container platform operations
  (Azure/ARO, AKS, OpenShift, ArgoCD, TOGAF), agile credentials (SAFe SPC/ASPC/RTE),
  ITSM and CMS products (ServiceNow, SAP, Salesforce/FRM, Liferay/Sitecore/AEM) and
  BI internals (Power BI RLS/DAX) are all reliably zero and end a candidate fast.

## 3. World Bank CSOD — `ValidThrough` is not the closing date

CSOD returns `ValidThrough: 2026-11-03T00:00:00` for a requisition whose page
states `Closing Date: 11/2/2026 (MM/DD/YYYY) at 11:59pm UTC`. ValidThrough is the
midnight-rollover timestamp; writing it dates every WB row one day **late**.

The label lives in `\u003c`-escaped embedded HTML, so decode before slicing — a
tag-strip straight off the raw bytes prints the label with an EMPTY value and reads
as "no deadline":

```python
c, b = get(f"https://worldbankgroup.csod.com/ux/ats/careersite/1/home/requisition/{rid}?c=worldbankgroup")
u = html.unescape(b.replace('\\u003c','<').replace('\\u003e','>').replace('\\r','').replace('\\n','').replace('\\t',''))
i = u.find('Closing Date')
print(re.sub(r'\s+',' ', re.sub(r'<[^>]+>',' ', u[i:i+400]))[:160])
```

The same page load answers the recruitment-type gate, so run the legal check and
the deadline check off one fetch. Read the LABELLED value — slice ~300 chars around
`Recruitment Type:` — because a bare `'Local Recruitment' in html` test also matches
unrelated page text and can void a viable row.

One plain `curl -s -L -A '<Chrome UA>' https://worldbankgroup.csod.com/ux/ats/careersite/1/home/requisition/<id>`
returns that ~20–25 KB payload; unescape `\u003c` `\u003e` `\u0022` `\r` `\n` `\t`, then
`find('Local Recruitment')` and `find('Closing Date')`. Do **not** try to answer the
legal gate from the saved JD body: it prints neither `Local Recruitment` nor a
closing date, so an empty grep there is not evidence of international recruitment —
WB ITS technical posts repeatedly come back Local Recruitment at their duty station
and end at the legal gate however strong the content fit.

## 4. WHO Taleo — a save can be structurally empty

Signature: `DESCRIPTION OF DUTIES` appears as a heading with nothing under it, and
`REQUIRED QUALIFICATIONS` / `Education` / `Essential` / `Experience` / `Essential`
appear as bare labels with no values. That is a truncated capture, **not** a JD with
few requirements — reading it as "no mandatory requirements" fabricates a fit.

The same save also loses `Grade`, `Closing Date` and `Primary Location`, so one
Camoufox tab fixes body, grade and deadline together:
`document.body.innerText` returns ~15 KB of real JD.

## 5. One tab for a multi-page browser batch

For a batch of JS-rendered checks, create ONE tab and drive it:
`POST /tabs` once, then `POST /tabs/{id}/navigate` → `POST /tabs/{id}/evaluate` per
URL. Cost is 1 create + N navigate + N evaluate — roughly half of a fresh tab per
page against the ~10–15 tab-operation crash budget, and the reused tab keeps the
same `sessionKey`, so cookie walls stay cleared between pages.

Read labels by plain string search, not regex, when the value is glued to the label
(`Posting End Date  01-Nov-2026`). UNOPS Avature card fields worth reading in one
pass: Position Title, Duty Station(s), Seniority Level, ICS Level, Contract Type,
Contract Level, Posting Start Date, Posting End Date.

Keep this tab set for the genuinely rendered portals only — INSPIRA (API), UNESCO
detail, ICRC detail, ICMPD detail, Workday cxs and World Bank belong in the batched
HTTP pass and must not spend a tab. UNICEF detail is curl-first but budget 4–6 IDs
for ONE tab batch: under the WAF it answers `202` with an EMPTY body whatever the URL
shape, and `202` is never evidence that a vacancy closed.

## 6. Carried-over verification in one pass

1. Resolve each open row's saved `**URL:**` from its JD file by FILENAME VID (never
grep the body, never glob a bare numeric id — portal id spaces collide).
2. Fold every curl-able portal into ONE venv-python heredoc: INSPIRA enumeration
   (one enumeration answers all `UN_` rows), Workday cxs detail GET, World Bank
   label, ICRC, ICMPD, UNICEF, UNESCO, ECB. ECB detail routes on the numeric id
   ALONE — `https://talent.ecb.europa.eu/careers/JobDetail/x/<id>` returns the full
   posting (slug decorative), so a row with no resolvable JD file is still
   verifiable: unescape, slice after `Closing date` → `DD.MM.YYYY`.
3. Spend Camoufox tabs only on UNOPS Avature cards, WHO bodies and other rendered
   sets — and read contract type from the same card while you are there, since
   `ICA - LICA - …` rows can sit open for weeks as a legal FAIL.
4. Classify each row VERIFIED | CORRECTED | EXPIRED | ROLLING in the report, and
   reconcile the enumeration count against the API's own reported total (a large
   shortfall means pagination degraded, not that everything expired).

## 7. Saved-page label extraction — ICRC / UNICEF / UNOPS cookie shells

These three portals save the page WITH its cookie banner and nav, so the first ~16
lines read `Modify Cookie Preferences / Reject All Cookies / Accept All Cookies /
Skip to main content`. A generic header grep (`^#|Grade|Duty|Deadline|Department`)
then returns nothing — that is a shell, not a malformed JD, and the real JD sits
below it.

Read the decisive fields by slicing 200–250 chars after the label in the RAW text,
then stripping tags. Never regex a tag-stripped dump for the label: the value sits
in the next element behind a long attribute blob, so the label prints with an empty
value and reads as missing data.

| Portal | Label to slice | What it yields |
|---|---|---|
| ICRC | `Contract Type:` | open-ended / fixed term / max term |
| ICRC | `Education & Professional Background` | degree, years, certifications |
| ICRC | `Application deadline:` | textual date, e.g. `Thursday, 19 November 2026` |
| UNICEF | `Closing at:` | `18 Nov 2026 - 09:55 AEDT` — the live page carries NO `Deadline:` label, so an anchor-"Deadline" browser probe answers "anchor absent" on a full 15 KB body and reads as a portal failure. Timezone varies per posting (AEDT, CET…): `09:55 AEDT` = `23:55 CET` the PREVIOUS day, and that CET date is what the tracker records |
| UNOPS | `General Information` | Position Title, Duty Station(s), Seniority Level, ICS Level, Contract Type, Contract Level, Posting Start/End Date |

**ICRC states no grade.** No band letter appears on the saved page, so judge
seniority from the years and scope in the requirements block (`10+ years …
including 4+ years …`) — grepping for `C1`/`B3`/`P3` finds nothing and reads as
missing data. A posting whose requirements name 4+ years of production Kubernetes /
GPU / MLOps work, a 10-year platform specialisation, or a named vendor certification
is a specialist engineering post whatever its title, and the hard-tool gate ends it
before the P1–P8 pass rather than after it.

## Read the DROPPED lines, not just the drop count

A gate's reason string can itself be the defect. `broad_scan_keywords.should_fetch_jd`
tested its TIER-2 `non_tech_indicators` set (`human resources`, `recruitment`, `payroll`…)
against the WHOLE JD body. Every UN posting carries the `THE UNITED NATIONS DOES NOT
CHARGE A FEE AT ANY STAGE OF THE RECRUITMENT PROCESS` boilerplate, so in-lane ICT titles
were logged as `DROPPED … -- Non-technical HR role` (2026-11-06: `IT Consultant (Systems
maintenance and database management)` — the one tracker-worthy find of that wave — plus
two other IT consultants). Fixed by testing `_normalize(title)` instead of the body;
drops fell 40 → 13 and every survivor was a genuine non-match (translators, language
teachers, driver, firefighter, Spanish-language internships).

Rule: an HR/ops exclusion belongs on the TITLE. A body-wide keyword test over employer
boilerplate produces confident, well-logged, wrong drops — and because the DROPPED line
names a plausible reason, the log reads as a correct decision.
