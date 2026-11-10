import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, create_user, fresh_home, cli_login, repo_root, request, unique


def main():
    checker = Checker()
    try:
        status, _, body = request("GET", "/api/health")
        checker.expect(status == 200, "health stays public (200)", status)
        status, _, _ = request("GET", "/api/project")
        checker.expect(status == 401, "read guard not regressed", status)
        alias = unique("t6rg")
        create_user(alias)
        token = cli_login(alias, fresh_home())
        status, _, _ = request("POST", "/api/login", body={"user": alias, "password": "wrong"})
        checker.expect(status == 401, "login rejects wrong password", status)

        status, _, data = request("POST", "/api/tasks", bearer=token, body={
            "workspace": "ws-" + unique("t6pkg"),
            "title": "t6 package still works probe",
            "requirement": "t6-fixture",
            "owner": "nfsnyy",
        })
        checker.expect(status == 200 and (data or {}).get("ok"), "task creation intact", status)
    except RuntimeError as error:
        checker.expect(False, str(error))

    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("SIGNET_BASE_URL", None)
    summary = ""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "unittest", "tests.test_skill", "tests.test_project"],
            cwd=repo_root(),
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
