"""S3-MINI / S2-IAM interface stub for the restricted-API tests.

Interface stub only (the order allows stubs/mocks for the S2-IAM dependency).
Real status codes are returned over HTTP by FastAPI TestClient — not faked by
mockWxMethod-style response injection. No real data; no overseas SDK.
"""
from __future__ import annotations

from fastapi import FastAPI, Header, HTTPException

from .boundary import decide

# Fictional members; no real person or enterprise.
FICTIONAL_MEMBERS = [
    {"id": "m-0001", "display_name": "Member A (fictional)"},
    {"id": "m-0002", "display_name": "Member B (fictional)"},
]


def build_app() -> FastAPI:
    app = FastAPI(title="restricted-api-stub")

    @app.get("/api/mini/members")
    def members(x_identity: str | None = Header(default=None)):
        identity = x_identity or "guest"
        d = decide("member_directory", identity)
        if d["api_status"] in (401, 403):
            # Restricted call returns a real error status, never an empty 200 list.
            raise HTTPException(
                status_code=d["api_status"],
                detail={"error": "permission_denied", "outcome": d["outcome"]},
            )
        return {"items": FICTIONAL_MEMBERS, "count": len(FICTIONAL_MEMBERS)}

    @app.get("/api/mini/events/public")
    def public_events(x_identity: str | None = Header(default=None)):
        # Public endpoint stays 200 for all identities (differential control).
        return {"items": [{"id": "e-pub-1", "title": "Public event (fictional)"}]}

    @app.get("/api/mini/demands/{demand_id}")
    def demand_detail(demand_id: str, x_identity: str | None = Header(default=None)):
        identity = x_identity or "guest"
        d = decide("demand_detail", identity)
        body = {"id": demand_id, "title": "Demand (fictional)"}
        if d["contact_visible"]:
            body["publisher_contact"] = "contact-fictional@example.invalid"
        else:
            body["publisher_contact"] = None
        return body

    return app
