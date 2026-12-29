"""Command line: run, report, check, mock-server."""
from __future__ import annotations

import functools
import json
import os
import signal
import subprocess
from pathlib import Path

import typer
import yaml

from .backends import ClaudeCodeBackend, DevinBackend, GeminiBackend, claim_check, run_verify, stop_agents
from .client import DEFAULT_BASE_URL, DevinClient
from .report import head_to_head, load_results, pr_table, refresh_prs, summarise, to_markdown, track_logs
from .runner import already_done, run_all
from .tasks import AGENT_NAMES, Task, load_tasks

app = typer.Typer(no_args_is_help=True, add_completion=False)


def read_tasks(path: Path) -> list[Task]:
    """A mistake in the task file is the user's to fix: say what it is in one line, without a traceback."""
    try:
        return load_tasks(path)
    except (ValueError, yaml.YAMLError) as e:
        typer.echo(f"{path}: {e}", err=True)
        raise typer.Exit(2) from None


@app.command()
def run(
    tasks_file: Path = typer.Argument(..., help="YAML file with a `tasks:` list"),
    agent: str = typer.Option("devin", help="devin | claude-code | gemini"),
    log: Path = typer.Option(Path("results/results.jsonl"), help="JSONL results log (re-runs skip finished tasks)"),
    only: list[str] = typer.Option([], help="Run only these task ids"),
    concurrency: int = typer.Option(None, help="Default: 3 for devin, 1 for local agents"),
    poll_seconds: float = typer.Option(30.0, help="devin only"),
    timeout_minutes: float = typer.Option(None, help="Default: 180 for devin, 45 for local agents"),
    base_url: str = typer.Option(os.environ.get("DEVIN_BASE_URL", DEFAULT_BASE_URL), help="devin only"),
    workdir: Path = typer.Option(None, help="local agents: where repos and worktrees live"),
    budget_usd: float = typer.Option(2.0, help="claude-code only: spend cap per task"),
    model: str = typer.Option(None, help="claude-code only"),
    sandbox: bool | None = typer.Option(None, help="claude-code: Bash in an OS sandbox, no network (default on; without it most commands need an approval nobody is there to give). gemini: agy --sandbox (terminal limits, network not cut)"),
    allow_domain: list[str] = typer.Option([], help="claude-code only, with --sandbox: a domain the agent may reach"),
    allow_local: bool = typer.Option(True, help="claude-code only, with --sandbox: allow binding localhost ports (test servers)"),
    dry_run: bool = typer.Option(False, help="Print the prompts and exit without running anything"),
    known: bool = typer.Option(True, help="audit tasks: tell the agent the repo's open PRs/issues so it skips known bugs"),
    check_open: bool = typer.Option(True, help="Skip tasks whose repo does not take PRs from outsiders (needs `gh`)"),
) -> None:
    if agent not in AGENT_NAMES:
        raise typer.BadParameter(f"--agent must be one of {sorted(AGENT_NAMES)}")
    tasks = read_tasks(tasks_file)
    if only:
        tasks = [t for t in tasks if t.id in set(only)]
    if known:
        from .dupes import known_work
        for t in tasks:
            if t.type == "audit" and (rule := known_work(t.repo)):
                t.extra_rules = [*t.extra_rules, rule]
    if dry_run:
        for t in tasks:
            typer.echo(f"===== {t.id} =====\n{t.to_prompt(agent=agent)}\n")
        return

    if check_open:
        done = already_done(log)
        tasks = [t for t in tasks if t.id in done or takes_prs(t.repo)]

    if agent == "devin":
        api_key, org_id = os.environ.get("DEVIN_API_KEY"), os.environ.get("DEVIN_ORG_ID")
        if not api_key or not org_id:
            raise typer.BadParameter("set DEVIN_API_KEY and DEVIN_ORG_ID in the environment")
        client = DevinClient(api_key, org_id, base_url=base_url)
        backend = DevinBackend(client, poll_seconds=poll_seconds, timeout_seconds=(timeout_minutes or 180) * 60)
        concurrency = concurrency or 3
    else:
        if not workdir:
            raise typer.BadParameter(f"--workdir is required for {agent}")
        setup = (yaml.safe_load(tasks_file.read_text()) or {}).get("setup", [])
        common = dict(budget_usd=budget_usd, timeout_seconds=(timeout_minutes or 45) * 60, setup=setup, model=model)
        if agent == "gemini":
            backend = GeminiBackend(workdir, log.parent / "diffs", sandbox=bool(sandbox), **common)
        else:
            backend = ClaudeCodeBackend(workdir, log.parent / "diffs", **common, allow_local=allow_local,
                                        sandbox_domains=None if sandbox is False else list(allow_domain))
        concurrency = concurrency or 1

    def show(r: dict) -> None:
        typer.echo(run_summary(r))

    def stop(signum: int, frame: object) -> None:
        stop_agents()
        typer.echo("stopped, and so were the agents it had started", err=True)
        os._exit(128 + signum)  # not sys.exit: that waits for the worker threads

    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, stop)

    for t in tasks:
        if t.id in already_done(log):
            typer.echo(f"{t.id}: SKIPPED, {log} already has a result for it. Use a new task id to run it again.")
    run_all(backend, tasks, log, concurrency=concurrency, on_result=show)


@functools.cache
def takes_prs(repo: str) -> bool:
    """Say so and return False if this repo is closed to outsiders. If GitHub can't be asked, don't block the run."""
    from .scout import check_repo

    try:
        ok, why = check_repo(repo)
    except (OSError, ValueError):
        return True
    if ok or why == "repo not found":
        return True
    typer.echo(f"{repo}: SKIPPED, it does not take outside PRs ({why}). Use --no-check-open to run it anyway.")
    return False


def run_summary(r: dict) -> str:
    """One finished run for the terminal: outcome, whether the fix is proven, and what the agent itself warned about.

    Passing checks don't settle the agent's warnings (one "verified" run listed a regression in them), so show them.
    """
    line = f"{r['task_id']}: {r['outcome']} ({r.get('cost', 0)} {r.get('cost_unit', '')})"
    if r.get("error"):
        line += "\n  " + " ".join(str(r["error"]).split())[:300]
    proof = (r.get("verification") or {}).get("proof")
    if proof and not proof.get("proven"):
        line += "\n  not proven: " + (proof.get("note") or "no test fails on the original code and passes with the change")
    for cmd in (r.get("verification") or {}).get("ran_no_tests") or []:
        line += f"\n  not checked: `{cmd}` ran no tests, with or without the change. Run it by hand"
    report = r.get("self_report")
    warnings = (report.get("blockers") or []) if isinstance(report, dict) else []
    return "\n".join([line, *(f"  read before sending: {w}" for w in warnings)])


@app.command()
def verify(tasks_file: Path = typer.Argument(...),
           log: Path = typer.Option(..., help="results.jsonl of a finished run"),
           workdir: Path = typer.Option(..., help="--workdir that run used"),
           mutate: int = typer.Option(0, help="Mutation-check each proven fix with up to N mutants (0 = off)")) -> None:
    """Re-check a finished run with the task file's verify commands. Writes verified.jsonl next to the log."""
    tasks = {t.id: t for t in read_tasks(tasks_file)}
    rows, missing = [], []
    for r in load_results(log):
        t = tasks.get(r["task_id"])
        wt = (workdir / r["repo"].replace("/", "__") / r["task_id"]).resolve()
        if t and t.verify and r.get("diff_path") and wt.exists():
            base = r.get("base_sha") or subprocess.run(["git", "merge-base", "HEAD", "origin/HEAD"], cwd=wt,
                                                       capture_output=True, text=True).stdout.strip() or None
            venv = wt.parent / "venvs" / r["task_id"]
            v = run_verify(t.verify, wt, dict(os.environ, VENV=str(venv), PATH=f"{venv / 'bin'}{os.pathsep}{os.environ['PATH']}", **t.env_for(venv)), base_sha=base, mutate=mutate)
            r = {**r, "agent_outcome": r["outcome"], "verification": v,
                 "outcome": "verified" if v["passed"] else "verify_failed",
                 "claim": claim_check(r.get("self_report"), v)}
        elif t and t.verify and r.get("diff_path"):
            missing.append(r["task_id"])
            typer.echo(f"{r['task_id']}: NOT CHECKED, its worktree is gone: {wt}", err=True)
            continue
        rows.append(r)
        typer.echo(f"{r['task_id']}: {r['outcome']} (claim: {r.get('claim')})")
    if missing:  # never write an old result out as if it had just been re-checked
        raise typer.Exit(1)
    (log.parent / "verified.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))


@app.command()
def submitted(pilot: Path = typer.Argument(..., help="Pilot folder, e.g. pilot/fde-exa-claude-code"),
              task_id: str = typer.Argument(...), url: str = typer.Argument(..., help="The PR a human opened")) -> None:
    """Record the PR a human opened from an agent's branch, so `track` can follow it to merge."""
    f = pilot / "prs.json"
    prs = json.loads(f.read_text()) if f.exists() else {}
    prs[task_id] = {"url": url, "pr_state": "open"}
    f.write_text(json.dumps(prs, indent=2) + "\n")
    typer.echo(f"{task_id} -> {url}")


@app.command()
def track(root: Path = typer.Option(Path("pilot"), help="Folder of pilot runs, one sub-folder each"),
          out: Path | None = typer.Option(None),
          refresh: bool = typer.Option(False, help="Update PR states in each prs.json from GitHub (needs `gh`)")) -> None:
    """Track record across every pilot: success, cost, merges and how often each agent's claims held up."""
    if refresh:
        def state_of(url: str) -> str | None:
            r = subprocess.run(["gh", "pr", "view", url, "--json", "state", "--jq", ".state"],
                               capture_output=True, text=True)
            return r.stdout.strip().lower() or None if r.returncode == 0 else None
        typer.echo(f"PR states updated: {refresh_prs(root, state_of)}", err=True)
    rows = track_logs(root)
    md = to_markdown(summarise(rows)).replace("# Agent pilot results", f"# Track record: {len(rows)} runs, "
                                              f"{len({r['pilot'] for r in rows})} pilots, {len({r['repo'] for r in rows})} repos", 1)
    md = "\n".join(x for x in (md, head_to_head(rows), pr_table(rows)) if x)
    if out:
        out.write_text(md + "\n")
    typer.echo(md)


def proof_summary(v: dict) -> str:
    """Markdown verdict for one change: verify result, fail-then-pass proof, mutation check."""
    proof, mut = v.get("proof") or {}, v.get("mutation") or {}
    lines = ["## Patch & Prove proof check", ""]
    if not v["passed"]:
        new = v.get("new_failures")
        new = new or v.get("broken_checks")
        lines.append("**Tests: failed.** " + (f"New failures: {', '.join(new[:10])}" if new else
                                              "The test commands did not pass."))
    else:
        lines.append("**Tests: pass.**" + (f" No new failures; {v['baseline_failures'] + len(v.get('unchanged_checks', []))} "
                                           "already failed on the base."
                                           if v.get("mode") == "no_new_failures" else ""))
        if v.get("ran_no_tests"):
            lines.append("**Not checked:** these ran no tests, with or without the change: "
                         + ", ".join(f"`{c}`" for c in v["ran_no_tests"]))
        if proof.get("proven"):
            lines.append(f"**Proof: yes.** These tests fail on the base and pass with this change: "
                         f"{', '.join(proof['tests'][:10])}")
        else:
            lines.append("**Proof: no.** No test fails on the base and passes with this change."
                         + (f" ({proof['note']})" if proof.get("note") else ""))
        if mut.get("mutants"):
            lines.append(f"**Mutation check:** the tests caught {mut['killed']} of {mut['mutants']} small breaks "
                         "of the changed lines." + ("" if not mut["survived"] else " Not caught: " + ", ".join(
                             f"{m['file']}:{m['line']} {m['from']}→{m['to']}" for m in mut["survived"][:5])))
    return "\n".join(lines) + "\n"


@app.command()
def dupes(log: Path = typer.Option(..., help="results.jsonl or verified.jsonl of a finished run"),
          workdir: Path = typer.Option(..., help="--workdir that run used")) -> None:
    """Search upstream for open PRs/issues that already touch the code each change edits. Saves dupes.json."""
    from .dupes import changed_symbols, find_dupes
    found = {}
    for r in load_results(log):
        wt = (workdir / r["repo"].replace("/", "__") / r["task_id"]).resolve()
        if not (r.get("diff_path") and r.get("base_sha") and wt.exists()):
            continue
        files, names = changed_symbols(wt, r["base_sha"])
        hits = find_dupes(r["repo"], files, names)
        found[r["task_id"]] = {"files": files, "names": names, "hits": hits}
        typer.echo(f"{r['task_id']}: searched {names or files}")
        for h in hits:
            if h.get("declined"):
                flag = "CLOSED UNMERGED, same file: read why" if h.get("same_file") else "closed unmerged"
            else:
                flag = "LIKELY DUPLICATE (edits the same file)" if h.get("same_file") else "read it"
            typer.echo(f"  {h['kind']} {h['url']}  {h['title'][:70]}  [{flag}]")
        if not hits:
            typer.echo("  no PR or open issue mentions these names")
    (log.parent / "dupes.json").write_text(json.dumps(found, indent=2) + "\n")


@app.command()
def dashboard(root: Path = typer.Option(Path("pilot"), help="Folder of pilot runs"),
              out: Path = typer.Option(Path("dashboard/index.html"), help="Where to write the page"),
              serve: bool = typer.Option(False, help="Also serve it on localhost"),
              port: int = typer.Option(8787)) -> None:
    """Write the track record as one self-contained web page (runs, proofs, PRs; search and filters)."""
    from .dashboard import build
    rows = track_logs(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(build(rows, root))
    typer.echo(f"wrote {out} ({len(rows)} runs)")
    if serve:
        import functools
        import http.server
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out.parent))
        typer.echo(f"serving http://127.0.0.1:{port}/{out.name}  (Ctrl-C to stop)")
        http.server.ThreadingHTTPServer(("127.0.0.1", port), handler).serve_forever()


@app.command("prove-pr")
def prove_pr(cmd: list[str] = typer.Option(..., "--cmd", help="Test command; repeat for several"),
             base: str = typer.Option("origin/main", help="Ref the change is measured against"),
             mutate: int = typer.Option(0, help="Mutation-check the change with up to N mutants"),
             require_proof: bool = typer.Option(True, help="Fail unless a test fails on base and passes here"),
             summary: Path | None = typer.Option(None, envvar="GITHUB_STEP_SUMMARY",
                                                 help="Append the markdown verdict here")) -> None:
    """Check the change in the current checkout (HEAD vs base): tests pass, and a test proves it.

    Meant for CI on pull requests (see action.yml), and works the same locally on any branch.
    """
    cwd = Path.cwd()
    r = subprocess.run(["git", "merge-base", "HEAD", base], cwd=cwd, capture_output=True, text=True)
    if r.returncode != 0:
        typer.echo(f"cannot find the merge base with {base}: {r.stderr.strip()}", err=True)
        raise typer.Exit(2)
    v = run_verify(cmd, cwd, dict(os.environ), base_sha=r.stdout.strip(), mutate=mutate)
    md = proof_summary(v)
    typer.echo(md)
    if summary:
        with summary.open("a") as f:
            f.write(md)
    if not v["passed"] or (require_proof and not (v.get("proof") or {}).get("proven")):
        raise typer.Exit(1)


@app.command("init-task")
def init_task(path: Path = typer.Argument(..., help="Local clone of the repo"),
              repo: str = typer.Option(..., help="owner/name on GitHub"),
              task_id: str = typer.Option(..., "--id", help="e.g. yc-acme-audit (see README: naming)"),
              out: Path | None = typer.Option(None, help="Write here instead of printing")) -> None:
    """Draft an audit task file, with setup and verify commands taken from the repo's CI (or its manifest)."""
    from .infer import audit_task_file
    text, source = audit_task_file(path, repo, task_id)
    typer.echo(f"setup/verify from: {source} (check them before running)", err=True)
    if out:
        out.write_text(text)
        typer.echo(f"wrote {out}", err=True)
    else:
        typer.echo(text)


@app.command()
def report(log: Path = typer.Option(Path("results/results.jsonl")), out: Path | None = typer.Option(None)) -> None:
    md = to_markdown(summarise(load_results(log)))
    if out:
        out.write_text(md)
        typer.echo(f"wrote {out}")
    else:
        typer.echo(md)


@app.command()
def check(tasks_file: Path) -> None:
    """Show which task issues are still open and have no linked PR. Read-only; needs `gh`."""
    typer.echo("task\tissue\tstate\tassignees\tlinked PRs\tverdict")
    for t in read_tasks(tasks_file):
        if not t.issue_url:
            typer.echo(f"{t.id}\t-\t-\t-\t-\tno issue")
            continue
        r = subprocess.run(["gh", "issue", "view", t.issue_url, "--json", "state,assignees,closedByPullRequestsReferences"],
                           capture_output=True, text=True)
        if r.returncode != 0:
            typer.echo(f"{t.id}\t{t.issue_url}\t?\t?\t?\tgh error: {r.stderr.strip()[:80]}")
            continue
        d = json.loads(r.stdout)
        prs, assignees = len(d.get("closedByPullRequestsReferences") or []), len(d.get("assignees") or [])
        free = d["state"] == "OPEN" and not prs and not assignees
        typer.echo(f"{t.id}\t{t.issue_url}\t{d['state']}\t{assignees}\t{prs}\t{'FREE' if free else 'taken'}")


@app.command()
def scout(
    repos: list[str] = typer.Argument(..., help="owner/name repos to search"),
    since: str = typer.Option("2026-01-01", help="Only issues created on or after this date"),
    max_comments: int = typer.Option(3, help="Skip issues with longer threads"),
    team_only: bool = typer.Option(True, help="Only issues filed by members/collaborators"),
) -> None:
    """Find open issues worth dispatching: team-filed, no PR, unassigned, not claimed. Read-only; needs `gh`."""
    from .scout import scout_repo

    for repo in repos:
        try:
            found, rejected = scout_repo(repo, since, max_comments, team_only)
        except (subprocess.CalledProcessError, KeyError, TypeError) as e:
            typer.echo(f"# {repo}: error {str(e)[:80]}")
            continue
        typer.echo(f"# {repo}: {len(found)} candidates; skipped {dict(sorted(rejected.items()))}")
        for c in found:
            typer.echo(f"{c.url}\t{c.created}\t{c.author}\t{c.comments}\t{','.join(c.labels)}\t{c.title[:80]}")


@app.command("open-to-prs")
def open_to_prs_cmd(repos: list[str] = typer.Argument(..., help="owner/name repos to check")) -> None:
    """Can an outsider's fix land in these repos? Check before spending on a run. Read-only; needs `gh`."""
    from .scout import check_repo

    for repo in repos:
        ok, why = check_repo(repo)
        typer.echo(f"{'yes' if ok else 'NO '}\t{repo}\t{why}")


replay_app = typer.Typer(no_args_is_help=True, help="Historical replay: score agents on issues the project already fixed.")
app.add_typer(replay_app, name="replay")

DEFAULT_SETUP = ['uv venv --quiet --python 3.12 "$VENV"',
                 'uv pip install --quiet --python "$VENV/bin/python" -e . pytest pytest-cov pytest-timeout pytest-rerunfailures bokeh']


@replay_app.command("build")
def replay_build(
    repo: str = typer.Option(..., help="owner/name"),
    since: str = typer.Option(..., help="Only PRs merged on/after this date (YYYY-MM-DD); later = less training-data overlap"),
    want: int = typer.Option(10, help="Stop after this many validated tasks"),
    max_candidates: int = typer.Option(25),
    workdir: Path = typer.Option(..., help="Where the base clone and temporary validation worktrees live"),
    out: Path = typer.Option(..., help="Task file to write"),
) -> None:
    from .replay import build

    tasks = build(repo, since, want, workdir, DEFAULT_SETUP, out, max_candidates=max_candidates)
    typer.echo(f"wrote {len(tasks)} validated tasks to {out}")


@replay_app.command("score")
def replay_score(
    tasks_file: Path = typer.Argument(...),
    log: Path = typer.Option(..., help="results.jsonl from `run`"),
    workdir: Path = typer.Option(..., help="Same --workdir the run used"),
    out: Path = typer.Option(None, help="Default: <log dir>/scored.jsonl"),
) -> None:
    from .replay import score

    out = out or log.parent / "scored.jsonl"
    score(tasks_file, log, workdir, out)
    typer.echo(f"wrote {out}; run `patch-and-prove report --log {out}`")


@app.command("mock-server")
def mock_server(port: int = 8765) -> None:
    """Serve the fake Devin API locally. Point runs at it with --base-url http://127.0.0.1:8765."""
    from .mock_server import serve

    serve(port)


if __name__ == "__main__":
    app()
