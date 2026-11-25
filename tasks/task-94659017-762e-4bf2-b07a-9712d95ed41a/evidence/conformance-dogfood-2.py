"""T23 conformance dogfood：以冻结 contract.json 的 interfaces（EP-01~EP-07）对
in-proc 活体面跑 check_contract，验证写端点探测扩展后逐项 diff 零 findings，
且探测零残留（状态仓 HEAD 不变、探测账号事后清理）。

运行：SIGNET_PLATFORM_REPO=<平台仓> python conformance-dogfood.py
"""

import json
import os
import sys
import tempfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-confdog-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

_CONTRACT_DIR = Path(__file__).resolve().parent.parent / "contract"
sys.path.insert(0, str(_CONTRACT_DIR))
from case_t23_common import git, load_aidev, make_bound_repo, make_ready_task  # noqa: E402


def main():
    aidev = load_aidev()
    from aidev import authn
    from aidev.conformance import check_contract, configure_probes
    from aidev.web.app import create_app

    temporary = tempfile.TemporaryDirectory(prefix="t23-confdog-")
    bound = make_bound_repo(Path(temporary.name))
    task_id = make_ready_task(bound, aidev)
    interfaces = json.loads((_CONTRACT_DIR / "contract.json").read_text(encoding="utf-8"))["interfaces"]

    probe_session = authn.create_session("conformance-probe")
    sigt = authn.mint_sigt(task_id, "conformance-probe", str(bound))
    app = create_app(str(Path(bound).resolve()))
    configure_probes(user_token=probe_session, sigt=sigt, session_cookie=probe_session, task_id=task_id)
    head_before = git(bound, "rev-parse", "HEAD").stdout.strip()
    try:
        findings = check_contract(interfaces, app, str(bound))
    finally:
        configure_probes()
    head_after = git(bound, "rev-parse", "HEAD").stdout.strip()
    leftover = [alias for alias in authn.load_users() if alias.startswith("conf-probe-")]
    result = {
        "ok": not findings and head_before == head_after and not leftover,
        "findings": findings,
        "head_unchanged": head_before == head_after,
        "probe_account_leftover": leftover,
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    temporary.cleanup()
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
