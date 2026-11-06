import base64
import hashlib
import hmac
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, run_cli


def build_token(payload, secret, signature=None):
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
    if signature is None:
        signature = hmac.new(secret, b64.encode("ascii"), hashlib.sha256).hexdigest()[:32]
    return f"sigt-{b64}-{signature}"


def inspect(token):
    result = run_cli("aidev-agent.py", ["handoff-inspect", token])
    return result


def main():
    checker = Checker()
    try:
        secret_file = Path.home() / ".signet" / "server-secret"
        if not secret_file.is_file():
            raise RuntimeError(f"server secret file missing: {secret_file}")
        secret = secret_file.read_bytes()
        if len(secret) < 16:
            raise RuntimeError(f"server secret too short: {len(secret)} bytes")

        payload = {"v": 1, "task": "task-probe", "actor": "t2probe", "repo": "signet-probe"}
        token = build_token(payload, secret)
        result = inspect(token)
        checker.expect(result.returncode == 0, "handoff-inspect valid token exits 0", (result.stdout or result.stderr or "")[-200:])
        if result.returncode == 0:
            response = json.loads(result.stdout)
            result_body = response.get("result") or {}
            checker.expect(result_body.get("valid") is True, "inspect reports valid=true", result_body)
            for key, value in (("task", "task-probe"), ("actor", "t2probe"), ("repo", "signet-probe"), ("v", 1)):
                checker.expect(result_body.get(key) == value, f"inspect field {key}", result_body.get(key))

        evil = dict(payload, task="task-evil")
        b64 = base64.urlsafe_b64encode(
            json.dumps(evil, separators=(",", ":"), sort_keys=True).encode("utf-8")
        ).decode("ascii").rstrip("=")
        original_signature = token.rsplit("-", 1)[1]
        tampered = f"sigt-{b64}-{original_signature}"
        result = inspect(tampered)
        combined = (result.stdout or "") + (result.stderr or "")
        rejected = result.returncode != 0 or '"valid": false' in combined or '"valid":false' in combined
        checker.expect(rejected, "tampered payload rejected by inspect", result.returncode)
    except (RuntimeError, json.JSONDecodeError, OSError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
