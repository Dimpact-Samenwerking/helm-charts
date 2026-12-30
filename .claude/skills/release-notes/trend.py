#!/usr/bin/env python3
"""Weekly trend for the release-notes skill: known issues per flow and the podiumd-tests test count,
with the PodiumD releases marked.

trend.py <out-dir> [--since YYYY-MM-DD] [--until YYYY-MM-DD] [--clones-dir DIR]

Writes to <out-dir>:
- trend.json: one entry per week (Monday 00:00 UTC to the next Monday) and the releases;
- known-issues-open.svg: open known issues per flow at the end of each week;
- known-issues-resolved.svg: known issues resolved per week, per flow;
- tests.svg: test functions in podiumd-tests at the end of each week;
- trend.md: the same numbers as tables, in Dutch, for the notes.

Known issues (Dimpact-Samenwerking/PodiumD-Known-Issues): the index (README.md) as it was at the end of
each week, read with issue_counts.index_rows, so the flows and the open states are the same as in
"Bevindingen in cijfers".
- open: rows in an open state (issue_counts.OPEN).
- new: rows that were not in the index at the end of the week before.
- resolved: rows that reached "Fixed" or "Fixed, not released" in the week, and were in neither
  state at the end of the week before. A row counts once: its later move from "Fixed, not released"
  to "Fixed" is not a second resolve.
The index has the rendered layout, with a Source column, since early November 2026. A week whose
index cannot be read (an older layout, a malformed row) takes the newest readable commit of that
week; a week without one is null ("niet gemeten").

Tests (infonl/podiumd-tests): the test functions (`def test_...`) in tests/ (the suite that tests an
environment) and in unit_tests/ (the tests of the tool itself), at the end of each week. A
parametrised test counts once, so a run reports more test cases than this.

Releases: the GitHub releases podiumd-X.Y.Z of Dimpact-Samenwerking/helm-charts (snapshot tags left
out), by publication date.

Disclosure: counts only. No component, image, package or CVE.
"""

import argparse
import datetime as dt
import json
import os
import re
import sys
import tempfile
from xml.sax.saxutils import escape

# python3 -I leaves the script's own directory out of the path.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import issue_counts as ic  # noqa: E402
import repo_metrics as rm  # noqa: E402

TESTS = "infonl/podiumd-tests"
RESOLVED = {ic.FIXED, "Fixed, not released"}
FLOW_KEYS = [k for k, _, _ in ic.FLOWS] + [ic.OTHER[0]]
FLOW_NAMES = dict([(k, n) for k, n, _ in ic.FLOWS] + [ic.OTHER])
TEST_DIRS = [("tests", "Suite (tests/)"), ("unit_tests", "Eigen tests van de tool (unit_tests/)")]
TEST_DEF = r"^\s*(async\s+)?def test_"
RELEASE_TAG = re.compile(r"podiumd-(\d+\.\d+\.\d+)$")
# Look back at most this many commits for a readable index within a week.
MAX_LOOKBACK = 60

# Default categorical palette of the dataviz skill, light mode, in fixed slot order.
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
SURFACE, INK, INK_2, GRID, RELEASE = "#ffffff", "#1f1f1f", "#5c5c5c", "#e6e6e6", "#8a8a8a"
FONT = "system-ui, -apple-system, 'Segoe UI', Roboto, sans-serif"


def weeks(since, until):
    """Week starts (Mondays, UTC) from the week that holds since up to the week that holds until."""
    start = dt.datetime.combine(since - dt.timedelta(days=since.weekday()), dt.time(), dt.timezone.utc)
    out = []
    while start.date() <= until:
        out.append(start)
        start += dt.timedelta(days=7)
    return out


def readable_index(path, ref, moment, cache):
    """(commit time, rows) of the newest commit before moment whose index can be read, or (None, None)."""
    commits = rm.run(["git", "rev-list", f"-{MAX_LOOKBACK}", f"--before={moment.isoformat()}", ref],
                     cwd=path).split()
    for commit in commits:
        if commit not in cache:
            try:
                rows = ic.index_rows(rm.run(["git", "show", f"{commit}:README.md"], cwd=path, check=False))
            except ValueError:
                rows = None
            when = rm.run(["git", "show", "-s", "--format=%cI", commit], cwd=path).strip()
            cache[commit] = (when, rows)
        if cache[commit][1] is not None:
            return cache[commit]
    return None, None


def known_issue_weeks(clones_dir, starts, cutoff):
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        path = rm.clone(ic.KNOWN_ISSUES, clones_dir, tmp)
        ref, cache = rm.default_ref(path), {}
        snapshots = [readable_index(path, ref, min(s, cutoff), cache)
                     for s in starts + [starts[-1] + dt.timedelta(days=7)]]
    for i, start in enumerate(starts):
        (_, before), (when, rows) = snapshots[i], snapshots[i + 1]
        if rows is None:
            out.append({"week": start.date().isoformat(), "index_at": when, "flows": None})
            continue
        flows = {}
        for key in FLOW_KEYS:
            own = {i: r for i, r in rows.items() if ic.flow_of(r[2]) == key}
            entry = {"open": sum(r[0] in ic.OPEN for r in own.values()), "new": None, "resolved": None}
            prev = {i for i, r in (before or {}).items() if ic.flow_of(r[2]) == key}
            # No id in common with the week before: the rows were renamed, so new and resolved are not measured.
            renamed = bool(prev and own and prev.isdisjoint(own))
            if before is not None and not renamed:
                entry["new"] = sum(i not in before for i in own)
                entry["resolved"] = sum(r[0] in RESOLVED and before.get(i, ("",))[0] not in RESOLVED
                                        for i, r in own.items())
            flows[key] = entry
        out.append({"week": start.date().isoformat(), "index_at": when, "flows": flows})
    return out


def test_weeks(clones_dir, starts, cutoff):
    out = []
    with tempfile.TemporaryDirectory() as tmp:
        path = rm.clone(TESTS, clones_dir, tmp)
        ref = rm.default_ref(path)
        for start in starts:
            end = min(start + dt.timedelta(days=7), cutoff)
            commit = rm.run(["git", "rev-list", "-1", f"--before={end.isoformat()}", ref], cwd=path).strip()
            entry = {"week": start.date().isoformat(), "commit": commit[:8] or None}
            for folder, _ in TEST_DIRS:
                if not commit:
                    entry[folder] = None
                    continue
                grep = rm.run(["git", "grep", "-c", "-E", TEST_DEF, commit, "--", f"{folder}/*.py"],
                              cwd=path, check=False)
                entry[folder] = sum(int(line.rsplit(":", 1)[1]) for line in grep.splitlines() if ":" in line)
            out.append(entry)
    return out


def releases(since, until):
    data = json.loads(rm.run(["gh", "release", "list", "-R", rm.HELM_CHARTS, "-L", "1000",
                              "--json", "tagName,publishedAt"]))
    out = []
    for r in data:
        m = RELEASE_TAG.fullmatch(r["tagName"])
        if m and r["publishedAt"] and since <= rm.utc(r["publishedAt"]).date() <= until:
            out.append({"version": m[1], "date": r["publishedAt"][:10]})
    return sorted(out, key=lambda r: r["date"])


# --- SVG (static images for the notes and the slides: light mode, labels instead of hover) -------------

W, H, ML, MR, MT, MB = 960, 440, 56, 24, 70, 78


def nice_max(v):
    if v <= 0:
        return 1
    for step in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000):
        if v / step <= 6:
            return step * (int(v // step) + 1) if v % step else step * int(v // step)
    return v


def ticks(top):
    step = next(s for s in (1, 2, 5, 10, 20, 25, 50, 100, 200, 250, 500, 1000, 2000) if top / s <= 6)
    return list(range(0, top + 1, step))


class Frame:
    def __init__(self, title, subtitle, d0, d1, top):
        self.d0, self.d1, self.top = d0, d1, top
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
                      f'font-family="{FONT}" role="img" aria-label="{escape(title)}">',
                      f'<rect width="{W}" height="{H}" fill="{SURFACE}"/>',
                      f'<text x="{ML}" y="24" font-size="17" font-weight="600" fill="{INK}">{escape(title)}</text>',
                      f'<text x="{ML}" y="44" font-size="13" fill="{INK_2}">{escape(subtitle)}</text>']
        for t in ticks(top):
            y = self.y(t)
            self.parts.append(f'<line x1="{ML}" x2="{W - MR}" y1="{y:.1f}" y2="{y:.1f}" stroke="{GRID}"/>')
            self.parts.append(f'<text x="{ML - 8}" y="{y + 4:.1f}" font-size="12" fill="{INK_2}" '
                              f'text-anchor="end">{t}</text>')

    def x(self, day):
        span = max((self.d1 - self.d0).days, 1)
        return ML + (W - ML - MR) * (day - self.d0).days / span

    def y(self, v):
        return H - MB - (H - MT - MB) * v / self.top

    def x_axis(self, labels):
        base = H - MB
        self.parts.append(f'<line x1="{ML}" x2="{W - MR}" y1="{base}" y2="{base}" stroke="{INK_2}"/>')
        for day, text in labels:
            if day > self.d1:
                continue
            x = self.x(day)
            self.parts.append(f'<text x="{x:.1f}" y="{base + 18}" font-size="12" fill="{INK_2}" '
                              f'text-anchor="middle">{escape(text)}</text>')

    def releases(self, rels):
        """Dashed vertical lines with the version on top; labels that would overlap go one row down."""
        last_x, row = -1e9, 0
        for r in rels:
            day = dt.date.fromisoformat(r["date"])
            if not self.d0 <= day <= self.d1:
                continue
            x = self.x(day)
            row = (row + 1) % 2 if x - last_x < 44 else 0
            last_x = x
            ty = MT - 8 + row * 14
            self.parts.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{ty + 4}" y2="{H - MB}" stroke="{RELEASE}" '
                              f'stroke-dasharray="3 3"/>')
            self.parts.append(f'<text x="{x:.1f}" y="{ty}" font-size="11" fill="{INK_2}" '
                              f'text-anchor="middle">{escape(r["version"])}</text>')

    def legend(self, names):
        x, y = ML, H - 22
        for i, name in enumerate(names):
            self.parts.append(f'<rect x="{x}" y="{y - 10}" width="12" height="12" rx="3" fill="{SERIES[i]}"/>')
            self.parts.append(f'<text x="{x + 18}" y="{y}" font-size="12" fill="{INK}">{escape(name)}</text>')
            x += 30 + 7 * len(name)

    def svg(self):
        return "\n".join(self.parts + ["</svg>"]) + "\n"


def week_labels(starts):
    month = ["jan", "feb", "mrt", "apr", "mei", "jun", "jul", "aug", "sep", "okt", "nov", "dec"]
    every = max(1, len(starts) // 10)
    return [(s.date() + dt.timedelta(days=7), f"{(s.date() + dt.timedelta(days=7)).day} "
             f"{month[(s.date() + dt.timedelta(days=7)).month - 1]}") for s in starts[::every]]


def line_chart(title, subtitle, starts, series, rels, last_day):
    """series: [(name, [value or None per week])]; each point at the end of its week, the last one at
    last_day."""
    ends = [min(s.date() + dt.timedelta(days=7), last_day) for s in starts]
    top = nice_max(max([v for _, vals in series for v in vals if v is not None] or [1]))
    f = Frame(title, subtitle, starts[0].date(), ends[-1], top)
    f.releases(rels)
    label_ys = []
    for i, (_, vals) in enumerate(series):
        path, pen = [], "M"
        for day, v in zip(ends, vals):
            if v is None:
                pen = "M"
                continue
            path.append(f"{pen}{f.x(day):.1f},{f.y(v):.1f}")
            pen = "L"
        if path:
            f.parts.append(f'<path d="{" ".join(path)}" fill="none" stroke="{SERIES[i]}" stroke-width="2" '
                           f'stroke-linejoin="round" stroke-linecap="round"/>')
        last = next(((d, v) for d, v in zip(reversed(ends), reversed(vals)) if v is not None), None)
        if last:
            f.parts.append(f'<circle cx="{f.x(last[0]):.1f}" cy="{f.y(last[1]):.1f}" r="4" fill="{SERIES[i]}" '
                           f'stroke="{SURFACE}" stroke-width="2"/>')
            ly = f.y(last[1]) - 8
            if all(abs(ly - other) >= 14 for other in label_ys):  # no label on top of another
                label_ys.append(ly)
                f.parts.append(f'<text x="{f.x(last[0]) - 8:.1f}" y="{ly:.1f}" font-size="12" '
                               f'fill="{INK}" text-anchor="end">{last[1]}</text>')
    f.x_axis(week_labels(starts))
    if len(series) > 1:
        f.legend([n for n, _ in series])
    return f.svg()


def stacked_bars(title, subtitle, starts, series, rels):
    """series: [(name, [value or None per week])]; one bar per week, centred in the week."""
    totals = [sum(v or 0 for _, vals in series for v in [vals[i]]) for i in range(len(starts))]
    top = nice_max(max(totals or [1]))
    f = Frame(title, subtitle, starts[0].date(), starts[-1].date() + dt.timedelta(days=7), top)
    f.releases(rels)
    width = max(6.0, f.x(starts[0].date() + dt.timedelta(days=7)) - f.x(starts[0].date()) - 10)
    for w, start in enumerate(starts):
        if all(vals[w] is None for _, vals in series):
            continue
        cx = (f.x(start.date()) + f.x(start.date() + dt.timedelta(days=7))) / 2
        y = f.y(0)
        for i, (_, vals) in enumerate(series):
            v = vals[w] or 0
            if not v:
                continue
            h = f.y(0) - f.y(v)
            # 2px surface gap between stacked segments.
            f.parts.append(f'<rect x="{cx - width / 2:.1f}" y="{y - h + 1:.1f}" width="{width:.1f}" '
                           f'height="{max(h - 2, 1):.1f}" rx="2" fill="{SERIES[i]}"/>')
            y -= h
        if totals[w]:
            f.parts.append(f'<text x="{cx:.1f}" y="{y - 6:.1f}" font-size="12" fill="{INK}" '
                           f'text-anchor="middle">{totals[w]}</text>')
    f.x_axis(week_labels(starts))
    f.legend([n for n, _ in series])
    return f.svg()


# --- Markdown -----------------------------------------------------------------------------------------

def fmt(v):
    return "–" if v is None else str(v)


def markdown(data):
    rels = {}
    for r in data["releases"]:
        day = dt.date.fromisoformat(r["date"])
        rels.setdefault((day - dt.timedelta(days=day.weekday())).isoformat(), []).append(r["version"])
    lines = [f"Periode {data['since']} t/m {data['until']}, per week (maandag t/m zondag). "
             "– = niet gemeten.", "",
             "### Bekende problemen per herkomst", "",
             "Open aan het eind van de week; tussen haakjes nieuw / opgelost in die week.", "",
             "| Week | Releases | " + " | ".join(FLOW_NAMES[k] for k in FLOW_KEYS) + " | Totaal open |",
             "| --- | --- | " + " | ".join("---" for _ in FLOW_KEYS) + " | --- |"]
    for w in data["known_issues"]:
        cells = []
        if w["flows"] is None:
            cells = ["–"] * len(FLOW_KEYS) + ["–"]
        else:
            for k in FLOW_KEYS:
                e = w["flows"][k]
                cells.append(f"{e['open']} ({fmt(e['new'])} / {fmt(e['resolved'])})")
            cells.append(str(sum(e["open"] for e in w["flows"].values())))
        lines.append(f"| {w['week']} | {', '.join(rels.get(w['week'], []))} | " + " | ".join(cells) + " |")
    lines += ["", "### Tests in podiumd-tests", "",
              "Testfuncties aan het eind van de week. Een geparametriseerde test telt één keer.", "",
              "| Week | Releases | " + " | ".join(n for _, n in TEST_DIRS) + " |",
              "| --- | --- | " + " | ".join("---" for _ in TEST_DIRS) + " |"]
    for w in data["tests"]:
        lines.append(f"| {w['week']} | {', '.join(rels.get(w['week'], []))} | "
                     + " | ".join(fmt(w[f]) for f, _ in TEST_DIRS) + " |")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out_dir")
    ap.add_argument("--since", default="2026-10-05", help="first day (YYYY-MM-DD); its whole week is shown")
    ap.add_argument("--until", default=dt.date.today().isoformat(), help="last day (YYYY-MM-DD)")
    ap.add_argument("--clones-dir", default=os.path.expanduser("~/IdeaProjects"))
    a = ap.parse_args()
    since, until = dt.date.fromisoformat(a.since), dt.date.fromisoformat(a.until)
    starts = weeks(since, until)
    # The last week ends with the last day: the state at --until, not at the end of its week.
    cutoff = dt.datetime.combine(until + dt.timedelta(days=1), dt.time(), dt.timezone.utc)
    os.makedirs(a.out_dir, exist_ok=True)

    data = {"since": starts[0].date().isoformat(), "until": until.isoformat(),
            "releases": releases(starts[0].date(), until),
            "known_issues": known_issue_weeks(a.clones_dir, starts, cutoff),
            "tests": test_weeks(a.clones_dir, starts, cutoff)}
    with open(os.path.join(a.out_dir, "trend.json"), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=1, ensure_ascii=False)

    ki = data["known_issues"]
    last_day = until + dt.timedelta(days=1)

    # The known-issue charts start at the first week with a readable index.
    first = next((i for i, w in enumerate(ki) if w["flows"] is not None), 0)
    ki_starts = starts[first:]

    def per_flow(field):
        return [(FLOW_NAMES[k], [None if w["flows"] is None else w["flows"][k][field] for w in ki[first:]])
                for k in FLOW_KEYS]

    period = f"{data['since']} t/m {until.isoformat()}; gestippeld: PodiumD-releases"
    ki_period = f"{ki_starts[0].date().isoformat()} t/m {until.isoformat()}; gestippeld: PodiumD-releases"
    charts = {
        "known-issues-open.svg": line_chart("Open bekende problemen per herkomst",
                                            f"Aan het eind van elke week, {ki_period}", ki_starts, per_flow("open"),
                                            data["releases"], last_day),
        "known-issues-resolved.svg": stacked_bars("Opgeloste bekende problemen per week",
                                                  f"Per week naar Fixed of Fixed, not released, {ki_period}", ki_starts,
                                                  per_flow("resolved"), data["releases"]),
        "tests.svg": line_chart("Testfuncties in podiumd-tests",
                                f"Aan het eind van elke week, {period}", starts,
                                [(n, [w[f] for w in data["tests"]]) for f, n in TEST_DIRS], data["releases"], last_day),
    }
    for name, svg in charts.items():
        with open(os.path.join(a.out_dir, name), "w", encoding="utf-8") as f:
            f.write(svg)
    with open(os.path.join(a.out_dir, "trend.md"), "w", encoding="utf-8") as f:
        f.write(markdown(data))

    measured = [w for w in ki if w["flows"] is not None]
    print(f"{len(starts)} weeks from {data['since']}; known issues measured in {len(measured)} weeks; "
          f"{len(data['releases'])} releases: {', '.join(r['version'] for r in data['releases'])}")
    if measured:
        last = measured[-1]
        print("last week", last["week"], {k: v["open"] for k, v in last["flows"].items()},
              "resolved", sum(v["resolved"] or 0 for w in measured for v in w["flows"].values()))
    print("tests", data["tests"][-1])


if __name__ == "__main__":
    main()
