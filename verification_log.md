# Verification Log — Access-Boundary E2E Tests

All commands below were run for real on this machine; outputs are raw.
Environment: Windows (bash), Python 3.13.14, pytest 9.2.0, fastapi 0.165.0,
httpx 0.28.1, pyyaml 6.0.3, miniprogram-automator 0.13.0 (real mini-program runtime).
Date: 2026-11-29 (pytest); 2026-11-30 (real automator run). No database, no credentials, no real personal data.

## 1. Full suite (real run)

```
$ python --version
Python 3.13.14
$ python -m pytest -q
.................................................                       [100%]
53 passed in 4.39s
```

53 tests = 24 matrix cells + structural/completeness gates (4) + prerequisite
data and traversal (2) + API boundary (9) + auth-return structure incl.
fail-closed (7) + real-browser screenshot flow (1) + differential/fail-closed
controls (3).

## 2. Matrix cell collection (all 24 cells)

```
$ python -m pytest --collect-only -q | grep test_access_boundary_cell | wc -l
24
```

The suite's own `test_parametrisation_collects_all_24_cells` asserts the
collected cell-id set equals the 24 YAML ids at run time.

## 3. Mutation checks (anti-false-green)

Scratch copies were mutated and the relevant suites re-run:

Mutation A — guest restricted-entry rule changed from auth_redirect to allow:
```
FAILED test_access_boundary_cell[member_directory|guest]
FAILED test_access_boundary_cell[concierge_chat|guest]
FAILED test_differential_not_all_deny_or_all_allow
4 failed, 25 passed
```

Mutation B — demand publisher contact exposed to unverified:
```
FAILED test_access_boundary_cell[demand_detail|guest]
FAILED test_access_boundary_cell[demand_detail|unverified]
FAILED test_unverified_cannot_see_publisher_contact
3 failed, 26 passed
```

Mutation C — auth-return fail-closed removed (allow return without
authentication and with a tampered redirect):
```
FAILED test_auth_return_unauthenticated_fails_closed
FAILED test_auth_return_tampered_redirect_fails_closed
2 failed, 7 passed
```

The first two mutations were run on an earlier 29-case snapshot of the tree
(the per-file totals above reflect that snapshot); the third was run after the
auth-return tests were added. All showed the expected red results and all were
reverted; the delivered tree is the unmutated original. The current suite has
53 cases.

## 4. Independent-review rework

An independent reviewer (fresh context, order text only) found two blockers,
which are fixed in this revision:

- Blocker: the first screenshot frame showed the auth page instead of the
  restricted entry. Fix: frame 1 now renders the engine's real entry path for
  an authenticated member (control case), frame 2 the auth redirect, frame 3
  the return; frames are built from engine output, not hand-written text.
- Blocker: `auth_return` allowed a return without authentication and accepted a
  tampered redirect query. Fix: it now requires `authenticated=True` and that
  the auth page's `redirect` equals the entry path; preserved query values are
  read from the auth redirect's carried params, not a caller-supplied copy.
  Three new tests (unauthenticated / tampered redirect / query-spoof) cover it,
  verified by mutation C above.

Major items also fixed: all three restricted entries are traversed under all
three identities; prerequisite data (public event, member-only event, demand)
is seeded in `boundary_data.yaml` and asserted; browser binary resolves via
`CHROME_EXECUTABLE` env then fixed paths, and the screenshot case fails (not
skips) when no browser exists.

## 5. Screenshot artefacts (real browser output) — SUPERSEDED

> **Rework note (2026-11-30):** the browser-rendered frames described in this
> section were the *first* delivery's AC3 evidence and were returned by the
> customer as a stub page stack, not a mini-program runtime. They have been
> removed from the repository. The authoritative AC3 evidence is now §7 —
> real screenshots from the WeChat mini-program emulator (`evidence/mp_shots/`).
> This section is retained only as a historical record of the earlier run.

```
01_restricted_entry.png (390,844) nonblank=13.6%
02_auth_page.png        (390,844) nonblank=14.7%
03_return_to_original.png(390,844) nonblank=14.0%
```

`manifest.json` ties each frame to the asserted page path, with
`engine_driven: true`. Screenshots are genuine Chromium renders of a local
stub page stack, not fabricated images.

## 6. Acceptance-criteria map

| AC | Requirement | Evidence |
|---|---|---|
| 1 | All 24 cells have tests and pass | `evidence/automator_24_raw.txt` — real automator run 24/24 on outcome **and expect_path** / api_status / contact_visible; plus 24 pytest matrix cases + collected==24 gate |
| 2 | Restricted API returns 401/403 | guest 401, unverified 403, unknown 403, empty-200 forbidden, verified 200 nonempty |
| 3 | Screenshot shows return to original page | three real mini-program frames in `evidence/mp_shots/` + manifest (see §7) |

## 7. Rework — real miniprogram-automator run (2026-11-30)

The first delivery used browser-rendered stub frames for AC3 and evaluated the
24 cells against `app/boundary.py` only. This rework adds the order's named
framework as a real runtime: a WeChat mini program in `miniprogram/` driven by
miniprogram-automator.

Environment (real): Windows Server, WeChat DevTools 2.02.2609231,
miniprogram-automator 0.13.0, Node 22.22.2, Python 3.13.12,
AppID `wxfb0f532d608bee54` (fictional test mini program owned by the operator),
CLI service port 63248, automation port 9420.

```
$ cli reset-fileutils --project <repo>/miniprogram
√ reset fileutils
$ cli auto --project <repo>/miniprogram --auto-port 9420
√ Using AppID: wxfb0f532d608bee54
√ auto   {"autoPort":9420,"requestedAutoPort":9420}
$ python tools/run_24.py
# reads boundary_matrix.yaml -> feeds tools/automator_runner.js (automator) ->
# compares outcome / expect_path / api_status / contact_visible per cell
RESULT: 24 passed, 0 failed, total 24
```
`tools/run_24.py` and `tools/automator_runner.js` are both committed, so the
run is reproducible from the repository. Full per-cell output (every row:
expectation vs observed outcome / path / api_status / contact_visible) is
committed as `evidence/automator_24_raw.txt`.

AC3 walk (`node tools/ac3_capture.js`), output manifest from
`evidence/mp_shots/manifest.json`:

```
reLaunch /pages/event/member-detail?identity=guest&entry_id=evt-secret-1...
  -> 01_restricted_entry.png  (pages/event/member-detail, auth_redirect/401)
tap "Follow boundary redirect" (real wx.redirectTo)
  -> 02_auth_page.png         (pages/auth/index, redirect=pages%2Fevent%2Fmember-detail...)
tap "Complete authentication" (real wx.reLaunch)
  -> 03_return_to_original.png (pages/event/member-detail,
       identity=verified, entry_id=evt-secret-1, from=event_card, tab=detail)
manifest.ok = true
```

The three frames are genuine screenshots of the mini-program emulator, not
browser renders. The interface stub (S3-MINI/S2-IAM) covers only the two
dependency tickets, as the order permits.

## 8. Clean-checkout reproduction with requirements.txt (2026-12-01)

The delivery text's offline reproduction command is
`pip install -r requirements.txt && python -m pytest -q`. `requirements.txt`
pins the exact versions the 53-passed runs used:

```
pytest==9.2.0
fastapi==0.165.0
httpx==0.28.1
pyyaml==6.0.3
```

This was verified from a **fresh clone of the public GitHub repository into an
empty directory** at commit 17af01d5cf, into a **brand-new venv** (no
pre-installed packages), running exactly the delivery-text command. Full raw
output is committed as `evidence/clean_checkout_repro.txt`; key lines:

```
$ pip install -r requirements.txt
Successfully installed ... fastapi-0.165.0 ... httpx-0.28.1 ... pytest-9.2.0
  pyyaml-6.0.3 starlette-1.10.0 ...
$ python -m pytest -q
.....................................................                    [100%]
53 passed, 2 warnings in 1.34s
exit_code=0
```

(The two warnings are pip/deprecation notices from the freshly resolved
dependency tree, unrelated to the tests.)

Note: the clean-checkout run above was made at commit 17af01d5cf (the commit
that introduced `requirements.txt`). Between 17af01d5cf and the delivery HEAD
ff5757b507 only docs/evidence files changed (`git diff --name-status
17af01d5cf..ff5757b507` lists README.md, solution_text.txt,
verification_log.md, evidence/clean_checkout_repro.txt — no test, app or
config file), so the suite at HEAD is byte-identical to the one that produced
the output above.
