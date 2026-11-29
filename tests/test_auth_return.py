"""Auth redirect -> pages/auth/index -> return to original page with query kept.

Two layers:
1. Structure-level assertions on app.boundary.auth_return: fail-closed on
   unauthenticated / tampered redirect; path+query from the auth page's redirect
   parameter, not a caller-supplied copy.
2. A real Chromium browser renders a stub mini-program page stack using the
   ENGINE's real decision objects, walks redirect->auth->return, and captures
   screenshots. Frames are driven by engine output, not hand-written text.

Fail-closed browser path: CHROME_EXECUTABLE env var first, then common fixed
locations. If a browser is genuinely unavailable the case FAILS (not skips),
because the order requires a screenshot as AC3.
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

SHOTS = ROOT / "evidence" / "shots"
_CANDIDATES = [
    os.environ.get("CHROME_EXECUTABLE", ""),
    "D:/BrowserData/.playwright/chromium_headless_shell-1243/"
    "chrome-headless-shell-win64/chrome-headless-shell.exe",
    "C:/Users/Administrator/AppData/Local/ms-playwright/"
    "chromium-1243/chrome-win64/chrome.exe",
]
CHROME = next((c for c in _CANDIDATES if c and os.path.exists(c)), None)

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


def test_browser_redirect_and_return_screenshots():
    """Real Chromium: frames built from the ENGINE's real decision objects."""
    try:
        from playwright.sync_api import sync_playwright
    except ImportError as exc:
        raise AssertionError(f"playwright required for the AC3 screenshot: {exc}")
    assert CHROME, "no chromium executable found; set CHROME_EXECUTABLE (AC3 needs a screenshot)"

    SHOTS.mkdir(parents=True, exist_ok=True)
    entry = "member_event_detail"
    initial_denied = decide(entry, "verified")  # control: verified sees real entry
    redirect = decide(entry, "guest")            # guest -> auth page
    aq = _auth_query(entry, ORIGINAL_QUERY)
    returned = auth_return(entry, ORIGINAL_QUERY,
                           authenticated=True, auth_query=aq)

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, executable_path=CHROME)
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.set_content(
            "<!doctype html><meta charset='utf-8'>"
            "<style>body{font-family:sans-serif;margin:0;background:#f5f6f8;color:#1f2329}"
            ".bar{background:#0052d9;color:#fff;padding:14px 16px;font-size:16px}"
            ".box{padding:20px 16px}.tag{display:inline-block;background:#e8f3ff;"
            "color:#0052d9;padding:4px 10px;border-radius:12px;font-size:13px}"
            "h2{font-size:20px}p{font-size:14px;color:#4b5563;line-height:1.7}"
            ".kv{font-family:monospace;font-size:12px;background:#eef0f3;padding:8px;border-radius:6px}"
            "</style><div class='bar' id='bar'></div><div class='box'>"
            "<span class='tag' id='tag'></span><h2 id='title'></h2>"
            "<p id='detail'></p><div class='kv' id='kv'></div></div>"
            "<script>window.render=(r)=>{document.getElementById('bar').textContent=r.app;"
            "document.getElementById('tag').textContent=r.path;"
            "document.getElementById('title').textContent=r.title;"
            "document.getElementById('detail').textContent=r.detail;"
            "document.getElementById('kv').textContent=JSON.stringify(r.query);"
            "document.title=r.path;};</script>"
        )

        def shot(name, engine_state, title, detail, query):
            r = {"app": "Fictional member mini program",
                 "path": engine_state, "title": title,
                 "detail": detail, "query": query}
            page.evaluate("(r)=>window.render(r)", r)
            assert page.title() == r["path"]
            page.screenshot(path=str(SHOTS / name), full_page=True)
            return SHOTS / name

        f1 = shot("01_restricted_entry.png",
                  initial_denied["path"], "Member-only event detail",
                  "An authenticated member reaches the entry. Guest/unverified "
                  f"get {redirect['outcome']} (HTTP {redirect['api_status']}).",
                  ORIGINAL_QUERY)
        f2 = shot("02_auth_page.png", redirect["path"], "Authentication required",
                  "Guest taps the restricted entry and is redirected to auth; "
                  "the original entry is carried in the redirect query.", aq)
        f3 = shot("03_return_to_original.png", returned["path"],
                  "Back to member-only event detail",
                  "After successful authentication the app returns to the original "
                  "page; query values come from the auth redirect.", returned["query"])
        browser.close()

    for f in (f1, f2, f3):
        assert f.exists() and f.stat().st_size > 1000
    (SHOTS / "manifest.json").write_text(json.dumps({
        "environment": "Chromium headless shell, local stub mini-program page stack",
        "engine_driven": True,
        "frames": [
            {"file": f1.name, "path": initial_denied["path"]},
            {"file": f2.name, "path": redirect["path"],
             "api_status": redirect["api_status"], "outcome": redirect["outcome"]},
            {"file": f3.name, "path": returned["path"], "query": returned["query"]},
        ],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
