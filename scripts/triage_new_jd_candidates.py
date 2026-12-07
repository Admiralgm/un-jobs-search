#!/usr/bin/env python3
"""READ-ONLY post-scan triage: list NEW ICT-titled JD candidates to score.

After a full `run_broad_scan.py` wave, hundreds of new JD files land in
JD_FILES/. Most are correctly triaged OUT (programme, admin, national, MEL).
This script narrows the wave to the ICT-core candidates that need a manual
scoring pass, with NO network calls and NO tracker writes.

Usage:
    python3 triage_new_jd_candidates.py --since '2026-10-09 17:44'
    python3 triage_new_jd_candidates.py --since '2026-10-09 17:44' --agency UN_UNICEF
    python3 triage_new_jd_candidates.py --since-hours 24

Why not `find -newermt`: BSD find's `-newermt` is fine, but comparing mtimes in
Python lets us apply the ICT include/reject regexes in the SAME pass and print a
clean scored-candidate list instead of 386 raw filenames.

PITFALL (why the naive filter returns 0): a single `re.search(ICT, name)` over
`<agency>_<id>_<Title>.md` filenames matches nothing ICT-specific because the
AGENCY prefix and numeric id dominate; build the ICT test on the TITLE segment
only (strip the `AGENCY_ID_` prefix) and apply REJECT first. Also strip the
`httpstalentecbeuropa`-style junk some ECBs carry.
"""
import argparse, re, datetime
from pathlib import Path

WORKDIR = Path("~/Downloads/DATA_REPOSITORY/WORKDIR")
JD = WORKDIR / "JD_FILES"

# ICT-core title signals (broad — scrape wide, disqualify at manual scoring)
ICT = re.compile(
    r"(ICT|information technolog|information system|\bdata\b|\bAI\b|artificial intel|"
    r"machine learn|cyber|telecom|\bnetwork|software|developer|engineer|architect|"
    r"\banalyst|\bproduct|innovat|technolog|automation|knowledge manage|platform|"
    r"\bcloud|infrastructur|\bweb\b|application|programm|business intelligence|"
    r"database|solution|computer|digital|\bsystems?\b)", re.I)

# Non-ICT professions the portal may categorise as 'digital/innovation' anyway
REJECT = re.compile(
    r"(intern|trainee|volunteer|nurse|doctor|medical|clinic|nutrition|agricultur|"
    r"teacher|driver|ombud|counsell|speechwriter|chef|cook|cleaner|security guard|"
    r"admin assistant|administrative assistant|finance assistant|budget assistant|"
    r"communications assistant|HR assistant|humanitarian|water and habitat|watHab|"
    r"programme assistant|programme associate|programme officer|programme specialist|"
    r"programme analyst|policy officer|policy advisor|portfolio advisor|investment officer)", re.I)


def title_of(stem: str) -> str:
    # <AGENCY>_<id>_<Title...>  ->  <Title...>
    m = re.match(r"[A-Za-z]" + r"[A-Za-z_]*?_(?:\d|https)\S*?_(.+)$", stem)
    return m.group(1) if m else stem


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", help="mtime cutoff 'YYYY-MM-DD HH:MM' (local)")
    ap.add_argument("--since-hours", type=float, help="alternative: hours back from now")
    ap.add_argument("--agency", help="limit to one JD_FILES subdir, e.g. UN_UNICEF")
    a = ap.parse_args()

    if a.since_hours is not None:
        cut = datetime.datetime.now() - datetime.timedelta(hours=a.since_hours)
    elif a.since:
        cut = datetime.datetime.strptime(a.since, "%Y-%m-%d %H:%M")
    else:
        raise SystemExit("need --since or --since-hours")

    dirs = [JD / a.agency] if a.agency else sorted(p for p in JD.iterdir() if p.is_dir())
    total = 0
    cands = []
    for d in dirs:
        for f in sorted(d.iterdir()):
            if f.suffix != ".md":
                continue
            try:
                mt = datetime.datetime.fromtimestamp(f.stat().st_mtime)
            except OSError:
                continue
            if mt < cut:
                continue
            total += 1
            t = title_of(f.stem)
            if REJECT.search(t):
                continue
            if ICT.search(t):
                cands.append((d.name, f.name))
    print(f"window since {cut:%Y-%m-%d %H:%M} | touched .md files: {total}")
    print(f"ICT-titled candidates to score: {len(cands)}")
    for ag, name in cands:
        print(f"  [{ag}] {name}")
    print("\nNEXT: read each candidate's FULL JD body, score MANUALLY per engine v7.0.0,"
          " write via insert_tracker_row.py (quoted --org/--title). This helper is"
          " read-only and never scores or writes.")


if __name__ == "__main__":
    main()
