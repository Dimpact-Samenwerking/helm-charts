#!/usr/bin/env python3
"""Findings per flow for the release-notes skill: tests, security reviews, image scanner, hosting standards.

issue_counts.py <version> <out.json> [--baseline B] [--since YYYY-MM-DD] [--until YYYY-MM-DD]
                [--clones-dir DIR]

Reads the index (README.md) of Dimpact-Samenwerking/PodiumD-Known-Issues at the
start and the end of the release period, and the issues of
Dimpact-Samenwerking/image-scanner with the label chart:podiumd-<version>.
Writes one JSON bundle with counts only, and prints a summary.

Index, per flow (the Source column decides the flow, see FLOWS):
- open: rows that still need work, per severity; mitigated, known_no_action and
  wont_fix are counted apart.
- fixed_not_released: merged, but possibly for a later release.
- new: rows that were not in the index at the start of the period.
- fixed: rows that moved to "Fixed" in the period.
new and fixed are null when the index at the start cannot be read (another
layout, or a malformed hand-written table; both only in older versions).
Sources outside the four flows count under "other".

Accepted risks: every open row whose report has an `accepted:` header line for
this release (`<who>, <YYYY-MM-DD>, <release>: <reason>`, SEVERITY.md of the
known-issues repository), with its severity, what and who accepted it why.
They stay in the open counts.

Image scanner: every finding of the scan of this chart version, by the outcome
of the review; the four outcomes add up to the total. The scanner keeps the
chart label up to date only for the versions it still scans, so count a release
while it is current. Findings judged above low are also rows in the index
(source "cve review"): never add the two up.

Period and clones: as in repo_metrics.py.
"""

import argparse
import collections
import json
import os
import re
import subprocess
import sys
import tempfile

# python3 -I leaves the script's own directory out of the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import repo_metrics as rm  # noqa: E402

KNOWN_ISSUES = "Dimpact-Samenwerking/PodiumD-Known-Issues"
IMAGE_SCANNER = "Dimpact-Samenwerking/image-scanner"
SEVERITIES = ("Critical", "High", "Medium", "Low", "Info")
# Flow, name in the notes (Dutch), Source values (regex, full match).
FLOWS = [
    ("tests", "Testbevindingen", r"test|log check|log triage|podiumd-minikube|podiumd-tests session"),
    ("security_reviews", "Securityreviews", r"security review|chart re-check|hardening|\d+\.\d+\.\d+ review"),
    ("image_scanner", "Image-scanner (CVE's boven laag)", r"cve review"),
    ("hosting_standards", "Hostingstandaarden", r"hosting standards.*"),
]
OTHER = ("other", "Overig")
OPEN = {"Needs triage", "To do", "In a PR", "Fixed upstream, needs an upgrade", "Waiting on upstream"}
APART = {"Mitigated": "mitigated", "Known, no action planned": "known_no_action", "Won't fix": "wont_fix",
         "Fixed, not released": "fixed_not_released"}
FIXED = "Fixed"
HEADER = ["Severity", "Issue", "Component", "What", "Fix or next step", "Last check", "Source"]
CELL = re.compile(r"(?<!\\)\|")
MAX_ISSUES = 5000
ABOVE_LOW = {"medium", "high", "critical"}
# SEVERITY.md: accepted: <who>, <YYYY-MM-DD>, <release>: <reason>
ACCEPTED = re.compile(r"(?P<who>.+?), (?P<date>\d{4}-\d{2}-\d{2}), (?P<release>[^:]+): (?P<reason>.+)")


def index_rows(readme):
    """{issue id: (state, severity, source, what, report path)} of the index; None when it has another layout."""
    rows, state, in_table = {}, None, False
    for line in readme.splitlines():
        if line.startswith("## "):
            state, in_table = line[3:].strip(), False
        if not line.startswith("|"):
            in_table = False
            continue
        cells = [c.strip() for c in CELL.split(line.strip())[1:-1]]
        if cells == HEADER:
            in_table = True
        elif in_table and cells[0] in SEVERITIES:
            if len(cells) != len(HEADER):
                raise ValueError(f"index row with {len(cells)} cells under {state!r}")
            if state not in OPEN and state not in APART and state != FIXED:
                raise ValueError(f"unknown state {state!r} in the index: add it to OPEN or APART")
            # The link text: a report that is renamed keeps its id.
            link = re.match(r"\[([^\]]+)\]\(([^)]+)\)", cells[1])
            issue = link[1] if link else cells[1]
            if issue in rows:
                raise ValueError(f"issue {issue!r} is twice in the index")
            rows[issue] = (state, cells[0], cells[6], cells[3], link[2] if link else None)
    return rows or None


def flow_of(source):
    return next((key for key, _, pattern in FLOWS if re.fullmatch(pattern, source)), OTHER[0])


def flow_counts(rows, before):
    flows = {}
    for key, name in [(k, n) for k, n, _ in FLOWS] + [OTHER]:
        own = {i: r for i, r in rows.items() if flow_of(r[2]) == key}
        severities = collections.Counter(r[1] for r in own.values() if r[0] in OPEN)
        entry = {"notes_name": name, "rows": len(own), "open": sum(severities.values()),
                 "open_per_severity": {s: severities[s] for s in SEVERITIES}}
        for state, field in APART.items():
            entry[field] = sum(r[0] == state for r in own.values())
        entry["new"] = None if before is None else sum(i not in before for i in own)
        entry["fixed"] = None if before is None else sum(
            r[0] == FIXED and before.get(i, ("",))[0] != FIXED for i, r in own.items())
        flows[key] = entry
    return flows


def report_header(text):
    """The `key: value` lines of a report's leading HTML comment."""
    block = re.match(r"<!--\n(.*?)\n-->", text, re.DOTALL)
    if not block:
        return {}
    return dict(line.split(": ", 1) for line in block[1].splitlines() if ": " in line)


def accepted_risks(rows, read_report, version):
    """Open rows whose report accepts the risk for this release; the rest with an `accepted:` line apart."""
    accepted, elsewhere = [], []
    for issue, (state, severity, _, what, report) in rows.items():
        # Rows can also link to a triage note; only a report in issues/ has the header.
        line = None
        if report and report.startswith("issues/") and state in OPEN:
            line = report_header(read_report(report)).get("accepted")
        if not line:
            continue
        m = ACCEPTED.fullmatch(line.strip())
        entry = {"issue": issue, "severity": severity, "what": what, "accepted": line.strip()}
        if m and m["release"].strip() == version:
            accepted.append(entry | {"who": m["who"], "date": m["date"], "reason": m["reason"]})
        else:
            elsewhere.append(entry)
    return accepted, elsewhere


def known_issues(clones_dir, since, until, version):
    with tempfile.TemporaryDirectory() as tmp:
        path = rm.clone(KNOWN_ISSUES, clones_dir, tmp)
        ref = rm.default_ref(path)

        def show(commit, file):
            return rm.run(["git", "show", f"{commit}:{file}"], cwd=path)

        def rows_at(commit):
            return index_rows(show(commit, "README.md")) if commit else None

        end = rm.window_head(path, ref, until)
        rows = rows_at(end)
        accepted, elsewhere = accepted_risks(rows or {}, lambda report: show(end, report), version)
        try:
            before = rows_at(rm.window_head(path, ref, since))
        except ValueError:  # hand-written tables from before bin/render
            before = None
    if rows is None:
        raise ValueError("the index at the end of the period has another layout")
    others = collections.Counter(r[2] for r in rows.values() if flow_of(r[2]) == OTHER[0])
    return {"flows": flow_counts(rows, before), "other_sources": dict(others),
            "accepted_risks": accepted, "accepted_other_release": elsewhere}


def review_outcome(labels, is_open):
    """A person's triage: label wins over the local model's score: label (image-scanner's own rule)."""
    def level(family):
        return next((name.removeprefix(family) for name in labels if name.startswith(family)), None)

    verdict = level("triage:") or level("score:")
    if verdict in ABOVE_LOW:
        return "above_low"
    # Reopened by the scanner: the low verdict is from before the facts changed.
    if is_open and (verdict is None or "review:needed" in labels):
        return "awaiting_review"
    return "low" if verdict else "closed_without_review"


def image_scanner(version):
    issues = json.loads(rm.run(["gh", "issue", "list", "-R", IMAGE_SCANNER, "--state", "all", "-L", str(MAX_ISSUES),
                                "--label", f"chart:podiumd-{version}", "--json", "state,labels"]))
    if not issues:
        raise ValueError(f"no image-scanner issue has the label chart:podiumd-{version}: not scanned yet")
    if len(issues) == MAX_ISSUES:
        raise ValueError(f"{MAX_ISSUES} issues or more: raise MAX_ISSUES")
    outcome, severity, still_open = collections.Counter(), collections.Counter(), 0
    for issue in issues:
        labels = {label["name"] for label in issue["labels"]}
        is_open = issue["state"] == "OPEN"
        still_open += is_open
        severity["critical" if "critical" in labels else "high" if "high" in labels else "other"] += 1
        outcome[review_outcome(labels, is_open)] += 1
    return {"total": len(issues), "open": still_open,
            "scanner_severity": {k: severity[k] for k in ("critical", "high", "other")},
            "outcome": {k: outcome[k] for k in ("above_low", "low", "awaiting_review", "closed_without_review")}}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("version")
    ap.add_argument("out")
    ap.add_argument("--baseline")
    ap.add_argument("--since")
    ap.add_argument("--until")
    ap.add_argument("--clones-dir", default=os.path.expanduser("~/IdeaProjects"))
    a = ap.parse_args()
    baseline, since, until = rm.release_period(a.version, a.baseline, a.since, a.until)

    out = {"target": a.version, "baseline": baseline, "since": since.isoformat(), "until": until.isoformat()}
    for key, count in (("known_issues", lambda: known_issues(a.clones_dir, since, until, a.version)),
                       ("image_scanner", lambda: image_scanner(a.version))):
        try:
            out[key] = count()
        except (RuntimeError, OSError, ValueError, subprocess.SubprocessError) as e:
            out[key] = {"error": str(e)[:300]}
    with open(a.out, "w", encoding="utf-8") as f:
        json.dump(out, f, indent=1, ensure_ascii=False)

    print(f"{since.isoformat()} to {until.isoformat()} (baseline {baseline}, target {a.version})")
    index, scan = out["known_issues"], out["image_scanner"]
    for key, e in index.get("flows", {}).items():
        print(f"{key:18} open {e['open']:3} {e['open_per_severity']}, new {e['new']}, fixed {e['fixed']}, "
              f"fixed not released {e['fixed_not_released']}, mitigated {e['mitigated']}")
    if index.get("other_sources"):
        print(f"other sources: {index['other_sources']}")
    for risk in index.get("accepted_risks", []):
        print(f"accepted risk: {risk['issue']} ({risk['severity']}) by {risk['who']}, {risk['date']}: {risk['reason']}")
    for risk in index.get("accepted_other_release", []):
        print(f"accepted for another release or unreadable: {risk['issue']}: {risk['accepted']}")
    if "error" not in scan:
        print(f"image-scanner findings: {scan['total']}, {scan['open']} open, {scan['outcome']}")
    errors = [f"{key}: {out[key]['error']}" for key in ("known_issues", "image_scanner") if "error" in out[key]]
    if errors:
        sys.exit("\n".join(errors))


if __name__ == "__main__":
    main()
