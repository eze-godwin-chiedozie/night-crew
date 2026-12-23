"""Night Crew: crash-safe issue triage desk (prototype core for Omega wrapper).

Two agents hand work to each other:
  Triager  -> labels each issue (bug / feature / docs / question) + priority
  Checker  -> verifies every label has a reason, flags anything unsafe to auto-touch
Progress is checkpointed to disk after every issue, so a killed process
resumes from the last saved step and never redoes finished work.
"""
import json, os, re, time
from datetime import datetime, timezone

RULES = [
    ("bug", r"\b(bug|crash|error|broken|fails?|exception|regression)\b"),
    ("docs", r"\b(docs?|readme|typo|documentation|example)\b"),
    ("feature", r"\b(feature|request|add|support|wish|enhancement)\b"),
    ("question", r"\b(how|why|help|question|\?)\b"),
]
URGENT = re.compile(r"\b(critical|security|data loss|production down|urgent)\b", re.I)

def triage(issue):
    text = f"{issue.get('title','')} {issue.get('body','')}".lower()
    label, reason = "question", "no rule matched, needs a human look"
    for name, pat in RULES:
        m = re.search(pat, text)
        if m:
            label, reason = name, f"matched '{m.group(0)}'"
            break
    priority = "high" if URGENT.search(text) else ("medium" if label == "bug" else "low")
    return {"id": issue["id"], "title": issue.get("title", ""), "label": label,
            "priority": priority, "reason": reason, "agent": "triager"}

def check(result):
    ok = bool(result["reason"]) and result["label"] in {"bug", "feature", "docs", "question"}
    result = dict(result)
    result["checked_by"] = "checker"
    result["safe_to_label"] = ok
    if result["priority"] == "high":
        result["note"] = "high priority: label only, human approves any fix"
    return result

class Crew:
    def __init__(self, workdir):
        self.workdir = workdir
        os.makedirs(os.path.join(workdir, "runs"), exist_ok=True)
        self.state_path = os.path.join(workdir, "runs", "checkpoint.json")
        self.log_path = os.path.join(workdir, "runs", "night-shift.log")

    def _log(self, msg):
        line = f"{datetime.now(timezone.utc).isoformat()} {msg}"
        with open(self.log_path, "a") as f:
            f.write(line + "\n")
        return line

    def _load(self):
        if os.path.exists(self.state_path):
            with open(self.state_path) as f:
                return json.load(f)
        return {"done": {}, "started_at": datetime.now(timezone.utc).isoformat()}

    def _save(self, state):
        tmp = self.state_path + ".tmp"
        with open(tmp, "w") as f:
            json.dump(state, f, indent=2)
        os.replace(tmp, self.state_path)  # atomic: crash mid-write keeps last good state

    def run(self, issues, pause_s=0):
        state = self._load()
        resumed = len(state["done"])
        self._log(f"crew start: {len(issues)} issues, {resumed} already done (resume)")
        for issue in issues:
            if str(issue["id"]) in state["done"]:
                continue  # pull-the-plug: finished work is never repeated
            result = check(triage(issue))
            state["done"][str(issue["id"])] = result
            self._save(state)
            self._log(f"triager+checker issue #{issue['id']}: {result['label']}/{result['priority']} ({result['reason']})")
            if pause_s:
                time.sleep(pause_s)
        self._log(f"crew finish: {len(state['done'])} issues triaged")
        return state

    def morning_report(self):
        state = self._load()
        rows = list(state["done"].values())
        by_label = {}
        for r in rows:
            by_label[r["label"]] = by_label.get(r["label"], 0) + 1
        high = [r for r in rows if r["priority"] == "high"]
        lines = ["# Morning report", "",
                 f"Triaged {len(rows)} issues overnight: " +
                 ", ".join(f"{k} {v}" for k, v in sorted(by_label.items())) + ".",
                 f"Needs your eyes first: {len(high)} high-priority item(s)."]
        for r in high:
            lines.append(f"- #{r['id']} {r['title']} ({r['reason']})")
        lines += ["", "Nothing was merged or closed automatically. Labels only, you approve fixes."]
        return "\n".join(lines) + "\n"
