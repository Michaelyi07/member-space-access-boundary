"""Restricted-interface boundary: real HTTP 401/403, never an empty 200 list.

Runs against the FastAPI interface stub via TestClient (real ASGI request/response),
not against a mocked wx.request that fabricates a status code.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.api import build_app  # noqa: E402

client = TestClient(build_app())


@pytest.mark.parametrize(
    "identity,expected",
    [("guest", 401), ("unverified", 403)],
    ids=["guest-401", "unverified-403"],
)
def test_restricted_members_endpoint_status(identity, expected):
    r = client.get("/api/mini/members", headers={"X-Identity": identity})
    assert r.status_code == expected, (
        f"{identity}: expected {expected}, got {r.status_code}")
    body = r.json()
    assert body["detail"]["error"] == "permission_denied"
    assert body["detail"]["outcome"] in ("auth_redirect", "denied")


def test_restricted_endpoint_never_empty_200():
    """Order assertion: must return 401/403, NOT an empty list with 200."""
    for identity in ("guest", "unverified"):
        r = client.get("/api/mini/members", headers={"X-Identity": identity})
        assert r.status_code in (401, 403)
        assert not (r.status_code == 200 and r.json().get("items") == []), (
            f"{identity}: empty-200 leak")


def test_unknown_identity_denied():
    r = client.get("/api/mini/members", headers={"X-Identity": "__unknown__"})
    assert r.status_code == 403


def test_missing_header_is_guest():
    r = client.get("/api/mini/members")
    assert r.status_code == 401  # default guest, fail closed


def test_verified_gets_nonempty_list():
    """Differential control: the same endpoint is usable for a verified member."""
    r = client.get("/api/mini/members", headers={"X-Identity": "verified"})
    assert r.status_code == 200
    assert r.json()["count"] > 0
    assert len(r.json()["items"]) > 0


def test_public_endpoint_stays_200():
    for identity in ("guest", "unverified", "verified"):
        r = client.get("/api/mini/events/public", headers={"X-Identity": identity})
        assert r.status_code == 200


@pytest.mark.parametrize(
    "identity,visible",
    [("guest", False), ("unverified", False), ("verified", True)],
    ids=["guest-hidden", "unverified-hidden", "verified-visible"],
)
def test_publisher_contact_hidden_for_unverified(identity, visible):
    r = client.get("/api/mini/demands/d-1", headers={"X-Identity": identity})
    assert r.status_code == 200
    contact = r.json()["publisher_contact"]
    assert (contact is not None) is visible, (
        f"{identity}: contact visibility expected {visible}, got {contact!r}")
