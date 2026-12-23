import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))
from triage import mock_classify, run, score, validate, write_outputs

TICKETS = json.loads((Path(__file__).parent.parent / "data/tickets.json").read_text())

def test_all_rows_kept_and_scored():
    rows = run(TICKETS, mock_classify)
    assert len(rows) == 12
    ok, n = score(rows); assert ok >= 10, f"exact {ok}/{n}"

def test_fake_urgent_downgraded():
    t = TICKETS[3]  # URGENT avatar color
    row, _ = validate(t, {"category": "feature-request", "urgency": "critical", "missing": [], "action": "x"})
    assert row["urgency"] == "low" and "fake-urgent" in row["gate_notes"]

def test_missing_fields_needs_human():
    rows = {r["id"]: r for r in run(TICKETS, mock_classify)}
    assert rows["T-001"]["needs_human"] and rows["T-011"]["needs_human"]
    assert not rows["T-002"]["needs_human"] and rows["T-002"]["urgency"] == "critical"

def test_classifier_failure_kept_flagged():
    rows = run(TICKETS[:1], lambda t: (_ for _ in ()).throw(RuntimeError("boom")))
    assert rows[0]["needs_human"] and "failed" in rows[0]["action"]

def test_bad_schema_flagged():
    row, errors = validate(TICKETS[0], {"category": "???", "urgency": "???", "missing": "no", "action": ""})
    assert errors and row["needs_human"]

def test_outputs_written(tmp_path):
    write_outputs(run(TICKETS, mock_classify), tmp_path)
    assert (tmp_path / "triage.xlsx").stat().st_size > 0
    assert "Needs-human" in (tmp_path / "report.md").read_text()
