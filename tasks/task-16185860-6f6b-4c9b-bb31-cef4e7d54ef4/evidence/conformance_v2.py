"""T18 v2 interfaces conformance 自检：冻结契约声明 vs 8124 活体面（in-proc）零 findings。"""
import json
import os
import sys
from pathlib import Path

PLATFORM = os.environ["SIGNET_PLATFORM_REPO"]
sys.path.insert(0, PLATFORM)

from aidev import authn  # noqa: E402
from aidev.conformance import check_contract, configure_probes  # noqa: E402
from aidev.web.app import create_app  # noqa: E402

SPEC_DIR = Path(os.environ["T18_SPEC_DIR"])  # 可弃置仓中 v2 冻结 spec 目录
REPO = os.environ["SIGNET_STATE_REPO"]
TASK = "task-16185860-6f6b-4c9b-bb31-cef4e7d54ef4"


def main():
    contract = json.loads((SPEC_DIR / "contract.json").read_text(encoding="utf-8"))
    interfaces = contract["interfaces"]
    probe_session = authn.create_session("conformance-probe")
    sigt = authn.mint_sigt(TASK, "conformance-probe", str(Path(REPO).resolve()))
    app = create_app(str(Path(REPO).resolve()))
    configure_probes(user_token=probe_session, sigt=sigt, session_cookie=probe_session, task_id=TASK)
    try:
        findings = check_contract(interfaces, app, REPO)
    finally:
        configure_probes()
    print(json.dumps({"ok": not findings, "findings": findings}, ensure_ascii=False, indent=1))
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())
