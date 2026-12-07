#!/usr/bin/env python3
"""triage_pretoday_unscored.py — READ-ONLY.

Post-scan step for UN-JOBS-SEARCH. `audit_unscored.py` reports the WHOLE window
(default 3 days), which mostly repeats the wave that just ran. This script lists the
subset that is OLDER than the current wave and carries an ICT stem — i.e. the
postings a PREVIOUS session dumped into JD_FILES/ and never scored or consciously
discarded. That is the "invisible posting" failure mode: on disk, absent from tracker
and archive, never surfaced again (same class as the ICRC ICT Coordinator miss).

Each survivor must be scored MANUALLY from the full JD (engine v7.0.0) or discarded
with one line of reason in the scan report. This script never scores and never writes.

Usage (venv python, runnable from anywhere):
  ~/.venv/bin/python3 \
    <skill_dir>/scripts/triage_pretoday_unscored.py [--days 3] [--cutoff 'YYYY-MM-DD HH:MM']

--cutoff defaults to the mtime of the newest logs/Broad_SCAN_REPORT_*.json, i.e. the
start of the wave that just ran.
"""
import argparse
import datetime
import glob
import os
import re
import subprocess
import sys
from pathlib import Path

WORKDIR = Path("~/Downloads/DATA_REPOSITORY/WORKDIR")
PY = "~/.venv/bin/python3"
AUDIT = WORKDIR / "scripts" / "audit_unscored.py"

# In-lane title stems — deliberately broad; precision comes from the manual pass.
STEMS = re.compile(
    r"(information|ict|\bit\b|data|cyber|digital|artificial intelligence|\bai\b|"
    r"software|cloud|system|telecom|network|architect|engineer|technolog|"
    r"innovation|product owner|knowledge management)",
    re.I,
)
# Population / level triage-outs — never worth a scoring pass.
REJECT = re.compile(r"(intern|trainee|stagiaire|volunteer|chauffeur|mechanic)", re.I)


def cutoff_from_logs():
    reps = glob.glob(str(WORKDIR / "logs" / "Broad_SCAN_REPORT_*.json"))
    if not reps:
        return None
    return os.path.getmtime(max(reps, key=os.path.getmtime))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=3, help="audit window (default 3)")
    ap.add_argument("--cutoff", help="'YYYY-MM-DD HH:MM' — keep entries older than this")
    a = ap.parse_args()

    if a.cutoff:
        cut = datetime.datetime.strptime(a.cutoff, "%Y-%m-%d %H:%M").timestamp()
    else:
        cut = cutoff_from_logs()
        if cut is None:
            print("No logs/Broad_SCAN_REPORT_*.json found — pass --cutoff explicitly.")
            return 1

    proc = subprocess.run(
        [PY, str(AUDIT), "--days", str(a.days)],
        capture_output=True, text=True, cwd=str(WORKDIR),
    )
    paths = [l.split()[-1] for l in proc.stdout.splitlines() if l.strip().startswith("!")]

    pre, ict = [], []
    for p in paths:
        f = WORKDIR / p
        if not f.exists() or f.stat().st_mtime >= cut:
            continue
        pre.append(p)
        if STEMS.search(f.stem) and not REJECT.search(f.stem):
            ict.append(p)

    print("window=%dd  audit_total=%d  pre_cutoff=%d  pre_cutoff_ict=%d"
          % (a.days, len(paths), len(pre), len(ict)))
    for p in sorted(ict):
        print("  ", p)
    if ict:
        print("\nScore each MANUALLY from the full JD (engine v7.0.0), or record a "
              "one-line discard reason in the scan report.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
