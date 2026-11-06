import json
import os
import re
import subprocess
import sys
from pathlib import Path

BASELINE = {
    "agent": ["block", "claim", "collab-answer", "collab-send", "enhancement", "log", "status", "submit"],
    "operator": [
        "adjudicate", "close", "freeze", "inbox", "init-repository", "init-task",
        "log", "refreeze", "reject", "sync", "verify", "void", "veto",
    ],
}
CHOICES = re.compile(r"\{([^{}]+)\}")


def cli_verbs(cli):
    result = subprocess.run(
        [sys.executable, str(cli), "--help"],
        env=dict(os.environ),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=False,
    )
    if result.returncode != 0:
        raise RuntimeError(f"--help exited {result.returncode}: {(result.stderr or '')[-200:]}")
    verbs = set()
    for match in CHOICES.findall(result.stdout):
        for item in match.split(","):
            item = item.strip()
            if item and re.fullmatch(r"[a-z0-9-]+", item):
                verbs.add(item)
    return verbs


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    problems = []
    for role, baseline in BASELINE.items():
        cli = repo / f"aidev-{role}.py"
        if not cli.is_file():
            problems.append(f"missing CLI: {cli.name}")
            continue
        try:
            actual = cli_verbs(cli)
        except RuntimeError as error:
            problems.append(f"{cli.name}: {error}")
            continue
        missing = sorted(set(baseline) - actual)
        if missing:
            problems.append({"cli": cli.name, "missing_verbs": missing})
    if problems:
        print(json.dumps({"ok": False, "problems": problems}, ensure_ascii=True))
        return 1
    print(json.dumps({"ok": True, "baseline_verbs": sum(len(v) for v in BASELINE.values())}, ensure_ascii=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
