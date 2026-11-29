"""24-cell expected matrix: 8 entry points x 3 identities.

The expected values come from boundary_matrix.yaml; the implementation under
test is app/boundary.py, written independently. A wrong rule turns a test red.
Fail-closed: zero rows / duplicates / missing cells / collected-id mismatch all
fail the suite.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.boundary import decide  # noqa: E402

MATRIX = yaml.safe_load((ROOT / "boundary_matrix.yaml").read_text(encoding="utf-8"))
ROWS = MATRIX["rows"]
IDS = [f"{r['entry']}|{r['identity']}" for r in ROWS]


def test_matrix_is_complete_and_unique():
    """Fail-closed structural gate — must run before relying on the cases."""
    assert ROWS, "matrix must not be empty"
    assert len(ROWS) == MATRIX["meta"]["expected_cells"] == 24
    assert len(IDS) == len(set(IDS)), "duplicate (entry,identity) cell"
    entries = {r["entry"] for r in ROWS}
    identities = {r["identity"] for r in ROWS}
    assert entries == set(MATRIX["pages"]) - {"auth", "denied"}
    assert identities == set(MATRIX["meta"]["identities"])
    assert len(entries) == 8 and len(identities) == 3
    outcomes = {r["outcome"] for r in ROWS}
    assert outcomes <= {"visible", "auth_redirect", "denied"}
    assert outcomes == {"visible", "auth_redirect", "denied"}, "all three outcomes must appear"


@pytest.mark.parametrize("row", ROWS, ids=IDS)
def test_access_boundary_cell(row):
    """One parametrised case per matrix cell; assertion names the cell."""
    got = decide(row["entry"], row["identity"])
    cell = f"{row['entry']}|{row['identity']}"
    assert got["outcome"] == row["outcome"], (
        f"cell {cell}: outcome expected {row['outcome']}, got {got['outcome']}")
    assert got["path"] == row["expect_path"], (
        f"cell {cell}: path expected {row['expect_path']}, got {got['path']}")
    assert got["api_status"] == row["api_status"], (
        f"cell {cell}: api_status expected {row['api_status']}, got {got['api_status']}")
    assert got["contact_visible"] is row["contact_visible"], (
        f"cell {cell}: contact_visible expected {row['contact_visible']}, got {got['contact_visible']}")


def test_parametrisation_collects_all_24_cells(request):
    """Reverse check: what pytest actually collected must equal the matrix ids."""
    node = request.node
    collected = {
        n.name.split("[", 1)[1].rstrip("]")
        for n in node.session.items
        if n.name.startswith("test_access_boundary_cell[")
    }
    assert collected == set(IDS), (
        f"collected cells {len(collected)} != matrix cells {len(IDS)}")
    assert len(collected) == 24


def test_differential_not_all_deny_or_all_allow():
    """Guard against a trivial 'deny everything' or 'allow everything' engine."""
    assert decide("home", "guest")["outcome"] == "visible"
    assert decide("member_event_detail", "guest")["outcome"] == "auth_redirect"
    assert decide("member_event_detail", "verified")["outcome"] == "visible"
    assert decide("member_directory", "unverified")["outcome"] == "denied"


def test_unverified_cannot_see_publisher_contact():
    """Order assertion: an unverified member must not see demand publisher contact."""
    assert decide("demand_detail", "unverified")["contact_visible"] is False
    assert decide("demand_detail", "guest")["contact_visible"] is False
    assert decide("demand_detail", "verified")["contact_visible"] is True


def test_unknown_inputs_fail_closed():
    assert decide("__unknown__", "guest")["api_status"] == 403
    assert decide("home", "__unknown__")["outcome"] == "denied"


def test_prerequisite_data_seeded():
    """Order prerequisite: one public event, one member-only event, one demand."""
    import yaml as _y
    d = _y.safe_load((ROOT / "boundary_data.yaml").read_text(encoding="utf-8"))
    assert set(d) == {"public_event", "member_event", "demand"}
    assert d["public_event"]["visibility"] == "public"
    assert d["member_event"]["visibility"] == "members"
    assert d["demand"]["publisher_contact_visible_to"] == ["verified"]


def test_every_restricted_entry_has_all_three_identities():
    """Traversal completeness: each restricted entry tested under 3 identities."""
    for entry in ("member_event_detail", "member_directory", "concierge_chat"):
        ids = {r["identity"] for r in ROWS if r["entry"] == entry}
        assert ids == {"guest", "unverified", "verified"}, entry
