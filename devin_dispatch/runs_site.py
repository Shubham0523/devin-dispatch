"""The past-run viewer: one static page per run, and a list of every run, built from pilot/.

Each page shows what a visitor needs to check a fix themselves: the bug, what the agent changed, the test that fails
on the old code and passes with the fix, the tool's own verdict, cost and time, the agent's notes, and the pull
request. site.py calls this; no server and no script.
"""
from __future__ import annotations

import html
import re
from pathlib import Path
from typing import Any

e = html.escape
REPO = "https://github.com/Shubham0523/patch-and-prove"
MAX_DIFF_LINES = 600
# A run whose written review says it must not go out stays off the site: a duplicate of someone's fix, or a bug to
# report privately first.
HIDE = re.compile(r"do not submit|report privately", re.I)

OUTCOMES = {
    "verified": ("Passed the tool's check", "good"),
    "resolved": ("Solved, scored by the project's own tests", "good"),
    "verify_failed": ("Failed the tool's check", "bad"),
    "unresolved": ("Not solved, scored by the project's own tests", "bad"),
    "changes_ready": ("Agent says ready, not checked by the tool", "mid"),
    "changes_untested": ("Changed, but not tested", "mid"),
    "needs_human": ("Agent stopped and asked for a person", "mid"),
    "no_changes": ("No change made", "mid"),
    "timeout": ("Ran out of time", "bad"),
    "budget_exceeded": ("Hit its spending cap", "bad"),
    "error": ("Error", "bad"),
    "setup_failed": ("The project would not install", "bad"),
    "dispatch_failed": ("Could not start", "bad"),
}

CSS = """:root{color-scheme:light dark;--bg:light-dark(#dff1f7,#06222e);--ink:light-dark(#06222e,#e4f4f9);--soft:light-dark(#3d5c68,#9fc3cf);--line:light-dark(#b6d9e5,#164252);--card:light-dark(#ffffff,#0b3040);--pink:#ff2e7e;--add:light-dark(#d7f5dc,#123d22);--del:light-dark(#fde0e4,#4a1b25)}
:root[data-theme=light]{color-scheme:light}:root[data-theme=dark]{color-scheme:dark}
*{box-sizing:border-box;min-width:0}
body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 Inter,system-ui,sans-serif;overflow-x:clip}
a{color:inherit;text-decoration-color:var(--pink);text-underline-offset:3px}a:focus-visible{outline:3px solid var(--pink);outline-offset:2px}
.band{padding-block:clamp(24px,4vw,56px);padding-inline:max(5vw,16px)}.wrap{max-width:1100px;margin:0 auto}
h1,h2{font-family:"Space Grotesk",system-ui,sans-serif;font-weight:700;line-height:1.1;margin:0}
h1{font-size:clamp(28px,4vw,44px);max-width:28ch}h2{font-size:clamp(20px,2.4vw,26px);margin:32px 0 12px}
.crumb{font-size:14px;color:var(--soft);margin-bottom:14px}
.tag{display:inline-block;padding:4px 10px;border-radius:999px;font-size:14px;font-weight:600;background:var(--card)}
.tag.good{background:#0f8a4b;color:#fff}.tag.bad{background:#c9263f;color:#fff}.tag.mid{background:var(--line)}
.facts{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px;background:var(--line);border-block:2px solid var(--line);margin-top:22px}
.facts div{background:var(--bg);padding:14px 14px 14px 0}.facts strong{display:block;font-family:"Space Grotesk",sans-serif;font-size:24px}
.facts span{color:var(--soft);font-size:14px}
.box{background:var(--card);padding:16px 18px;border-radius:8px}.box p{margin:0 0 8px}.box ul{margin:0;padding-left:20px}
pre{overflow-x:auto;background:var(--card);border-radius:8px;padding:12px 0;font:13px/1.45 ui-monospace,Menlo,monospace;margin:0}
pre span{display:block;padding:0 14px;white-space:pre}pre .a{background:var(--add)}pre .d{background:var(--del)}pre .h{color:var(--soft)}
.scroll{overflow-x:auto}table{width:100%;border-collapse:collapse;background:var(--card)}
th,td{text-align:left;padding:10px 12px;border-bottom:1px solid var(--line);vertical-align:top;font-size:15px}th{font-size:13px;color:var(--soft)}
td.n{white-space:nowrap}.muted{color:var(--soft);font-size:14px}
@media(max-width:700px){.facts{grid-template-columns:repeat(2,minmax(0,1fr))}.stack thead{display:none}.stack tr{display:grid;padding-block:8px;border-bottom:1px solid var(--line)}.stack td{border:0;padding:2px 12px}}"""


def _page(title: str, body: str, depth: int = 1) -> str:
    up = "../" * depth
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="claude:search" content="A run record from Patch &amp; Prove: an AI coding agent's attempt at a real open source bug, with the change it made, the test that fails before the fix and passes after, cost, time and the pull request. Light blue page with dark ink and a pink accent.">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;600&family=Space+Grotesk:wght@500;700&display=swap" rel="stylesheet">
<style>{CSS}</style></head><body>
<main class="band"><div class="wrap"><p class="crumb"><a href="{up}index.html">Patch &amp; Prove</a> · <a href="{up}runs/index.html">All runs</a></p>
{body}
</div></main></body></html>
"""


def visible(rows: list[dict[str, Any]], root: Path) -> tuple[list[dict[str, Any]], int]:
    """The runs the site shows, and how many it leaves out because their review says so."""
    keep, hidden = [], 0
    for r in rows:
        review = root / r["pilot"] / "REVIEW.md"
        if review.exists() and HIDE.search(review.read_text(errors="replace")):
            hidden += 1
        else:
            keep.append(r)
    return keep, hidden


def slugs(rows: list[dict[str, Any]]) -> dict[int, str]:
    """A file name per run: the task id, with the pilot folder added when two runs share it."""
    seen: dict[str, int] = {}
    for r in rows:
        seen[r["task_id"]] = seen.get(r["task_id"], 0) + 1
    out = {}
    for i, r in enumerate(rows):
        s = r["task_id"] if seen[r["task_id"]] == 1 else f"{r['task_id']}--{r['pilot']}"
        out[i] = re.sub(r"[^A-Za-z0-9._-]+", "-", s)
    return out


def _diff(r: dict[str, Any], root: Path) -> str:
    name = Path(r.get("diff_path") or f"{r['task_id']}.diff").name
    f = root / r["pilot"] / "diffs" / name
    if not f.exists():
        return '<p class="muted">The change was not saved with this run.</p>'
    lines = f.read_text(errors="replace").splitlines()
    shown = lines[:MAX_DIFF_LINES]
    spans = []
    for ln in shown:
        cls = "a" if ln.startswith("+") and not ln.startswith("+++") else "d" if ln.startswith("-") and not ln.startswith("---") \
            else "h" if ln.startswith(("@@", "diff ", "index ", "+++", "---")) else ""
        spans.append(f'<span class="{cls}">{e(ln) or " "}</span>')
    more = ""
    if len(lines) > len(shown):
        link = f"{REPO}/blob/main/pilot/{r['pilot']}/diffs/{name}"
        more = f'<p class="muted">Showing {len(shown)} of {len(lines)} lines. <a href="{e(link)}">See the whole change</a>.</p>'
    return f"<pre>{''.join(spans)}</pre>{more}"


# Repos that were renamed after a pull request was recorded
RENAMED = {"taskdeskdev/taskdesk": "dreamshiftdev/dreamshift"}


def norm(url: str) -> str:
    u = url.lower().rstrip("/")
    for old, new in RENAMED.items():
        u = u.replace(f"github.com/{old}/", f"github.com/{new}/")
    return u


def short_stat(stat: str | None) -> str:
    """'2 files changed, 24 insertions(+), 1 deletion(-)' as '2 files, +24 -1'."""
    if not stat:
        return "no change"
    n = lambda word: (m.group(1) if (m := re.search(r"(\d+) " + word, stat)) else "0")
    files = n("files? changed")
    return f"{files} file{'' if files == '1' else 's'}, +{n('insertion')} -{n('deletion')}"


def _prs(r: dict[str, Any], merged_urls: set[str]) -> list[tuple[str, str]]:
    """(url, "merged" or "sent") for each pull request sent from this run. The recorded state can be stale, so only
    a merge that GitHub search confirms counts."""
    merged = {norm(u) for u in merged_urls}
    out = []
    for p in r.get("pull_requests") or []:
        url = p.get("pr_url") or p.get("url")
        if url:
            out.append((url, "merged" if norm(url) in merged else "sent"))
    return out


def run_page(r: dict[str, Any], root: Path, merged_urls: set[str]) -> str:
    v = r.get("verification") or {}
    proof, mut = v.get("proof") or {}, v.get("mutation") or {}
    label, tone = OUTCOMES.get(r["outcome"], (r["outcome"].replace("_", " "), "mid"))
    report = r.get("self_report") if isinstance(r.get("self_report"), dict) else {}
    cost = f"${r['cost']:.2f}" if isinstance(r.get("cost"), (int, float)) else "not recorded"
    mins = f"{r['wall_seconds'] / 60:.0f} min" if r.get("wall_seconds") else "not recorded"
    if proof.get("proven"):
        proof_html = ("<p>These tests fail on the old code and pass with the change. The tool ran them itself.</p><ul>"
                      + "".join(f"<li><code>{e(t)}</code></li>" for t in proof.get("tests", [])) + "</ul>")
        proof_fact = "Yes"
    elif proof:
        proof_html = f"<p>Not proven. {e(proof.get('note') or 'No test fails on the old code and passes with the change.')}</p>"
        proof_fact = "No"
    else:
        proof_html = '<p class="muted">The proof check did not run for this one.</p>'
        proof_fact = "Not run"
    if mut.get("mutants"):
        proof_html += (f"<p>Sabotage check: {mut['killed']} of {mut['mutants']} small breaking edits to the fix were "
                       f"caught by the tests.</p>")
    claim = {"correct": "The agent's own word on its tests matched what the tool saw.",
             "overclaim": "The agent said its tests passed. They did not.",
             "underclaim": "The agent said its tests did not pass. They did."}.get(r.get("claim") or "")
    notes = ""
    if report.get("summary"):
        notes += f"<p>{e(report['summary'])}</p>"
    if report.get("blockers"):
        notes += "<p><b>The agent's own warnings:</b></p><ul>" + "".join(f"<li>{e(b)}</li>" for b in report["blockers"]) + "</ul>"
    if claim:
        notes += f'<p class="muted">{e(claim)}</p>'
    prs = _prs(r, merged_urls)
    pr_html = "".join(f'<li><a href="{e(u)}">{e(u.split("github.com/")[-1])}</a>: {e(s)}</li>' for u, s in prs)
    review = root / r["pilot"] / "REVIEW.md"
    review_html = (f'<p><a href="{REPO}/blob/main/pilot/{e(r["pilot"])}/REVIEW.md">Read the written review of this run</a>.</p>'
                   if review.exists() else "")
    title = r.get("title") or r["task_id"]
    body = f"""<p><span class="tag {tone}">{e(label)}</span></p>
<h1>{e(title)}</h1>
<p class="muted"><a href="https://github.com/{e(r['repo'])}">{e(r['repo'])}</a> · {e((r.get('finished_at') or '')[:10])} · {e(r.get('agent', 'claude-code'))}</p>
<div class="facts"><div><strong>{e(proof_fact)}</strong><span>proven by a fail-then-pass test</span></div>
<div><strong>{e(cost)}</strong><span>cost</span></div><div><strong>{e(mins)}</strong><span>time</span></div>
<div><strong>{e(short_stat(r.get('diff_stat')))}</strong><span>lines changed</span></div></div>
<h2>Proof</h2><div class="box">{proof_html}</div>
{f'<h2>What the agent said</h2><div class="box">{notes}</div>' if notes else ''}
{f'<h2>Pull request</h2><div class="box"><ul>{pr_html}</ul></div>' if pr_html else ''}
<h2>The change</h2>{_diff(r, root)}
{review_html}"""
    return _page(f"{title} · Patch & Prove", body)


def index_page(rows: list[dict[str, Any]], names: dict[int, str], hidden: int, merged_urls: set[str]) -> str:
    order = sorted(range(len(rows)), key=lambda i: rows[i].get("finished_at") or "", reverse=True)
    trs = []
    for i in order:
        r = rows[i]
        label, tone = OUTCOMES.get(r["outcome"], (r["outcome"].replace("_", " "), "mid"))
        proof = ((r.get("verification") or {}).get("proof") or {})
        prs = _prs(r, merged_urls)
        pr = "merged" if any(s == "merged" for _, s in prs) else (prs[0][1] if prs else "")
        cost = f"${r['cost']:.2f}" if isinstance(r.get("cost"), (int, float)) else ""
        trs.append(f'<tr><td class="n">{e((r.get("finished_at") or "")[:10])}</td>'
                   f'<td><a href="{e(names[i])}.html">{e(r.get("title") or r["task_id"])}</a><br><span class="muted">{e(r["repo"])}</span></td>'
                   f'<td><span class="tag {tone}">{e(label)}</span></td><td>{"yes" if proof.get("proven") else ("no" if proof else "")}</td>'
                   f'<td class="n">{e(cost)}</td><td>{e(pr)}</td></tr>')
    body = f"""<h1>Every run, with its proof</h1>
<p class="muted">{len(rows)} runs, newest first. Open one to see the change, the test that proves it, and what it cost.
{f"{hidden} runs are left out because their review says they must not go out yet." if hidden else ""}</p>
<div class="scroll"><table class="stack"><thead><tr><th>Date</th><th>Bug</th><th>Result</th><th>Proven</th><th>Cost</th><th>Pull request</th></tr></thead>
<tbody>{''.join(trs)}</tbody></table></div>"""
    return _page("All runs · Patch & Prove", body)


def build_all(rows: list[dict[str, Any]], root: Path, merged_urls: set[str]) -> tuple[dict[str, str], dict[str, str]]:
    """Pages to write under site/runs/ (file name: html), and merged PR URL: run page, for linking from the board."""
    shown, hidden = visible(rows, root)
    names = slugs(shown)
    pages = {f"{names[i]}.html": run_page(r, root, merged_urls) for i, r in enumerate(shown)}
    pages["index.html"] = index_page(shown, names, hidden, merged_urls)
    links = {}
    for i, r in enumerate(shown):
        for url, state in _prs(r, merged_urls):
            if state == "merged":
                links.setdefault(norm(url), f"runs/{names[i]}.html")
    return pages, links
