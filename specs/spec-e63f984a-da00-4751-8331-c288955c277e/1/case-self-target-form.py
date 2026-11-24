"""case-self-target-form：AC-15 冻结用例资产路径去耦合自指闭环（must-not，现行即绿）。

结构探针（本任务自身冻结件按目标形态编写的机器证明，T16 AC-06 同范式）：
  1. 本任务 spec 目录（__file__ 所在，冻结后=specs/{spec_id}/{v}/）内每个 .py 资产不得含
     字面量 sys.path 注入（第二参为引号字面量的形态；env/变量派生允许）；
  2. 不得含平台仓目录名字面量（迭代目录名正则探测）；
  3. 注入链路自身可运行：子进程仅凭净室 env（SIGNET_PLATFORM_REPO 取自服务端进程环境）
     即可经 env 路径 import aidev。
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

SPEC_DIR = Path(__file__).resolve().parent

LITERAL_SYS_PATH = re.compile(r"sys\.path\.insert\(\s*0\s*,\s*r?[\"']")
REPO_DIRNAME = re.compile(r"iteration-\d+")
PROBE_SNIPPET = (
    "import os,sys;"
    "root=os.environ['SIGNET_PLATFORM_REPO'];"
    "sys.path.insert(0,root);"
    "import aidev;"
    "print(os.path.isfile(os.path.join(root,'aidev','__init__.py')))"
)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []

    # 注入证明：子进程在净室 env 下经 env 定位平台仓并 import aidev
    platform = os.environ.get("SIGNET_PLATFORM_REPO")
    if not platform:
        failures.append("净室应注入 SIGNET_PLATFORM_REPO")
    else:
        clean_env = {key: os.environ[key] for key in (
            "PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
            "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP", "PYTHONUTF8", "SIGNET_PLATFORM_REPO")
            if key in os.environ}
        result = subprocess.run(
            [sys.executable, "-c", PROBE_SNIPPET],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
            env=clean_env, timeout=60,
        )
        if not bool(result.returncode == 0 and (result.stdout or "").strip() == "True"):
            failures.append(
                f"净室 import 探针失败: rc={result.returncode} stdout={result.stdout[-200:]} "
                f"stderr={result.stderr[-200:]}")

    # 结构探针：spec 目录 .py 资产零硬编码
    py_assets = sorted(SPEC_DIR.glob("*.py"))
    if not py_assets:
        failures.append("未找到任何 .py 资产（探针空转）")
    for asset in py_assets:
        text = asset.read_text(encoding="utf-8")
        hits = LITERAL_SYS_PATH.findall(text) + REPO_DIRNAME.findall(text)
        if bool(hits):
            failures.append(f"{asset.name}: 命中硬编码锚 {hits[:3]}")

    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False))
        return 1
    print(json.dumps({"ok": True}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
