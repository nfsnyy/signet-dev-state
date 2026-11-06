import json
import os
import subprocess
import sys
from pathlib import Path


def main():
    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("SIGNET_BASE_URL", None)
    try:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "tests.test_skill", "tests.test_project"],
            cwd=repo,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=50,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        print(json.dumps({"ok": False, "reason": "smoke tests timed out after 50s"}, ensure_ascii=True))
        return 1
    tail = "\n".join(((result.stdout or "") + (result.stderr or "")).splitlines()[-3:])
    if result.returncode == 0:
        print(json.dumps({"ok": True, "summary": tail}, ensure_ascii=True))
        return 0
    print(json.dumps({
        "ok": False,
        "reason": "smoke tests failed",
        "stdout_tail": tail,
        "stderr_tail": (result.stderr or "")[-500:],
    }, ensure_ascii=True))
    return 1


if __name__ == "__main__":
    sys.exit(main())
