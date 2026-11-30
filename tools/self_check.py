"""Offline, deterministic self-check of the committed delivery evidence.

No browser, no WeChat DevTools, no network, no credentials. Verifies that the
AC1/AC3 evidence files are present, internally consistent, and match the YAML
matrix — so a reviewer in a clean sandbox can verify the delivery's integrity.

Run: python tools/self_check.py   (exit 0 = all checks passed)
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
checks: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    checks.append((name, bool(ok), detail))


def main() -> int:
    matrix = yaml.safe_load((ROOT / "boundary_matrix.yaml").read_text(encoding="utf-8"))
    rows = matrix["rows"]
    check("matrix has 24 unique cells", len(rows) == 24 and
          len({(r["entry"], r["identity"]) for r in rows}) == 24, f"{len(rows)} rows")

    # AC1: raw automator output has 24 PASS lines matching the YAML expectations
    raw = ROOT / "evidence" / "automator_24_raw.txt"
    check("AC1 raw output exists", raw.exists())
    if raw.exists():
        text = raw.read_text(encoding="utf-8")
        check("AC1 result line 24 passed / 0 failed",
              "RESULT: 24 passed, 0 failed, total 24" in text)
        parsed = {}
        for line in text.splitlines():
            if not line.startswith("[PASS]"):
                continue
            # format: [PASS] <entry padded> / <identity padded> expect=<outcome>/<path padded>/<status>  observed: path=<p> outcome=<o> status=<s> contact=<c>
            # expectation: "expect=<outcome padded>/<path padded>/<status>"
            em = re.search(r"expect=(visible|auth_redirect|denied)\s*/(pages/\S+?)\s*/(\d+)\s+observed:", line)
            om = re.search(r"observed: path=(\S+) outcome=(\S+) status=(\d+) contact=(\S+)", line)
            hm = re.match(r"\[PASS\] (\S+)\s+/ (\S+)\s+", line)
            if em and om and hm:
                parsed[(hm.group(1), hm.group(2))] = {
                    "outcome": em.group(1), "path": em.group(2), "status": em.group(3),
                    "obs_path": om.group(1), "obs_outcome": om.group(2), "obs_status": om.group(3),
                }
        check("AC1 has 24 parsed PASS rows", len(parsed) == 24, f"{len(parsed)} rows")
        mismatches = []
        for r in rows:
            g = parsed.get((r["entry"], r["identity"]))
            if not g:
                mismatches.append(f"missing {r['entry']}/{r['identity']}")
                continue
            if (g["outcome"] != r["outcome"] or g["status"] != str(r["api_status"]) or
                    g["path"] != r["expect_path"] or g["obs_path"] != r["expect_path"] or
                    g["obs_outcome"] != r["outcome"] or g["obs_status"] != str(r["api_status"])):
                mismatches.append(f"{r['entry']}/{r['identity']}: {g}")
        check("AC1 every row matches YAML outcome/path/status", not mismatches, str(mismatches[:2]))

    # AC3: manifest + three screenshots, internally consistent
    man = ROOT / "evidence" / "mp_shots" / "manifest.json"
    check("AC3 manifest exists", man.exists())
    if man.exists():
        m = json.loads(man.read_text(encoding="utf-8"))
        check("AC3 manifest ok=true", m.get("ok") is True)
        check("AC3 runtime is mini program", "mini-program" in m.get("environment", "").lower())
        check("AC3 return path is original page",
              m.get("return_path") == "pages/event/member-detail", str(m.get("return_path")))
        rq = m.get("return_query", {})
        check("AC3 query preserved (entry_id/identity)",
              rq.get("entry_id") == "evt-secret-1" and rq.get("identity") == "verified", str(rq))
        frames = m.get("frames", [])
        check("AC3 has three frames", len(frames) == 3, f"{len(frames)} frames")
        sizes_ok = all((ROOT / f["file"]).exists() and
                       (ROOT / f["file"]).stat().st_size == f.get("bytes") and
                       f["bytes"] > 1000 for f in frames)
        check("AC3 frames exist with matching byte sizes", sizes_ok)

    # No stale browser-stub evidence
    check("legacy browser-stub screenshots removed", not (ROOT / "evidence" / "shots").exists())

    for name, ok, detail in checks:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f"  ({detail})" if detail else ""))
    failed = sum(1 for _, ok, _ in checks if not ok)
    print(f"SELF_CHECK: {len(checks) - failed} passed, {failed} failed, total {len(checks)}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
