"""case-client-no-state-repo：AC-02 must-not——客户端不得依赖 STATE_REPO（现行即绿护栏）。

STATE_REPO 是服务端配置（权威状态仓绑定），远程 agent/operator 客户端不需要它。
探针全集：
  1. 客户端 zip（EP-01 构建体，in-proc distribution.build_client_package）内全部
     .py 成员（双角色入口 + signet_client/ 七件）源码不得出现 SIGNET_STATE_REPO 引用；
  2. zip 内不得含任何状态仓路径形态的配置文件（members 恰为钉名清单 +
     manifest.json + workspaces/ 目录条目，无多余 .json/.env 配置）；
  3. 平台仓工作副本内 aidev-agent.py / aidev-operator.py / signet_client/*.py
     源码同样不得出现 SIGNET_STATE_REPO 引用（zip 与源同源，双轨核对）。
"""

import io
import os
import sys
import tempfile
import time
import zipfile
from pathlib import Path

_PRIVATE_HOME = tempfile.mkdtemp(prefix="t23-nostate-home-")
os.environ["USERPROFILE"] = _PRIVATE_HOME
os.environ["HOME"] = _PRIVATE_HOME
os.environ["HOMEDRIVE"] = "C:"
os.environ["HOMEPATH"] = _PRIVATE_HOME

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t23_common import load_aidev, platform_root, report  # noqa: E402

_FORBIDDEN = "SIGNET_STATE_REPO"


def main():
    started = time.monotonic()
    failures = []
    load_aidev()
    from aidev import distribution

    package = distribution.build_client_package()
    archive = zipfile.ZipFile(io.BytesIO(package["content"]))
    py_members = [name for name in archive.namelist() if name.endswith(".py")]
    if not bool(len(py_members) == 9):
        failures.append(f"zip 内 .py 成员应恰 9 件（双入口 + signet_client 七件），实际 {py_members}")
    for name in py_members:
        text = archive.read(name).decode("utf-8", "replace")
        if _FORBIDDEN in text:
            failures.append(f"zip 成员 {name} 引用 {_FORBIDDEN}（客户端不得依赖 STATE_REPO）")
    extras = [name for name in archive.namelist()
              if not name.endswith(".py") and name not in ("manifest.json", "workspaces/", "signet_client/")]
    if extras:
        failures.append(f"zip 内出现钉名清单外条目（疑似预置配置/材料）: {extras}")

    root = platform_root()
    sources = [root / "aidev-agent.py", root / "aidev-operator.py"]
    sources.extend(sorted((root / "signet_client").glob("*.py")))
    for source in sources:
        if _FORBIDDEN in source.read_text(encoding="utf-8", errors="replace"):
            failures.append(f"平台仓源文件 {source.name} 引用 {_FORBIDDEN}（客户端不得依赖 STATE_REPO）")

    return report(True, failures, started)


if __name__ == "__main__":
    sys.exit(main())
