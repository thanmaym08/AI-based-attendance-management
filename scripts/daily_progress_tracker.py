#!/usr/bin/env python3
"""
Automated Daily Task & GitHub Progress Tracker
==============================================
Compares the date-based schedule in config/daily_schedule.yaml against
actual GitHub commits across all branches (main, develop, feature/*).

Usage:
  python scripts/daily_progress_tracker.py [--fetch] [--date YYYY-MM-DD]
"""

import argparse
import os
import subprocess
import sys
from datetime import datetime
import yaml

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCHEDULE_PATH = os.path.join(REPO_ROOT, "config", "daily_schedule.yaml")


def run_git(args):
    res = subprocess.run(
        ["git"] + args, cwd=REPO_ROOT, capture_output=True, text=True, check=False
    )
    return res.stdout.strip() if res.returncode == 0 else ""


def get_folder_activity(folder):
    """Return commit count and latest commit info touching a role's folder across all branches."""
    out = run_git([
        "log", "--all", "--format=%h|%an|%ad|%s", "--date=short", "-n", "5", "--", folder
    ])
    if not out:
        return {"count": 0, "latest": None, "commits": []}

    commits = []
    for line in out.splitlines():
        parts = line.split("|", 3)
        if len(parts) == 4:
            commits.append({
                "sha": parts[0],
                "author": parts[1],
                "date": parts[2],
                "subject": parts[3],
            })
    return {
        "count": len(commits),
        "latest": commits[0] if commits else None,
        "commits": commits,
    }


def main():
    parser = argparse.ArgumentParser(description="Track daily tasks vs GitHub progress")
    parser.add_argument("--fetch", action="store_true", help="Fetch latest remote branches first")
    parser.add_argument("--date", help="Target date YYYY-MM-DD (defaults to today)")
    args = parser.parse_args()

    if args.fetch:
        print("🔄 Fetching latest commits from GitHub...")
        subprocess.run(["git", "fetch", "--all", "--prune"], cwd=REPO_ROOT, check=False)

    with open(SCHEDULE_PATH, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)

    target_date = args.date or datetime.now().strftime("%Y-%m-%d")
    roles = data["roles"]
    schedule = data["schedule"]

    # Find current/next scheduled entry for target_date
    active_entry = None
    for entry in schedule:
        if entry["date"] <= target_date:
            active_entry = entry
    if active_entry is None:
        active_entry = schedule[0]

    next_entry = None
    for entry in schedule:
        if entry["date"] > target_date:
            next_entry = entry
            break

    print("=" * 80)
    print(f"📅 CONTINEO DAILY PROGRESS & GITHUB MONITOR ({target_date})")
    print(f"📌 Current Milestone: {active_entry['date']} — {active_entry['phase']}")
    if next_entry:
        print(f"⏭️  Next Milestone:    {next_entry['date']} — {next_entry['phase']}")
    print("=" * 80)

    for role_key, role_meta in roles.items():
        folder = role_meta["folder"]
        activity = get_folder_activity(folder)
        task_text = active_entry["tasks"].get(role_key, "No task listed")

        print(f"\n👤 {role_meta['title']} | {role_meta['wp']}")
        print(f"   📁 Owned Folder: {folder}  |  🌿 Branch: {role_meta['branch']}")
        print(f"   📝 Expected ({active_entry['date']}): {task_text}")

        if activity["latest"]:
            c = activity["latest"]
            print(f"   ✅ GitHub Activity ({activity['count']} recent): [{c['sha']}] {c['date']} by {c['author']} — {c['subject']}")
        else:
            status_icon = "⏳ Not started yet" if target_date < data["project"]["start_date"] else "🚨 NO COMMITS YET in owned folder!"
            print(f"   {status_icon}")

    print("\n" + "=" * 80)
    print("💡 Tip: Run `python scripts/audit_collaborator_commits.py --fetch` for line-by-line")
    print("   DPDP privacy, licence, and API compatibility checks on new commits.")
    print("=" * 80)


if __name__ == "__main__":
    main()
