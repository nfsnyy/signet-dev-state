import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, request


def main():
    checker = Checker()
    try:
        status, _, body = request("GET", "/api/health")
        checker.expect(status == 200, "health stays public (200)", status)
        if isinstance(body, dict):
            checker.expect(body.get("status") == "ok", "health body still ok", body)
    except RuntimeError as error:
        checker.expect(False, str(error))

    repo = Path(os.environ["SIGNET_PLATFORM_REPO"])
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("SIGNET_BASE_URL", None)
    summary = ""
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
        summary = "\n".join(((result.stdout or "") + (result.stderr or "")).splitlines()[-3:])
        checker.expect(result.returncode == 0, "smoke subset must stay green", summary)
    except subprocess.TimeoutExpired:
        checker.expect(False, "smoke subset timed out after 50s", None)
    return checker.emit(summary=summary)


if __name__ == "__main__":
    sys.exit(main())
