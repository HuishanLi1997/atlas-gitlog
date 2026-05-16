#!/usr/bin/env python3
"""
Atlas Git 提交记录可视化数据生成脚本
- 解析 git log
- 生成 commits.json 供前端展示
"""

import os
import re
import json
import subprocess

REPO_DIR = "/var/www/atlas-ai.top"
OUTPUT = "/var/www/atlas-ai.top/gitlog/data/commits.json"


def get_commits():
    os.chdir(REPO_DIR)
    log = subprocess.check_output(
        ["git", "log", "--reverse", "--pretty=format:%H|%h|%ai|%an|%s"],
        encoding="utf-8",
    )
    commits = []
    for line in log.strip().split("\n"):
        parts = line.split("|")
        if len(parts) < 5:
            continue
        hash_full, hash_short, date, author, msg = parts

        # changed files
        files_out = subprocess.check_output(
            ["git", "diff-tree", "--no-commit-id", "--name-only", "-r", hash_full],
            encoding="utf-8",
        ).strip()
        files = [f for f in files_out.split("\n") if f]

        # stats
        stat_out = subprocess.check_output(
            ["git", "show", "--stat", "--format=", hash_full],
            encoding="utf-8",
        ).strip()
        last_line = stat_out.split("\n")[-1] if stat_out else ""
        m = re.search(
            r"(\d+)\s+file[s]? changed(?:,\s+(\d+)\s+insertion[s]?\(\+\))?(?:,\s+(\d+)\s+deletion[s]?\(-\))?",
            last_line,
        )
        files_changed = int(m.group(1)) if m else len(files)
        insertions = int(m.group(2)) if m and m.group(2) else 0
        deletions = int(m.group(3)) if m and m.group(3) else 0

        # commit type
        msg_lower = msg.lower()
        if msg_lower.startswith("feat:"):
            ctype = "feat"
        elif msg_lower.startswith("fix:"):
            ctype = "fix"
        elif msg_lower.startswith("docs:"):
            ctype = "docs"
        elif msg_lower.startswith("test:"):
            ctype = "test"
        elif msg_lower.startswith("init:"):
            ctype = "init"
        elif msg_lower.startswith("refactor:"):
            ctype = "refactor"
        elif msg_lower.startswith("style:"):
            ctype = "style"
        elif msg_lower.startswith("chore:"):
            ctype = "chore"
        else:
            ctype = "other"

        commits.append(
            {
                "hash": hash_full,
                "hash_short": hash_short,
                "date": date,
                "author": author,
                "message": msg,
                "type": ctype,
                "files": files,
                "files_changed": files_changed,
                "insertions": insertions,
                "deletions": deletions,
            }
        )
    return commits


def main():
    commits = get_commits()
    total_insertions = sum(c["insertions"] for c in commits)
    total_deletions = sum(c["deletions"] for c in commits)

    report = {
        "generated_at": subprocess.check_output(["date", "-Iseconds"], encoding="utf-8").strip(),
        "total_commits": len(commits),
        "total_insertions": total_insertions,
        "total_deletions": total_deletions,
        "commits": commits,
    }

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)

    print(f"Generated {OUTPUT} with {len(commits)} commits")


if __name__ == "__main__":
    main()
