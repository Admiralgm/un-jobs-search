# Ad-hoc single-vacancy check (screenshot, forwarded notice, or link)

Use when User forwards ONE vacancy — typically a phone screenshot showing only the
title and employer — and says "check this". This is a check, not a scan: no Phase 0
wave, no portal sweep, no tracker write.

## Procedure

1. **Resolve the numeric id.** A screenshot carries none. `web_search "<exact quoted
title>" <organisation>` returns the portal's JobDetail URL **with the numeric id**,
   and the search snippet usually already carries duty station · seniority · posting
   end date. Do not guess a URL from the title slug: portals route on the id.
2. **Extract the full card ONCE.** For Avature/UNOPS hand the JobDetail URL to
   `web_extract`; for other portals use their documented route (see the portal's
   section in SKILL.md). A page with no General Information block and no
   minimum-requirements text is a truncated render, not a JD — retry once with a
   browser tab (`document.body.innerText`) before saying anything about the role.
3. **Run the legal gates before any scoring pass:**
   - Contract Type — `ICA - LICA` is a local duty-station hire (legal FAIL
     off-station); `ICA - IICA` is international.
   - Duty station, residency and work authorisation as stated, never inferred.
   - ICS level or grade against the P-3 floor.
   - Mandatory languages — check the JD's requirement line, not the geography.
   - Degree/credential and its equivalency clause.
   - Live closing date from the card, not from a search snippet.
4. **Score manually** — engine v7.0.0, full JD, eight parameters, one-by-one. Report
   `raw → cap → final`; a bare raw number misrepresents a role that a mandatory gap
   has capped.
5. **Read `Publication for: Partner` correctly** and say it in the report: the
   contract is UNOPS but supervision and the work sit with the partner agency. That
   changes who the hiring manager is and whose mandate the narrative must match.
6. **Report, do not write.** `TRACKER_WRITE = false` unless User asks for the row.
   Close with the decision (`APPLY` / `HOLD` / `DO_NOT_PURSUE`), the strongest
   requirement met, and the one gap that drove the cap, so he can decide without
   reopening the JD.
   **Read a conditional tracking instruction literally.** "Scan the portals that
   contain these and check if we need to start tracking them" is a scan-session
   mandate PLUS a conditional row instruction: write every vacancy that clears the
   SKILL.md entry-gate tests (legal PASS · in-lane · deadline live-verified today ·
   fit ≥65 · VID in neither tracker nor archive) and report only the ones that fail
   a test. A bare "check this" with no scan or tracking wording stays check-only —
   score, report, write nothing.

## Output shape

Short classification table (organisation, id, duty station, grade, contract,
posted/closing, languages) → legal verdict with the gate that decides it → the
scoring table with the arithmetic line → two or three bullets on strongest evidence
/ adjacent evidence / the gap → one-line decision. He reads the decision and the gap
first; keep the narrative under that.

## LinkedIn post, roundup list, or short link

User often forwards a LinkedIn link instead of a vacancy. Treat it as a LEAD LIST,
never as evidence about what is open.

1. **Resolve to the POST, not the role.** `lnkd.in/p/<code>` answers a 301 to
   `/feed/update/urn:li:activity:<id>` on a plain header request. Short links pasted
   INSIDE a post body (`lnkd.in/<code>`) usually do NOT resolve by curl — they return
   themselves — so stop chasing them and identify the role by its exact title.
2. **Read the post without a login** through the public embed:
   `https://www.linkedin.com/embed/feed/update/urn:li:activity:<id>`. The full
   commentary sits in `og:description` / `twitter:description`. A `web_extract` of the
   `/feed/update/` URL succeeds only intermittently (403); the embed route is the
   dependable one.
3. **Date the post before believing any deadline year.** `epoch_ms = int(activity_id)
   >> 22` decodes the publish timestamp. A roundup's "By 8 November" is meaningless
   until you know whether the post is this week's or last quarter's — never infer the
   year from surrounding chat ("last month's UNGA").
4. **Triage by deadline against live TODAY, not by list order.** In a weekly roundup
   most items are already closed; only future-dated ones are candidates at all.
5. **Verify each survivor on the EMPLOYER's portal.** A roundup or aggregator can lag a
   withdrawal, and an employer page can close early; when the two disagree the employer
   wins. Never report "closed" from an aggregator alone, or "open" from a post alone.
6. **Prove absence by enumeration, not by the portal's search box.** Fuzzy `searchText`
   returns loosely related titles, so a miss proves nothing: enumerate the tenant's open
   requisitions (empty query, paged via cxs `limit`/`offset`) and filter the titles
   locally. That is what settles "not open".
7. **Report the whole list compactly** (role · org · location · grade · close date ·
   status) and separate what is NEW for him from what is already handled. A post that
   re-announces roles already scored is a confirmation, not a find — check tracker AND
   archive by VID and title fragment before calling anything new.
8. **Sibling roles collide in the 47-char title window.** Two roles sharing a long
   prefix ("Senior Manager, Geneva Digital Inclusion Ecosystem …") render identically and
   the row cannot be identified without reading the VID. Keep the official title in the
   JD and the report, but start the tracker display title with the distinguishing words.

## Pitfalls

- A screenshot with no id is not a reason to ask him for the link — the exact-title
  search resolves it in one call, and asking costs a round-trip he does not want.
- Do not treat a partner-branded UNOPS posting as a UNOPS-mandate role, and do not
  treat `IICA` as staff: it is an international individual contractor agreement.
- A compound mandatory requirement is scored on its weakest decisive element; bank
  the easy half as `DIRECT` and the score stops showing the real gap.
- Never write a tracker row for a check-only request, however strong the fit.

## Already-tracked enquiry — "am I tracking this?" / "track it now"

A forwarded post or link can name vacancies that are ALREADY rows. Answer from the
files first, then prove the row is current:

1. **Grep by id AND by a short title fragment.** The tracker truncates titles at
   ~47 chars with a trailing `…`, so a full-title grep returns nothing and reads as
   "not tracked". Grep the VID (`WB_38653`, `UNOPS_4761`) plus two or three
   distinctive words, across BOTH `UN-VACANCIES-TRACKER.txt` and
   `UN-VACANCIES-ARCHIVE.txt`.
2. **Map the portal URL to the VID convention** — World Bank CSOD
   `requisition/<N>` → `WB_<N>`; that is the id the scan wrote.
3. **One live re-check of the deadline before confirming.** A row is only "tracked"
   if its deadline is still the portal's. World Bank: one fetch of the CSOD
   requisition, read `Closing Date: MM/DD/YYYY` plus the `International Recruitment` /
   `Local Recruitment` line and the `Grade` cell from that same page (`ValidThrough` is
   exactly +1 day — corroboration only, never a correction).
4. **Then report the existing row and write NOTHING.** Ids are unique per row:
   re-adding one duplicates the vacancy and breaks the 1..N numbering and the aligner
   count. "Track it now" for a VID already in the open table means confirm + live
   verify, not insert — say plainly that no row was added and which row already holds
   it (number, score band, Applied flag).

### "I already applied to X" — resolve to the EXACT ad first

1. **One portal runs whole FAMILIES of near-identical ads under different ids** (ECB
   alone has several "Market Infrastructure Expert … Digital Euro" postings), so a
   title-level hit proves coverage of *a* sibling, not *the* ad he applied to. Pick
   the ad by its distinguishing words and read that ad's own VID.
2. Grep that VID plus a title fragment across BOTH files. An applied vacancy is
   normally already in the archive as `APPLIED: YES` — that is the finished state:
   no row, no action; say which entry holds it.
3. If the archive holds only a DIFFERENT sibling ad, surface the ambiguity and ask
   which ad he applied to — never treat sibling coverage as confirmation, and never
   add a live row for an applied vacancy either way.
