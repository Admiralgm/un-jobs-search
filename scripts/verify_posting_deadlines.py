#!/usr/bin/env python3
"""Verify live posting deadlines on JS-rendered career portals via Camoufox.

Each URL opens in its own tab; ``document.body.innerText`` is read after a render
wait and the text following ``--anchor`` is printed. Built for portals whose
deadline is invisible to curl: UNOPS/Avature JobDetail cards, CSOD requisitions,
and any SPA that renders the closing date client-side.

Usage:
    python3 verify_posting_deadlines.py URL [URL ...]
    python3 verify_posting_deadlines.py --anchor "Closing Date" --wait 20 URL1 URL2

Options:
    --anchor TEXT     label to locate (default: "Posting End Date")
    --wait SECONDS    render wait per tab (default: 14)
    --span N          characters printed after the anchor (default: 80)
    --host URL        Camoufox server (default: http://localhost:9377)
    --user / --session  REST identity (defaults: AGENT / unjobs)

Notes:
  * Keep a run to <=6 URLs; the server degrades after ~10-15 tab operations.
  * Server must be up — `launchctl kickstart -k gui/$(id -u)/com.hermes.camoufox`
    or `/opt/homebrew/bin/camofox server start --port 9377`.
  * Do NOT use this for portals that answer plain curl (INSPIRA API, UNICEF
    detail, UNESCO detail, ICRC, Workday cxs, World Bank ValidThrough).

Exit code: 0 when every URL produced anchor text, 2 when at least one failed.
"""
import argparse
import json
import sys
import time
import urllib.request


def post(host, path, payload, timeout=90):
    req = urllib.request.Request(
        host + path,
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode())


def text_of(result):
    for key in ("result", "value", "data", "text"):
        value = result.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return ""


def check(host, user, session, url, anchor, wait, span):
    tab = post(host, "/tabs", {"userId": user, "sessionKey": session, "url": url})
    tab_id = tab.get("tabId") or tab.get("id")
    if not tab_id:
        return None, "tab create failed: %s" % json.dumps(tab)[:160]
    time.sleep(wait)
    try:
        result = post(host, "/tabs/%s/evaluate" % tab_id,
                      {"userId": user, "expression": "document.body.innerText"})
    except Exception as exc:  # noqa: BLE001 - report, do not abort the batch
        return None, "evaluate failed: %s: %s" % (type(exc).__name__, str(exc)[:120])
    body = text_of(result)
    if not body:
        return None, "empty body (len=%d) %s" % (len(body), json.dumps(result)[:120])
    pos = body.find(anchor)
    if pos < 0:
        return None, "anchor %r absent (body len=%d)" % (anchor, len(body))
    snippet = " ".join(body[pos:pos + span].split())
    return snippet, None


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("urls", nargs="+")
    parser.add_argument("--anchor", default="Posting End Date")
    parser.add_argument("--wait", type=int, default=14)
    parser.add_argument("--span", type=int, default=80)
    parser.add_argument("--host", default="http://localhost:9377")
    parser.add_argument("--user", default="AGENT")
    parser.add_argument("--session", default="unjobs")
    args = parser.parse_args(argv)

    failures = 0
    for url in args.urls:
        snippet, error = check(args.host, args.user, args.session, url,
                               args.anchor, args.wait, args.span)
        if snippet:
            print("OK   %s\n     %s" % (url, snippet))
        else:
            failures += 1
            print("FAIL %s\n     %s" % (url, error))
    print("-- %d/%d OK" % (len(args.urls) - failures, len(args.urls)))
    return 0 if failures == 0 else 2


if __name__ == "__main__":
    sys.exit(main())
