"""The public site: one static page built from data/prs.json and the pilot runs. No server, no script, no build tools.

    python -m devin_dispatch.site            # writes site/index.html

The GitHub Action that refreshes data/prs.json runs this too, so the page changes whenever a new merge shows up.
"""
from __future__ import annotations

import argparse
import html
import json
import statistics
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

from . import runs_site
from .report import SUCCESS, _agent, summarise, track_logs

REPO = "https://github.com/Shubham0523/patch-and-prove"
e = html.escape


def run_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The numbers the page shows, for Claude Code runs (almost every run)."""
    cc = [r for r in rows if _agent(r) == "claude-code"]
    s = summarise(cc).get("claude-code", {}).get("overall", {})
    costs = [r["cost"] for r in cc if isinstance(r.get("cost"), (int, float))]
    mins = [r["wall_seconds"] / 60 for r in cc if r.get("wall_seconds")]
    claims = s.get("claims", {})
    return {"runs": s.get("tasks", 0), "passed": s.get("success", 0), "proven": s.get("proven", 0),
            "proof_checked": s.get("proof_checked", 0), "claims_checked": s.get("checked", 0),
            "claims_correct": claims.get("correct", 0), "overclaim": claims.get("overclaim", 0),
            "underclaim": claims.get("underclaim", 0), "total_cost": round(sum(costs), 2),
            "median_cost": round(statistics.median(costs), 2) if costs else None,
            "median_minutes": round(statistics.median(mins)) if mins else None,
            "mutants": s.get("mutants", 0), "mutants_killed": s.get("mutants_killed", 0)}


def _days(merged: list[dict[str, Any]]) -> list[tuple[date, int]]:
    by = Counter(datetime.fromisoformat(r["merged_at"].replace("Z", "+00:00")).date() for r in merged if r.get("merged_at"))
    if not by:
        return []
    d, end, out = min(by), max(by), []
    while d <= end:
        out.append((d, by.get(d, 0)))
        d += timedelta(days=1)
    return out


def build(prs: dict[str, Any], notes: dict[str, dict[str, str]], stats: dict[str, Any],
          run_links: dict[str, str] | None = None) -> str:
    run_links = run_links or {}
    merged = prs["merged"]
    days = _days(merged)
    top = max((n for _, n in days), default=1) or 1
    projects = len({r["repo"].lower() for r in merged})
    first = days[0][0] if days else None
    span = (days[-1][0] - first).days + 1 if days else 0
    updated = datetime.fromisoformat(prs["updated_at"])

    bars = "".join(
        f'<li style="--h:{n / top * 100:.0f}%" title="{d:%d %b}: {n} merged"><span>{n or ""}</span>'
        f'<i></i><b>{d.day if d.day == 1 or i % 3 == 0 or i == len(days) - 1 else ""}</b></li>'
        for i, (d, n) in enumerate(days))
    rows = "".join(
        f'<tr><td><a href="{e(r["url"])}">{e(notes.get(r["url"], {}).get("label") or r["repo"].split("/")[1] + " #" + str(r["number"]))}</a></td>'
        f'<td>{e(notes.get(r["url"], {}).get("note") or r["title"])}</td>'
        f'<td>{datetime.fromisoformat(r["merged_at"].replace("Z", "+00:00")):%d %b}</td>'
        f'<td>{(chr(60) + "a href=" + chr(34) + e(run_links[runs_site.norm(r["url"])]) + chr(34) + chr(62) + "See the run" + chr(60) + "/a" + chr(62)) if runs_site.norm(r["url"]) in run_links else ""}</td></tr>'
        for r in merged)
    s = stats
    pct = lambda a, b: f"{round(100 * a / b)}%" if b else "n/a"
    figures = [
        (str(s["runs"]), "agent runs on real bugs"),
        (pct(s["passed"], s["runs"]), "passed the project's own tests, run by the tool"),
        (f'{s["proven"]} of {s["proof_checked"]}', "came with a test that fails before the fix and passes after"),
        (f'${s["median_cost"]:.2f}', f'typical cost of one run, about {s["median_minutes"]} minutes'),
    ]
    figs = "".join(f"<div><strong>{e(a)}</strong><span>{e(b)}</span></div>" for a, b in figures)
    steps = [("Pick a bug", "Open issues the project's own team filed, with no fix and no one on it."),
             ("Lock the agent in", "Claude Code works on a private copy: no internet, no push, a spending cap."),
             ("Run the tests itself", "The tool ignores the agent's word and runs the project's tests."),
             ("Ask for proof", "A new test must fail on the old code and pass on the new code."),
             ("Try to break it", "Small sabotage edits to the fix must be caught by the tests."),
             ("A person decides", "Every change is reviewed before it goes to the project.")]
    step_html = "".join(f"<li><b>{e(a)}</b><span>{e(b)}</span></li>" for a, b in steps)
    claim_line = (f'The agent said its tests passed when they had not in {s["overclaim"]} of {s["claims_checked"]} '
                  f'checked runs, and was too cautious in {s["underclaim"]}. That is why the tool checks for itself.')
    open_q = f"https://github.com/pulls?q=is%3Apr+author%3A{prs['author']}+is%3Aopen+created%3A%3E%3D{prs['since']}"
    title = f"{prs['merged_count']} fixes merged by the maintainers of {projects} open source projects"
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Patch &amp; Prove proof board</title>
<meta name="claude:search" content="A public proof board for Patch &amp; Prove, a tool that runs an AI coding agent on real open source bugs and checks its work. It shows how many of its fixes other companies have merged, a bar chart of merges per day, the key numbers from every run, and the full list of merged pull requests. Light blue page with dark ink and a pink accent, like a data news story.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet">
<style>
:root{{color-scheme:light dark;--bg:light-dark(#dff1f7,#06222e);--ink:light-dark(#06222e,#e4f4f9);--soft:light-dark(#3d5c68,#9fc3cf);--line:light-dark(#b6d9e5,#164252);--card:light-dark(#ffffff,#0b3040);--pink:#ff2e7e}}
:root[data-theme=light]{{color-scheme:light}}:root[data-theme=dark]{{color-scheme:dark}}
*{{box-sizing:border-box;min-width:0}}
body{{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}}
a{{color:inherit;text-decoration-color:var(--pink);text-underline-offset:3px}}
a:focus-visible{{outline:3px solid var(--pink);outline-offset:2px}}
.band{{padding-block:clamp(28px,4vw,64px);padding-inline:max(5vw,16px)}}
.wrap{{max-width:1240px;margin:0 auto}}
h1,h2{{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;line-height:1.05;margin:0}}
h1{{font-size:clamp(34px,5.2vw,56px);max-width:16ch}}
h2{{font-size:clamp(24px,3vw,34px);margin-bottom:18px}}
.lead{{font-size:17px;max-width:60ch;color:var(--soft);margin:18px 0 0}}
.hero{{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,1.25fr);gap:clamp(24px,4vw,56px);align-items:end}}
.big{{font-family:"Space Grotesk",sans-serif;font-size:clamp(84px,14vw,180px);font-weight:700;line-height:.85;color:var(--pink);display:block;margin-bottom:12px}}
.chart{{list-style:none;margin:0;padding:0;display:flex;align-items:flex-end;gap:4px;height:min(300px,42vw);border-bottom:2px solid var(--ink)}}
.chart li{{flex:1;height:100%;display:flex;flex-direction:column;justify-content:flex-end;align-items:center;position:relative}}
.chart i{{display:block;width:100%;height:var(--h);min-height:2px;background:var(--ink);border-radius:3px 3px 0 0}}
.chart li:last-child i{{background:var(--pink)}}
.chart span{{font-size:13px;font-weight:600;margin-bottom:4px}}
.chart b{{position:absolute;top:100%;margin-top:6px;font-size:13px;font-weight:400;color:var(--soft)}}
.cap{{margin:34px 0 0;font-size:14px;color:var(--soft)}}
.figs{{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px;background:var(--line);border-block:2px solid var(--line)}}
.figs div{{background:var(--bg);padding:22px 18px 22px 0}}
.figs strong{{display:block;font-family:"Space Grotesk",sans-serif;font-size:clamp(30px,4vw,46px);line-height:1}}
.figs span{{display:block;margin-top:8px;color:var(--soft);font-size:15px}}
.note{{max-width:70ch;margin:20px 0 0;font-size:16px}}
.dark{{background:var(--ink);color:var(--bg)}}
.dark .steps span{{color:light-dark(#9fc3cf,#3d5c68)}}
.steps{{list-style:none;counter-reset:s;margin:0;padding:0;display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:26px 32px}}
.steps li{{border-top:3px solid var(--pink);padding-top:12px}}
.steps b{{display:block;font-family:"Space Grotesk",sans-serif;font-size:20px;margin-bottom:4px}}
.steps span{{display:block;font-size:15px}}
.scroll{{overflow-x:auto}}
table{{width:100%;border-collapse:collapse;background:var(--card)}}
th,td{{text-align:left;padding:12px 14px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{font-size:14px;color:var(--soft);font-weight:600}}
td:first-child{{font-weight:600;white-space:nowrap}}td:last-child{{white-space:nowrap;color:var(--soft)}}
footer{{font-size:14px;color:var(--soft)}}
@media(max-width:820px){{.hero{{grid-template-columns:minmax(0,1fr)}}.figs{{grid-template-columns:repeat(2,minmax(0,1fr))}}.steps{{grid-template-columns:repeat(2,minmax(0,1fr))}}}}
@media(max-width:600px){{table{{font-size:14px}}.stack thead{{display:none}}.stack tr{{display:grid;padding-block:10px;border-bottom:1px solid var(--line)}}.stack td{{border:0;padding:2px 14px;white-space:normal}}.steps{{grid-template-columns:minmax(0,1fr)}}.chart{{gap:2px}}.chart span{{font-size:11px}}}}
</style></head><body>
<section class="band"><div class="wrap hero">
<div><span class="big">{prs['merged_count']}</span><h1>{e(title)}</h1>
<p class="lead">An AI coding agent found and fixed these bugs in open source projects. A tool checked every fix with the project's own tests before a person reviewed it and sent it in. Each one was then merged by that project's own maintainers.</p></div>
<div><ul class="chart" aria-label="Merged pull requests per day">{bars}</ul>
<p class="cap">Merged per day, {first:%d %b} to {days[-1][0]:%d %b %Y} ({span} days). {prs['open_count']} more are <a href="{e(open_q)}">waiting for review</a>.</p></div>
</div></section>
<section class="band" style="padding-top:0"><div class="wrap">
<div class="figs">{figs}</div>
<p class="note">{e(claim_line)}</p>
</div></section>
<section class="band dark"><div class="wrap"><h2>How each fix is checked</h2><ol class="steps">{step_html}</ol></div></section>
<section class="band"><div class="wrap"><h2>Every merged fix</h2>
<p class="note" style="margin:0 0 16px">Each run has its own page with the change and the test that proves it. <a href="runs/index.html">See every run</a>.</p>
<div class="scroll"><table class="stack"><thead><tr><th>Project</th><th>What was fixed</th><th>Merged</th><th>Proof</th></tr></thead><tbody>{rows}</tbody></table></div>
</div></section>
<footer class="band" style="padding-top:0"><div class="wrap">Updated {updated:%d %b %Y, %H:%M} UTC from GitHub, every 15 minutes. Code and every run's record: <a href="{REPO}">Patch &amp; Prove on GitHub</a>.</div></footer>
</body></html>
"""


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--root", type=Path, default=Path("."))
    p.add_argument("--out", type=Path, default=Path("site/index.html"))
    a = p.parse_args(argv)
    prs = json.loads((a.root / "data/prs.json").read_text())
    notes_path = a.root / "data/pr-notes.json"
    notes = json.loads(notes_path.read_text()) if notes_path.exists() else {}
    rows = track_logs(a.root / "pilot")
    pages, links = runs_site.build_all(rows, a.root / "pilot", {r["url"] for r in prs["merged"]})
    page = build(prs, notes, run_stats(rows), links)
    out = a.root / a.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page)
    runs_dir = out.parent / "runs"
    runs_dir.mkdir(exist_ok=True)
    for old in runs_dir.glob("*.html"):
        if old.name not in pages:
            old.unlink()
    for name, html_text in pages.items():
        (runs_dir / name).write_text(html_text)
    print(f"wrote {out} and {len(pages) - 1} run pages")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
