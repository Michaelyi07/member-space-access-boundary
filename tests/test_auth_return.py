"""Auth redirect -> pages/auth/index -> return to original page with query kept.

Two layers:
1. Structure-level assertions on app.boundary.auth_return: fail-closed on
   unauthenticated / tampered redirect; path+query from the auth page's redirect
   parameter, not a caller-supplied copy.
2. Assert the AC3 evidence produced by the real mini program (tools/ac3_capture.js,
   driven by miniprogram-automator) is present and sound. No browser stub is used.
"""
from __future__ import annotations

import json
import os
import sys
import urllib.parse
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.boundary import auth_return, decide, PAGES  # noqa: E402


ORIGINAL_QUERY = {"entry_id": "evt-secret-1", "from": "event_card", "tab": "detail"}
RESTRICTED = ["member_event_detail", "member_directory", "concierge_chat"]


def _auth_query(entry: str, query: dict) -> dict:
    return {"redirect": PAGES[entry], **query, "from_auth": "true"}


@pytest.mark.parametrize("entry", RESTRICTED)
@pytest.mark.parametrize("identity", ["guest", "unverified"],
                         ids=["guest", "unverified"])
def test_restricted_entry_redirects_to_auth_page(entry, identity):
    """Every restricted entry redirects for guest AND unverified (6 cases).
    Note: member_directory + unverified is an explicit deny, not a redirect;
    that cell is covered in the 24-cell matrix, so assert the two alternatives
    here with the concrete expected value (never a conditional skip)."""
    d = decide(entry, identity)
    if entry == "member_directory" and identity == "unverified":
        assert d["outcome"] == "denied"
        assert d["api_status"] == 403
    else:
        assert d["outcome"] == "auth_redirect"
        assert d["path"] == "pages/auth/index"
        assert d["api_status"] in (401, 403)


def test_auth_return_preserves_original_path_and_query():
    aq = _auth_query("member_event_detail", ORIGINAL_QUERY)
    r = auth_return("member_event_detail", ORIGINAL_QUERY,
                    authenticated=True, auth_query=aq)
    assert r["returned"] is True
    assert r["path"] == PAGES["member_event_detail"]
    assert r["query"]["entry_id"] == "evt-secret-1"
    assert r["query"]["from"] == "event_card"
    assert urllib.parse.unquote(r["query"]["entry_id"]) == "evt-secret-1"


def test_auth_return_unauthenticated_fails_closed():
    """Blocker fix: without authentication there is no return."""
    aq = _auth_query("member_event_detail", ORIGINAL_QUERY)
    r = auth_return("member_event_detail", ORIGINAL_QUERY,
                    authenticated=False, auth_query=aq)
    assert r["returned"] is False
    assert r["path"] == PAGES["denied"]


def test_auth_return_tampered_redirect_fails_closed():
    """Blocker fix: a redirect to a different entry cannot return."""
    aq = {"redirect": PAGES["home"], "entry_id": "evt-secret-1"}
    r = auth_return("member_event_detail", ORIGINAL_QUERY,
                    authenticated=True, auth_query=aq)
    assert r["returned"] is False
    assert r["path"] == PAGES["denied"]


def test_auth_return_query_from_auth_redirect_not_caller_copy():
    """Blocker fix: preserved query comes from the auth redirect's carried
    params, so a caller cannot spoof a different entry_id."""
    aq = {"redirect": PAGES["member_event_detail"], "entry_id": "real-from-auth"}
    r = auth_return("member_event_detail", {"entry_id": "spoofed"},
                    authenticated=True, auth_query=aq)
    assert r["query"]["entry_id"] == "real-from-auth"


def test_auth_return_unknown_entry_fails_closed():
    r = auth_return("__unknown__", ORIGINAL_QUERY,
                    authenticated=True, auth_query={"redirect": "x"})
    assert r["returned"] is False
    assert r["path"] == PAGES["denied"]


def test_ac3_real_mini_program_evidence_present():
    """AC3 screenshots come from the real mini program (tools/ac3_capture.js),
    not from a browser stub. Assert the committed evidence exists and is sound."""
    import json
    shots = ROOT / "evidence" / "mp_shots"
    manifest = shots / "manifest.json"
    assert manifest.exists(), "AC3 manifest missing (real mini-program run)"
    m = json.loads(manifest.read_text(encoding="utf-8"))
    assert m.get("ok") is True
    assert "mini-program" in m.get("environment", "").lower()
    assert m.get("return_path") == PAGES["member_event_detail"]
    assert m["return_query"]["entry_id"] == "evt-secret-1"
    assert m["return_query"]["identity"] == "verified"
    frames = m["frames"]
    assert [f["file"].rsplit("/", 1)[-1] for f in frames] == [
        "01_restricted_entry.png", "02_auth_page.png", "03_return_to_original.png"]
    for f in frames:
        p = ROOT / f["file"]
        assert p.exists() and p.stat().st_size > 1000, p
