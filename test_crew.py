import os, tempfile
from night_crew.crew import Crew, triage, check

def test_labels():
    assert triage({"id": 1, "title": "Crash bug", "body": ""})["label"] == "bug"
    assert triage({"id": 2, "title": "README docs", "body": ""})["label"] == "docs"
    assert triage({"id": 3, "title": "Add feature", "body": ""})["priority"] == "low"

def test_urgent_high():
    r = check(triage({"id": 4, "title": "Security critical bug", "body": ""}))
    assert r["priority"] == "high" and r["safe_to_label"] and "human approves" in r["note"]

def test_resume_never_redoes():
    with tempfile.TemporaryDirectory() as d:
        issues = [{"id": i, "title": f"bug {i}", "body": ""} for i in range(5)]
        Crew(d).run(issues[:3])          # simulate crash after 3
        state = Crew(d).run(issues)       # restart: only 2 new
        assert len(state["done"]) == 5
        log = open(os.path.join(d, "runs", "night-shift.log")).read()
        assert "3 already done (resume)" in log
        assert log.count("triager+checker") == 5  # no repeats

def test_morning_report():
    with tempfile.TemporaryDirectory() as d:
        c = Crew(d)
        c.run([{"id": 1, "title": "critical crash", "body": "bug"}])
        rep = c.morning_report()
        assert "Triaged 1" in rep and "Nothing was merged" in rep
