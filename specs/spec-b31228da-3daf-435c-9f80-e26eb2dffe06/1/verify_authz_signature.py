import base64
import hashlib
import hmac
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from t2_common import Checker, request


def sign(payload, secret):
    body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
    signature = hmac.new(secret, b64.encode("ascii"), hashlib.sha256).hexdigest()[:32]
    return f"sigt-{b64}-{signature}"


def main():
    checker = Checker()
    try:
        secret_file = Path.home() / ".signet" / "server-secret"
        secret = secret_file.read_bytes()
        payload = {"v": 1, "task": "task-probe", "actor": "t2sig", "repo": "signet-probe"}

        good = sign(payload, secret)
        forged = sign(payload, b"attacker-controlled-secret-key-0000")
        body = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        b64 = base64.urlsafe_b64encode(body).decode("ascii").rstrip("=")
        good_signature = good.rsplit("-", 1)[1]
        tampered = f"sigt-{b64}-{good_signature[:-4]}dead"
        garbage = "sigt-not-base64-not-signed"

        cases = [
            ("forged signature", forged),
            ("tampered signature tail", tampered),
            ("malformed token", garbage),
        ]
        failures = []
        for label, token in cases:
            status, _, _ = request("GET", "/api/tasks/task-probe/status", sigt=token)
            if status != 401:
                failures.append({"case": label, "status": status})
        checker.expect(not failures, "forged/tampered/malformed sigt must be 401", failures)
    except (RuntimeError, OSError) as error:
        checker.expect(False, str(error))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
