# Task 4.6 independent review (browser-only 3,900-LLOC calibration gate)

Date: 2026-12-07. Reviewer: fresh-context, read-only. Base: `main` at e9e41da.
Files under review: `scripts/quality_policy.py`, `quality.toml`,
`tests/engineering/test_browser_budget.py`, `test_storage_budget.py`,
`test_gridcraft_budget.py`, `test_adapter_budget.py`, and the
`second_budget_calibration` fields of
`.kiro/specs/craftreport-browser-verification/spec.json`.

## Verdict: ACCEPT-WITH-FINDINGS (one Minor, three FYI)

The exact 3,900 override is implemented in both places, bound to
`second-budget-calibration-proposal.md`, and the tests detect every reversion
tried. No finding requires a change to the seven files.

## Findings

1. Minor, commit workflow (not a defect in the 4.6 files). With the untracked
   test files present, the whole-scope hook fails on a tree of HEAD plus the
   seven files: Pyright strict reports 506 errors, all in
   `tests/gridcraft/test_app_export.py`, `test_export_admission_safety.py`,
   `test_export_journey.py`, `test_publication_facts.py`,
   `test_publication_providers.py`, `test_publication_safety.py` and
   `tests/browser_verification/test_linux_profile.py`, which depend on
   uncommitted gridcraft and 5.1 source. Stashing tracked changes alone does not
   remove them. Repair: the selective commit must also keep untracked files out
   of the hook's tree (for example `git stash --include-untracked --keep-index`,
   or a clean worktree). With those files absent the same tree passes (below).
2. FYI. In `quality.toml` `[scope_approval.browser-verification]` only
   `approved`, `capability_id` and `budget_amendment_reference` are read by
   `scripts/quality_policy.py:135-148`. `limits`, `budget_amendment_approved_at`,
   `budget_gate_state` and both `previous_*` keys are record-only text; nothing
   else in the repository reads them. Same as the 4.0 and 12.0 precedents.
3. FYI. `budget_gate_state` already says "task-review-accepted" and `spec.json`
   says `gate_implemented: true` before the commit. The task text prescribes
   both strings; they become true only once this is committed.
4. FYI. `test_limits_ignore_environment_and_command_line`
   (`tests/engineering/test_browser_budget.py:92`) uses guessed variable names.
   The real proof is by reading: `quality_policy.py`, `check_quality.py` and
   `quality_measurement.py` contain no environment access, and `--root` is the
   only argument.

## Mechanical results

| Check | Result |
| --- | --- |
| `pytest tests/engineering -q` (working tree) | exit 0, 174 passed, 243 subtests |
| `scripts/check_quality.py` (working tree) | exit 0, browser-verification 3,321, no violations or waivers |
| `scripts/check.py --fast` (working tree) | exit 0, 2,278 passed, 2 skipped |
| Ruff lint and format on changed files | exit 0 |
| Pyright on changed files | exit 0, 0 errors |
| `check_quality.py` on `git archive HEAD` plus the seven files | exit 0, browser-verification 3,283 |
| Engineering tests on that export | exit 0, 174 passed |
| `check.py --fast` on that export plus untracked files | exit 1, Pyright 506 errors (finding 1) |
| `check.py --fast` on that export without untracked tests | exit 0, 2,159 passed, 7 skipped |

Mutations on the scratchpad copy, four budget test files (111 tests when intact):

| Mutation | Result |
| --- | --- |
| HEAD policy and HEAD TOML (old 3,400 gate) | 27 failed |
| New policy, HEAD TOML | 29 failed |
| HEAD policy, new TOML | 29 failed |
| Policy 3,900 with the lifecycle reference | 29 failed |
| Policy 3,901 | 30 failed |
| Restored | 111 passed |

Adversarial attempts against a temp repository built from the real
`quality.toml` (27 cases, all as expected):

- 3,899 and 3,900 pass; 3,901 fails with "3901 > 3900".
- Rejected as errors: values 3400, 3901, 4000, 3900.0 and true; either older
  reference as the entry reference or the scope reference, or both together
  with or without 3400; `./` prefix and upper-cased reference; duplicate entry;
  wildcard id; overrides for development-gates and runtime; unapproved entry;
  extra field; rule `module-lloc`.
- Environment variables have no effect.
- Override removed: 1,500 passes and 1,501 fails.
- Raising the global `max_capability_lloc` to 5000 does not lift the browser cap.

## Other checks

- `quality.toml` parses; the scope fields match the task text exactly,
  including the 2,800 history comment. `spec.json` is valid JSON.
- Gridcraft 2,600, adapters 1,800 and snapshot-storage 2,000 are unchanged in
  the policy, the TOML and the three other budget tests, whose diffs are only
  the browser row and the copied reference.
- No existing assertion was deleted or weakened in the four test files; the
  2,800 and older-reference rejections remain and the lifecycle reference and
  3,400 were added.
- `scripts/check_quality.py` is unchanged, which is consistent with the task:
  the checker already reads the limit through the policy.
- The proposal's "Text updates" (`design.md`, steering, `tasks.md` note) are not
  applied.
- Development-gates is 1,217 of 1,500, unchanged.
- The change alters no current pass/fail outcome: 3,321 was also under 3,400.
  Largest production module is 300 and largest function 50, so module and
  function limits are untouched.
- No `noqa`, `type: ignore` or placeholder markers were added. The `noqa` string
  inside a test fixture already exists at HEAD.

## Evidence basis

- Verified by running: every row in the tables above, the 27 adversarial cases,
  TOML and JSON parsing.
- Verified by reading: diffs of all seven files, `quality_policy.py` and
  `check_quality.py` in full, the task text, the proposal's status and
  text-update sections, the implementer's RED and removal logs.
- Inferred: that the hook leaves untracked files in place during a commit. I
  simulated the tree rather than running the hook. The simulated runs imported
  `craftreport` and `craftreport_gridcraft` from the export through
  `PYTHONPATH`, with Pyright using the repository interpreter.
