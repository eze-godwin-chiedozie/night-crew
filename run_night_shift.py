#!/usr/bin/env python3
"""Run the Night Crew. For the qualifying 6-hour run use --hours 6;
it loops the queue with pauses and logs timestamps the whole way."""
import argparse, json, os, time
from night_crew.crew import Crew

SAMPLE = [
    {"id": 1, "title": "Crash on export", "body": "App throws exception, critical for production"},
    {"id": 2, "title": "README typo", "body": "Docs example is wrong"},
    {"id": 3, "title": "Add dark mode", "body": "Feature request, support themes"},
    {"id": 4, "title": "How do I reset?", "body": "Question about help"},
    {"id": 5, "title": "Security: token in logs", "body": "Urgent bug, data loss risk"},
]

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--hours", type=float, default=0, help="keep running this long (qualifying run: 6)")
    ap.add_argument("--issues", help="JSON file of issues; default sample queue")
    args = ap.parse_args()
    here = os.path.dirname(os.path.abspath(__file__))
    issues = json.load(open(args.issues)) if args.issues else SAMPLE
    crew = Crew(here)
    crew.run(issues)
    deadline = time.time() + args.hours * 3600
    while time.time() < deadline:  # unattended watch: re-check queue, resume-safe
        time.sleep(min(300, max(1, deadline - time.time())))
        crew.run(issues)
    report = crew.morning_report()
    open(os.path.join(here, "runs", "morning-report.md"), "w").write(report)
    print(report)
