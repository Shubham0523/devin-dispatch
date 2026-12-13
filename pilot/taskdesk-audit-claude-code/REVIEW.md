# taskdesk-audit (Claude Code, bug-hunt mode)

Target: [taskdeskdev/taskdesk](https://github.com/taskdeskdev/taskdesk), base `968f5845` (master, 2026-12-13).
Why audit mode: none of the 93 open issues was free. Each was claimed, had an open PR, was already fixed on master,
or was a feature waiting on a maintainer decision.

## The bug

A new task's first title is the first line of its prompt. When that line is longer than 80 characters,
`promptTitle` (`server/firsttitle.ts`) cuts it to 77 and adds `…`. The cut used `first.slice(0, 77)`, which counts
UTF-16 code units, not characters. If an emoji (or any other character outside the BMP) sits at the cut, only its
first half is kept. The stored task title then ends in a lone surrogate, which the app shows as `�…`.

How a person hits it: start a task whose first line is over 80 characters with an emoji at characters 77–78, for
example a message typed on the phone or sent through a messenger. The broken title shows the moment the task is
created. Normally the small model renames the task a few seconds later (`summarize` in `server/runner.ts`). The broken
title stays when that rename gives nothing: no ready model account, offline, or a model error.

## The fix

The cut now counts whole characters: `[...first]`, then `slice(0, 77).join('')`. The `> 80` check counts the same way.
That is 1 line changed in `server/firsttitle.ts` and 1 new test in `server/firsttitle.test.ts`.
`firsttitle.ts` already says it is "Pure, tested in firsttitle.test.ts".

It is the same pattern the maintainers merged for memory index lines in #2085 (`[...s].slice(0, n).join('')`, merged
by timgutberlet) and the Slack emoji cut fix (#2058).

## Proof

- Harness: outcome **verified**. `pnpm typecheck` passes. `pnpm test` adds **no new failing test**: 42 tests already
  fail on this Mac (Linux/shell-script, network and relay timing tests) and fail the same way with and without the fix.
  Flaky: none.
- Fail-then-pass: **proven** by the harness. The test `promptTitle: a cut keeps whole characters (an emoji at the cut
  is not split)` fails on the original source and passes with the fix.
- Human re-check: I restored `server/firsttitle.ts` from `968f5845` and ran `node --test server/firsttitle.test.ts`.
  The new test fails. With the fix, all 10 pass.

## Cost

$0.51 (USD API-equivalent), 18 turns, 20 minutes wall time (most of it the full test suite), sandboxed with no
network.

## Agent self-report accuracy

**Underclaim.** Claude Code reported `tests_passed: false` because `pnpm` could not take its store lock in the
sandbox, so it ran `tsc` and `node --test` directly. The harness's own verify run passed.

## Risks and review notes

- **Small impact.** The broken title usually lasts seconds, until the model title replaces it. Say so in the PR; don't
  oversell it.
- **`mayRetitle`** compares `task.title === promptTitle(task.prompt)`. A task created before the fix, with an emoji at
  the cut, would no longer match, so the model could not rename it. That only affects such tasks created before the
  update whose rename has not happened yet. In practice it is nothing.
- A line of 79 emoji (158 code units) used to be cut and is now kept whole. That is correct: 80 characters is the
  documented limit ("at most 80 characters").
- Not checked: other `.slice` cuts on text a person writes, e.g. `renameForLater` (`slice(0, 90)` on a model title,
  which is at most 38 characters). Kept out on purpose: one topic per PR.
- The test asserts exact output, not a weakened check. The diff touches no existing assertion.
