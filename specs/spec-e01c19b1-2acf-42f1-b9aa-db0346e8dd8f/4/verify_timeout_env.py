import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t6_common import Checker, repo_root

SNIPPET = (
    "import sys; sys.path.insert(0, {root!r});"
    "import signet_client as sc;"
    "print(getattr(sc, 'REQUEST_TIMEOUT', 'MISSING'))"
)


def resolved_timeout(env_value):
    env = dict(os.environ)
    env.pop("SIGNET_REQUEST_TIMEOUT", None)
    if env_value is not None:
        env["SIGNET_REQUEST_TIMEOUT"] = env_value
    result = subprocess.run(
        [sys.executable, "-c", SNIPPET.format(root=str(repo_root()))],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        timeout=30, env=env, cwd=repo_root(),
    )
    if result.returncode != 0:
        raise RuntimeError("import signet_client failed: " + (result.stderr or "")[-300:])
    return (result.stdout or "").strip()


def main():
    checker = Checker()
    default_value = resolved_timeout(None)
    checker.expect(default_value == "60", "default REQUEST_TIMEOUT should be 60", default_value)
    custom_value = resolved_timeout("7")
    checker.expect(custom_value == "7", "SIGNET_REQUEST_TIMEOUT=7 should take effect", custom_value)
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
