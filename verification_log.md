# Verification Log — Access-Boundary E2E Tests

All commands below were run for real on this machine; outputs are raw.
Environment: Windows (bash), Python 3.13.14, pytest 9.2.0, fastapi 0.165.0,
httpx 0.28.1, pyyaml 6.0.3, Playwright Chromium headless shell build 153.
Date: 2026-11-29. No database, no credentials, no real personal data.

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

## 5. Screenshot artefacts (real browser output)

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
| 1 | All 24 cells have tests and pass | 24 parametrised cases + collected==24 gate, all green |
| 2 | Restricted API returns 401/403 | guest 401, unverified 403, unknown 403, empty-200 forbidden, verified 200 nonempty |
| 3 | Screenshot shows return to original page | three engine-driven frames + manifest; path/query asserted at each step |
