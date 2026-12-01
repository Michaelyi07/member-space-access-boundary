# Access-Boundary E2E Tests — Three Identity Types

Parameterised, fail-closed test suite for the access boundary of a fictional
mini program: 8 entry points x 3 identities = 24 matrix cells, restricted-API
401/403 checks, and an authentication redirect -> original-page return flow.
The 24 matrix cells are driven by **miniprogram-automator** against a real
WeChat mini program (`miniprogram/`), and AC3 screenshots are captured from
the real mini-program runtime (`evidence/mp_shots/`).

All names, pages and data are fictional; no real client, person or enterprise
appears. No overseas SDK; no credentials; no real personal data.

## How it is built

| Path | Role |
|---|---|
| `boundary_matrix.yaml` | Expected matrix, 8x3 = 24 cells — **single source of truth for expectations** |
| `app/boundary.py` | Decision engine under test (rules written in code, NOT read from the matrix); fail-closed on unknown input |
| `app/api.py` | S3-MINI / S2-IAM interface stub (FastAPI) returning real HTTP 401/403 via ASGI |
| `tests/test_access_matrix.py` | 24 parametrised cases + structural completeness gate + differential controls |
| `tests/test_api_boundary.py` | Restricted endpoint 401/403 vs empty-200; contact visibility; public control |
| `tests/test_auth_return.py` | Redirect/return path+query structural assertions |
| `miniprogram/` | **Real WeChat mini program** (10 pages + boundary engine in `app.js`) driven by automator |
| `tools/automator_runner.js` | miniprogram-automator driver: reLaunch each of the 24 cells, read `page.data()` (outcome / api_status / contact_visible) |
| `tools/ac3_capture.js` | AC3 walk: restricted entry -> auth page -> authentication -> return, with real screenshots |
| `evidence/automator_24_raw.txt` | Raw output of the real 24-cell automator run (24/24 passed) |
| `evidence/mp_shots/*.png` | Three screenshots from the real mini-program runtime + manifest |
| `verification_log.md` | Real commands and raw outputs |
| `tools/mp_bridge.js` | Legacy integration stub (superseded by the real automator scripts above) |

The engine is independent of the expectation file: if a rule is wrong, the
parametrised test goes red. Mutation checks in the verification log confirm
this (removing the redirect rule -> 4 failures; exposing the contact -> 3 failures).

## Framework note (as specified by the order)

The order's framework — **miniprogram-automator + pytest** — is used for real:

- `pytest` (Python) checks the YAML matrix structure, the decision engine
  (`app/boundary.py`) and the FastAPI interface stub for S3-MINI / S2-IAM;
- `miniprogram-automator` (Node) drives the **real mini program** in
  `miniprogram/` — all 24 matrix cells are evaluated by reLaunching each entry
  page as each identity in the WeChat DevTools runtime and reading the page's
  observable decision out of `page.data()`. `boundary_matrix.yaml` remains the
  single source of truth; the Python driver feeds the rows to the Node driver.

Runtime: WeChat DevTools 2.02.2609231, miniprogram-automator 0.13.0, AppID from
`miniprogram/project.config.json`. The interface stub remains for the two
**dependency** tickets (S3-MINI / S2-IAM) only, as the order permits.

## How to run

```
# Python-side suite (matrix structure, decision engine, API stub)
$ python -m pytest -q
53 passed

# Real mini-program run (needs WeChat DevTools with the service port enabled)
$ npm i miniprogram-automator
$ cli reset-fileutils --project <repo>/miniprogram
$ cli auto --project <repo>/miniprogram --auto-port 9420
$ python tools/run_24.py     # 24 cells -> evidence/automator_24_raw.txt
$ node tools/ac3_capture.js  # 3 screenshots -> evidence/mp_shots/
```

Requirements: Python 3.11+ with the pinned offline-suite dependencies in
`requirements.txt` (pytest, fastapi, httpx, pyyaml — see file for exact
versions), Node.js 18+ with
`miniprogram-automator`, WeChat DevTools with CLI/HTTP service port and an
AppID the account can develop. All data/pages are fictional; the AppID in the
project config is a test mini program owned by the delivery operator.

## Acceptance-criteria map

| AC | Evidence |
|---|---|
| 1. All 24 matrix cells have tests and pass | `evidence/automator_24_raw.txt` — real miniprogram-automator run: **24 passed, 0 failed**; also 24 pytest matrix cases + 53 total |
| 2. Restricted API returns 401/403 | `test_api_boundary.py`: guest->401, unverified->403, unknown->403, verified->200 nonempty, empty-200 forbidden; automator run asserts api_status per cell |
| 3. Screenshot shows return to original page | `evidence/mp_shots/01/02/03` + manifest — real mini-program runtime: restricted entry -> `pages/auth/index` -> original page with `identity=verified` and query preserved |
