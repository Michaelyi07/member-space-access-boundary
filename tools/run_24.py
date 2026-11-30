"""Drive the 24-cell access-boundary matrix through the real mini program.

Reads `boundary_matrix.yaml` (single source of truth), feeds each row to
`tools/automator_runner.js` (miniprogram-automator), compares the observed
decision with the expectation, and writes `evidence/automator_24_raw.txt`.

Prerequisites: WeChat DevTools running with the service port enabled, and
`cli auto --project <repo>/miniprogram --auto-port 9420` already issued.
Fails closed: any row with a driver error or a field mismatch is FAIL.
"""
from __future__ import annotations

import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
NODE = os.environ.get("NODE_BIN", "node")
DRIVER = ROOT / "tools" / "automator_runner.js"
MATRIX = ROOT / "boundary_matrix.yaml"
OUTFILE = ROOT / "evidence" / "automator_24_raw.txt"
AUTOMATOR_WS = os.environ.get("AUTOMATOR_WS", "ws://<host>:9420")


def main() -> int:
    matrix = yaml.safe_load(MATRIX.read_text(encoding="utf-8"))
    rows = matrix["rows"]
    assert len(rows) == matrix["meta"]["expected_cells"] == 24

    env = dict(os.environ)
    env["AUTOMATOR_WS"] = AUTOMATOR_WS
    env.pop("NODE_OPTIONS", None)
    env.pop("ELECTRON_RUN_AS_NODE", None)

    stdin = "\n".join(json.dumps({"entry": r["entry"], "identity": r["identity"]}) for r in rows) + "\n"
    p = subprocess.run([NODE, str(DRIVER)], input=stdin.encode("utf-8"),
                       capture_output=True, timeout=300, env=env, cwd=str(ROOT))
    out = p.stdout.decode("utf-8", "replace")
    err = p.stderr.decode("utf-8", "replace")

    observed = {}
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            o = json.loads(line)
        except Exception:
            continue
        if "fatal" in o:
            print("FATAL", o["fatal"][:400])
            return 1
        observed[(o.get("entry"), o.get("identity"))] = o

    lines = [
        "# 24-cell access-boundary matrix - REAL miniprogram-automator run",
        "# framework: miniprogram-automator + pytest; expectations: boundary_matrix.yaml",
        "# runtime: WeChat DevTools (mini-program), automation endpoint " + AUTOMATOR_WS,
        f"# UTC: {datetime.datetime.now(datetime.timezone.utc).isoformat(timespec='seconds')}",
        "# Each row: YAML expectation (outcome / expect_path / api_status / contact_visible)",
        "#           vs observed decision read from the mini-program page via automator.",
        "",
        f"# driver exit code: {p.returncode}",
    ]
    if err.strip():
        lines.append("# driver stderr: " + err.strip()[:500])

    passed = failed = 0
    for r in rows:
        key = (r["entry"], r["identity"])
        o = observed.get(key)
        if not o or not o.get("ok"):
            status, detail = "FAIL", (o or {}).get("error", "no observation")
            failed += 1
        else:
            obs = o["observed"]
            checks = []
            for field in ("outcome", "path", "api_status", "contact_visible"):
                expected_field = "expect_path" if field == "path" else field
                got = obs.get(field)
                want = r.get(expected_field)
                if field == "contact_visible":
                    got, want = bool(got), bool(want)
                if got != want:
                    checks.append(f"{field} {got!r}!={want!r}")
            if checks:
                status, detail = "FAIL", "; ".join(checks)
                failed += 1
            else:
                status = "PASS"
                detail = (f"path={obs.get('path')} outcome={obs.get('outcome')} "
                          f"status={obs.get('api_status')} contact={obs.get('contact_visible')}")
                passed += 1
        lines.append(f"[{status}] {r['entry']:22s} / {r['identity']:10s} "
                     f"expect={r['outcome']:13s}/{r['expect_path']:28s}/{r['api_status']}  observed: {detail}")

    lines += ["", f"RESULT: {passed} passed, {failed} failed, total {len(rows)}"]
    report = "\n".join(lines) + "\n"
    OUTFILE.parent.mkdir(parents=True, exist_ok=True)
    OUTFILE.write_text(report, encoding="utf-8")
    print(f"{passed} passed, {failed} failed -> {OUTFILE}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
