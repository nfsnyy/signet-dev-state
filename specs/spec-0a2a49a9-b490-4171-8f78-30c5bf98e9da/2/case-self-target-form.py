"""case-self-target-form：AC-06——冻结用例资产路径去耦合目标形态（自指闭环）。

结构探针：本任务冻结 spec 目录内每个 .py 资产不得含字面量 sys.path 注入
（第二参为引号字面量的形态；env/变量派生允许）且不得含平台仓目录名字面量
（迭代目录名正则探测）；注入证明：用例子进程仅凭净室
allowed_env（SIGNET_PLATFORM_REPO）即可经 env 路径 import aidev。
起草态：本任务尚未冻结 → spec 目录不存在（红=目标，实现任务 verify 时绿）。
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import Checker, state_repo

LITERAL_SYS_PATH = re.compile(r"sys\.path\.insert\(\s*0\s*,\s*r?[\"']")
REPO_DIRNAME = re.compile(r"iteration-\d+")
PROBE_SNIPPET = (
    "import os,sys;"
    "root=os.environ['SIGNET_PLATFORM_REPO'];"
    "sys.path.insert(0,root);"
    "import aidev;"
    "print(os.path.isfile(os.path.join(root,'aidev','__init__.py')))"
)


def find_own_spec_dir():
    root = state_repo() / "specs"
    if not root.is_dir():
        return None
    for contract_file in sorted(root.glob("*/*/contract.json")):
        try:
            contract = __import__("json").loads(contract_file.read_text(encoding="utf-8"))
        except ValueError:
            continue
        case_ids = [case.get("case_id") for case in contract.get("cases", [])]
        if "case-self-target-form" in case_ids:
            return contract_file.parent
    return None


def main():
    checker = Checker()
    checker.expect(bool(os.environ.get("SIGNET_PLATFORM_REPO")), "净室应注入 SIGNET_PLATFORM_REPO",
                   sorted(os.environ.keys()))

    # 注入证明：子进程仅凭 env 定位平台仓并 import aidev
    result = subprocess.run(
        [sys.executable, "-c", PROBE_SNIPPET],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30,
    )
    checker.expect(result.returncode == 0, f"env 注入 import aidev 应成功: {(result.stderr or '')[-200:]}",
                   result.returncode)
    checker.expect((result.stdout or "").strip() == "True", "平台仓 aidev 包应经 env 路径可达",
                   result.stdout)

    # 结构探针：冻结 spec 目录 .py 资产零硬编码
    spec_dir = find_own_spec_dir()
    checker.expect(spec_dir is not None, "应能找到本任务冻结 spec 目录（吞并后存在）", spec_dir)
    if spec_dir:
        py_files = sorted(spec_dir.glob("*.py"))
        checker.expect(bool(py_files), "冻结 spec 目录应含 .py 资产", spec_dir)
        for path in py_files:
            text = path.read_text(encoding="utf-8")
            hits = LITERAL_SYS_PATH.findall(text) + REPO_DIRNAME.findall(text)
            checker.expect(not hits, f"{path.name} 不得含字面量 sys.path 注入/仓目录名，命中 {hits[:3]}", hits[:3])
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
