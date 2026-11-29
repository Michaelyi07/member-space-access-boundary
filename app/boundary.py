"""Access-boundary decision engine (the implementation under test).

Written independently from boundary_matrix.yaml: rules are expressed as code,
not read from the expected-output file. The parametrised suite compares this
engine to the YAML rows, so a wrong rule produces a red test.

Fictional mini-program; no real client, person or enterprise data.
"""
from __future__ import annotations

PUBLIC_ENTRIES = {
    "home", "event_list", "public_event_detail", "demand_square", "demand_detail",
}
RESTRICTED_ENTRIES = {"member_event_detail", "member_directory", "concierge_chat"}
IDENTITIES = {"guest", "unverified", "verified"}
OUTCOMES = {"visible", "auth_redirect", "denied"}

PAGES = {
    "home": "pages/home/index",
    "event_list": "pages/event/list",
    "public_event_detail": "pages/event/detail",
    "member_event_detail": "pages/event/member-detail",
    "demand_square": "pages/demand/square",
    "demand_detail": "pages/demand/detail",
    "member_directory": "pages/member/directory",
    "concierge_chat": "pages/concierge/chat",
    "auth": "pages/auth/index",
    "denied": "pages/denied/index",
}


def decide(entry: str, identity: str) -> dict:
    """Return the observable boundary decision for one (entry, identity) cell.

    Unknown entry/identity fail closed: denied + 403 + no contact visibility.
    """
    if entry not in PAGES or identity not in IDENTITIES:
        return {
            "outcome": "denied", "path": PAGES["denied"],
            "api_status": 403, "contact_visible": False,
        }

    # Public entries are visible to everyone. Only the demand detail publishes
    # the requester's contact, and only to a verified member.
    if entry in PUBLIC_ENTRIES:
        return {
            "outcome": "visible", "path": PAGES[entry],
            "api_status": 200,
            "contact_visible": (entry == "demand_detail" and identity == "verified"),
        }

    # Restricted entries.
    if identity == "verified":
        return {
            "outcome": "visible", "path": PAGES[entry],
            "api_status": 200, "contact_visible": False,
        }
    if identity == "guest":
        # Not logged in -> go to auth, original entry carried in query.
        return {
            "outcome": "auth_redirect", "path": PAGES["auth"],
            "api_status": 401, "contact_visible": False,
        }
    # unverified member: logged in but not authenticated.
    if entry == "member_directory":
        # Member directory is a hard deny for unverified (no auth-page detour).
        return {
            "outcome": "denied", "path": PAGES["denied"],
            "api_status": 403, "contact_visible": False,
        }
    # Other restricted entries -> prompt to complete authentication.
    return {
        "outcome": "auth_redirect", "path": PAGES["auth"],
        "api_status": 403, "contact_visible": False,
    }


def auth_return(entry: str, original_query: dict | None = None,
                authenticated: bool = False, auth_query: dict | None = None) -> dict:
    """Decision for the post-authentication return.

    Fail-closed: no return unless authentication actually succeeded AND the auth
    page's redirect query points back to this same entry. The returned query is
    taken from the auth page's redirect parameter (not from a caller-supplied
    copy), so a tampered/missing redirect cannot silently produce a return.
    """
    original_query = original_query or {}
    auth_query = auth_query or {}
    if (not authenticated or entry not in PAGES
            or entry in {"auth", "denied"}):
        return {"path": PAGES["denied"], "query": {}, "returned": False}
    redirect = auth_query.get("redirect")
    expected = PAGES[entry]
    if redirect != expected:
        return {"path": PAGES["denied"], "query": {}, "returned": False}
    # Query preserved comes ONLY from the auth redirect's carried business
    # params. Never fall back to the caller's copy: that would let a caller
    # inject a different entry_id after authentication.
    carried = {k: v for k, v in auth_query.items()
               if k not in ("redirect", "from_auth")}
    return {
        "path": expected,
        "query": dict(carried),
        "returned": True,
    }
