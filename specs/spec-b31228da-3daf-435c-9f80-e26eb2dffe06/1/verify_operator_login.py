import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, cli_login, create_user, fresh_home, run_cli, unique, PASSWORD


def main():
    checker = Checker()
    home = fresh_home()
    try:
        alias = unique("t2ops")
        create_user(alias)
        token = cli_login(alias, home)
        checker.expect(bool(token), "login returns a token", None)

        client_file = Path(home) / ".signet" / "client.json"
        checker.expect(client_file.is_file(), "client.json written under ~/.signet", str(client_file))
        document = json.loads(client_file.read_text(encoding="utf-8"))
        checker.expect(bool(document.get("token")), "client.json carries token", sorted(document.keys()))

        result = run_cli(
            "aidev-operator.py",
            ["init-task", "--repo", "unused", "--workspace", unique("ws-ol"),
             "--title", "t2 operator login probe", "--requirement", "t2-auth-fixture",
             "--owner", "nfsnyy", "--actor", "whoever"],
            env_extra={"USERPROFILE": str(home)},
        )
        checker.expect(result.returncode == 0, "operator verb works after login", (result.stdout or result.stderr or "")[-200:])
        if result.returncode == 0:
            response = json.loads(result.stdout)
            checker.expect(bool(response.get("ok")), "init-task ok", response)
            checker.expect(bool(response.get("result", {}).get("task_id")), "init-task returns task_id", response)
    except (RuntimeError, json.JSONDecodeError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
