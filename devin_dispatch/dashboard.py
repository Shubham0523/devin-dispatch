"""A one-file web dashboard of the track record: every run, its proof, and every PR, with search and filters.

No server or build step: the data is embedded in a single HTML file, so it opens from disk, a static host, or
GitHub Pages. `patch-and-prove dashboard --serve` also serves it locally.
"""
from __future__ import annotations

import html
import json
from pathlib import Path
from typing import Any

from .report import SUCCESS, _agent, claim_of, summarise

REPO_URL = "https://github.com/Shubham0523/patch-and-prove"


def _row(r: dict[str, Any], root: Path) -> dict[str, Any]:
    v = r.get("verification") or {}
    proof, mut = v.get("proof") or {}, v.get("mutation") or {}
    review = root / r["pilot"] / "REVIEW.md"
    prs = [{"url": p["pr_url"], "state": p.get("pr_state") or "?"} for p in r.get("pull_requests", []) if p.get("pr_url")]
    return {
        "pilot": r["pilot"], "task": r["task_id"], "repo": r["repo"], "agent": _agent(r), "type": r["task_type"],
        "outcome": r["outcome"], "ok": r["outcome"] in SUCCESS.get(_agent(r), set()),
        "proof": "yes" if proof.get("proven") else ("no" if proof else "not run"),
        "proof_tests": proof.get("tests", [])[:5],
        "mutation": f"{mut['killed']}/{mut['mutants']}" if mut.get("mutants") else "",
        "cost": r.get("cost"), "claim": claim_of(r) or "", "prs": prs,
        "review": f"{REPO_URL}/blob/main/{root.name}/{r['pilot']}/REVIEW.md" if review.exists() else "",
        "date": (r.get("finished_at") or r.get("started_at") or "")[:10],
    }


def build(rows: list[dict[str, Any]], root: Path) -> str:
    data = [_row(r, root) for r in rows]
    summary = summarise(rows)
    stats = {a: s["overall"] for a, s in summary.items()}
    payload = json.dumps({"runs": data, "stats": stats}).replace("</", "<\\/")
    return _TEMPLATE.replace("__DATA__", payload).replace("__TITLE__", html.escape("Patch & Prove track record"))


_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#fafaf9;--fg:#1c1917;--mut:#78716c;--line:#e7e5e4;--card:#fff;--ok:#15803d;--bad:#b91c1c;--acc:#4f46e5}
@media (prefers-color-scheme:dark){:root{--bg:#0c0a09;--fg:#f5f5f4;--mut:#a8a29e;--line:#292524;--card:#1c1917;--ok:#4ade80;--bad:#f87171;--acc:#a5b4fc}}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 system-ui,-apple-system,sans-serif;background:var(--bg);color:var(--fg)}
main{max-width:1200px;margin:0 auto;padding:28px 20px}h1{font-size:22px;margin:0 0 4px}p.sub{color:var(--mut);margin:0 0 20px}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px;margin-bottom:22px}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:12px 14px}
.card b{display:block;font-size:22px}.card span{color:var(--mut);font-size:12px}
.bar{display:flex;gap:8px;flex-wrap:wrap;margin:0 0 12px}input,select{font:inherit;padding:6px 10px;border:1px solid var(--line);
border-radius:8px;background:var(--card);color:var(--fg)}input{flex:1;min-width:200px}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top}th{font-size:12px;color:var(--mut);
cursor:pointer;user-select:none;white-space:nowrap}tr:last-child td{border-bottom:0}a{color:var(--acc);text-decoration:none}
.pill{display:inline-block;white-space:nowrap;padding:1px 8px;border-radius:99px;font-size:12px;border:1px solid var(--line)}
.yes,.merged{color:var(--ok);border-color:var(--ok)}.no,.closed{color:var(--bad);border-color:var(--bad)}
.small{color:var(--mut);font-size:12px}h2{font-size:16px;margin:28px 0 10px}
</style></head><body><main>
<h1>Patch &amp; Prove track record</h1>
<p class="sub">AI coding agents on real open-source repos. Each change is checked by the project's own tests, and a fix
counts as <b>proven</b> only when a test fails on the original code and passes with the change.</p>
<div class="cards" id="cards"></div>
<h2>Pull requests</h2><table id="prs"></table>
<h2>All runs</h2>
<div class="bar"><input id="q" placeholder="Search repo, task, outcome…">
<select id="agent"><option value="">All agents</option></select>
<select id="proof"><option value="">Any proof</option><option>yes</option><option>no</option><option>not run</option></select></div>
<table id="runs"></table>
</main>
<script>
const D=__DATA__, $=s=>document.querySelector(s), esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const runs=D.runs, n=k=>runs.filter(k).length, sum=runs.reduce((a,r)=>a+(r.cost||0),0);
const prs=runs.flatMap(r=>r.prs.map(p=>({...p,r})));
const cards=[[runs.length,"runs"],[new Set(runs.map(r=>r.repo)).size,"repos"],[n(r=>r.ok),"successful"],
 [n(r=>r.proof==="yes"),"proven fixes"],[prs.length,"PRs opened"],[prs.filter(p=>p.state==="merged").length,"merged"],
 ["$"+sum.toFixed(2),"total cost (USD)"]];
$("#cards").innerHTML=cards.map(([v,l])=>`<div class="card"><b>${v}</b><span>${l}</span></div>`).join("");
const order={merged:0,open:1,closed:2};
prs.sort((a,b)=>(order[a.state]??3)-(order[b.state]??3));
$("#prs").innerHTML="<tr><th>PR</th><th>State</th><th>Agent</th><th>Proof</th><th>Review</th></tr>"+prs.map(p=>
 `<tr><td><a href="${esc(p.url)}">${esc(p.url.replace("https://github.com/","").replace("/pull/","#"))}</a></td>
 <td><span class="pill ${esc(p.state)}">${esc(p.state)}</span></td><td>${esc(p.r.agent)}</td>
 <td><span class="pill ${p.r.proof==="yes"?"yes":""}">${esc(p.r.proof)}</span></td>
 <td>${p.r.review?`<a href="${esc(p.r.review)}">REVIEW.md</a>`:""}</td></tr>`).join("")||"<tr><td>None yet</td></tr>";
[...new Set(runs.map(r=>r.agent))].forEach(a=>$("#agent").insertAdjacentHTML("beforeend",`<option>${esc(a)}</option>`));
const cols=[["date","Date"],["repo","Repo"],["task","Task"],["agent","Agent"],["outcome","Outcome"],["proof","Proof"],
 ["mutation","Mutants caught"],["claim","Self-report"],["cost","Cost"]];
let sortKey="date",dir=-1;
function render(){
 const q=$("#q").value.toLowerCase(),ag=$("#agent").value,pf=$("#proof").value;
 const rows=runs.filter(r=>(!ag||r.agent===ag)&&(!pf||r.proof===pf)&&(!q||[r.repo,r.task,r.outcome,r.pilot].join(" ").toLowerCase().includes(q)))
  .sort((a,b)=>((a[sortKey]??"")>(b[sortKey]??"")?1:-1)*dir);
 $("#runs").innerHTML="<tr>"+cols.map(([k,l])=>`<th data-k="${k}">${l}${k===sortKey?(dir>0?" ▲":" ▼"):""}</th>`).join("")+"</tr>"+
 rows.map(r=>`<tr><td class="small">${esc(r.date)}</td><td><a href="https://github.com/${esc(r.repo)}">${esc(r.repo)}</a></td>
 <td>${r.review?`<a href="${esc(r.review)}">${esc(r.task)}</a>`:esc(r.task)}</td><td>${esc(r.agent)}</td><td>${esc(r.outcome)}</td>
 <td><span class="pill ${r.proof==="yes"?"yes":r.proof==="no"?"no":""}" title="${esc(r.proof_tests.join("\\n"))}">${esc(r.proof)}</span></td>
 <td>${esc(r.mutation)}</td><td class="small">${esc(r.claim)}</td><td>${r.cost==null?"–":"$"+r.cost.toFixed(2)}</td></tr>`).join("");
 document.querySelectorAll("#runs th").forEach(th=>th.onclick=()=>{const k=th.dataset.k;dir=k===sortKey?-dir:1;sortKey=k;render()});
}
["#q","#agent","#proof"].forEach(s=>$(s).addEventListener("input",render));render();
</script></body></html>
"""
