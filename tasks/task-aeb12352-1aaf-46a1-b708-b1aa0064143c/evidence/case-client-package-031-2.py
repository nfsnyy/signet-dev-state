# -*- coding: utf-8 -*-
"""case-client-package-031：client zip 0.3.1 重发行一致性（REQ-5 / AC-05 红→绿）。

交付面 = distribution 内存构建为准（仓根 v1.0.0 旧杂散件不在钉名面，不碰）。
探针：
① 版本钉：aidev.__version__ == "0.3.1"（0.3.0→0.3.1 patch：检查器行为修复，
   协议面 api_version 不动）；
② 构建确定性：同工作副本两次 build_client_package 字节恒等（固定条目序/时间戳
   纪律随动）；
③ manifest 一致性：files[] 逐件 sha256 与包内字节一致、client_version=0.3.1、
   api_version 与 aidev.API_VERSION 对位；成员集合恰好 =
   双入口 + signet_client 七件 + aidev 引擎子集（__init__/conformance——
   T39/REQ-14 既有子集原样，conformance.py 仅依赖 stdlib）+ manifest + 目录项，
   不多不少；probes_signet 为平台侧模块（import aidev.authn 等服务端依赖），
   不入 client 包：外部 bootstrap 经 zip 面装载 signet 供给之需=零（D-3 口径）；
④ 分发副本零特判：zip 内 aidev/conformance.py 与源码树逐字节一致（重发行
   含修复），且该副本过「零执行态业务路径字面量」AST 扫描（docstring 豁免）；
⑤ 解压旅程：解压临时目录 → PYTHONPATH=解压根（无平台仓路径）子进程
   import aidev.conformance 成功并钉 hasattr(check_contract)/
   hasattr(configure_probes)——T39 外案真实 zip 旅程钉的 0.3.1 随行版；
   probes_signet 不入包（平台侧模块），故不在解压旅程 import 面内。
红态根因（修复前）：__version__=0.3.0（①与③ client_version 钉红）、引擎副本含
白名单字面（④红）；②确定性、③成员恰好、⑤解压装载在子集口径下修复前后皆绿。
"""
import ast
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from t40_probe import PLATFORM, settle

CLIENT_PACKAGE_MEMBERS = ("__init__.py", "http.py", "credentials.py", "projection.py",
                          "local_verify.py", "requests.py", "cli.py")
AIDEV_ENGINE_MEMBERS = ("__init__.py", "conformance.py")
EXPECTED_FILES = ({"aidev-agent.py", "aidev-operator.py", "manifest.json"}
                  | {f"signet_client/{name}" for name in CLIENT_PACKAGE_MEMBERS}
                  | {f"aidev/{name}" for name in AIDEV_ENGINE_MEMBERS})
# manifest.files 只列被哈希的载荷件（manifest.json 自身由写入面单列，不入 files[]）。
EXPECTED_LISTED = EXPECTED_FILES - {"manifest.json"}


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []

    import aidev
    from aidev.distribution import build_client_package

    # ---- ① 版本钉 ----
    if aidev.__version__ != "0.3.1":
        failures.append(f"aidev.__version__={aidev.__version__} ≠ 0.3.1（REQ-5 重发行钉）")

    first = build_client_package()
    second = build_client_package()

    # ---- ② 确定性 ----
    if first["sha256"] != second["sha256"] or first["content"] != second["content"]:
        failures.append("同工作副本两次构建字节不一致（确定性纪律破坏）")

    with zipfile.ZipFile(io.BytesIO(first["content"])) as archive:
        names = {n for n in archive.namelist() if not n.endswith("/")}
        dirs = {n for n in archive.namelist() if n.endswith("/")}

        # ---- ③ manifest 与成员面 ----
        if names != EXPECTED_FILES:
            failures.append(f"zip 文件成员集合漂移: 缺={sorted(EXPECTED_FILES - names)} "
                            f"多={sorted(names - EXPECTED_FILES)}")
        for required_dir in ("signet_client/", "aidev/", "workspaces/"):
            if required_dir not in dirs:
                failures.append(f"zip 目录项缺席: {required_dir}")
        manifest = json.loads(archive.read("manifest.json").decode("utf-8"))
        if manifest.get("client_version") != "0.3.1":
            failures.append(f"manifest.client_version={manifest.get('client_version')} ≠ 0.3.1")
        if manifest.get("api_version") != aidev.API_VERSION:
            failures.append("manifest.api_version 与 aidev.API_VERSION 错位（协议面不得随动）")
        listed = {item["path"] for item in manifest.get("files", [])}
        if listed != EXPECTED_LISTED:
            failures.append(f"manifest.files 清单漂移: {sorted(listed ^ EXPECTED_LISTED)}")
        for item in manifest.get("files", []):
            if item["path"] in names:
                digest = hashlib.sha256(archive.read(item["path"])).hexdigest()
                if digest != item["sha256"]:
                    failures.append(f"manifest sha256 与包内字节不符: {item['path']}")

        # ---- ④ 分发副本零特判（AST，docstring 豁免） ----
        source_copy = (Path(PLATFORM) / "aidev" / "conformance.py").read_bytes()
        if archive.read("aidev/conformance.py") != source_copy:
            failures.append("zip 内 conformance.py 与源码树不一致（重发行未含修复）")
        tree = ast.parse(source_copy.decode("utf-8"))
        doc_ids = set()
        def check_doc(body):
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant) \
                    and isinstance(body[0].value.value, str):
                doc_ids.add(id(body[0].value))
        check_doc(tree.body)
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                check_doc(node.body)
        bad = sorted({n.value for n in ast.walk(tree)
                      if isinstance(n, ast.Constant) and isinstance(n.value, str)
                      and id(n) not in doc_ids and n.value.startswith("/") and len(n.value) > 1})
        if bad:
            failures.append(f"分发副本含业务路径字面量: {bad[:6]}")

    # ---- ⑤ 解压旅程 ----
    notes = (Path(PLATFORM) / "RELEASE_NOTES_0.3.1.md")
    if not notes.is_file():
        failures.append("RELEASE_NOTES_0.3.1.md 缺席（REQ-5 交付件：重发行说明须落盘，"
                        "含 novel operator 换包复跑指引）")
    else:
        text = notes.read_text(encoding="utf-8")
        for anchor in ("0.3.1", "request.body", "probe_supplies"):
            if anchor not in text:
                failures.append(f"RELEASE_NOTES_0.3.1.md 缺锚: {anchor}")
    with tempfile.TemporaryDirectory(prefix="aidev-t40-zip-") as temporary:
        root = Path(temporary) / "extracted"
        root.mkdir()
        with zipfile.ZipFile(io.BytesIO(first["content"])) as archive:
            archive.extractall(root)
        env = {name: os.environ[name] for name in ("SYSTEMROOT", "PATH") if name in os.environ}
        # 净室子进程须钉 USERPROFILE/PROGRAMDATA 等 shell folder 环境：Windows 缺
        # PROGRAMDATA 时按注册表字面 %SystemDrive%\ProgramData 相对 cwd 解析 Known
        # Folder，会在用例目录留下假路径残留。
        env["USERPROFILE"] = str(temporary)
        env["APPDATA"] = str(Path(temporary) / "appdata")
        env["LOCALAPPDATA"] = str(Path(temporary) / "localappdata")
        env["PROGRAMDATA"] = str(Path(temporary) / "programdata")
        env["PYTHONPATH"] = str(root)
        env["PYTHONUTF8"] = "1"
        # probes_signet 为平台侧模块（import aidev.authn 服务端依赖），不入 client
        # 包：解压面必须不可导入它（成员恰好性的反向钉，防误加回包）。
        script = ("import importlib.util as u;"
                  "import aidev.conformance as c;"
                  "print('OK', hasattr(c,'check_contract'), hasattr(c,'configure_probes'),"
                  " u.find_spec('aidev.probes_signet') is None)")
        completed = subprocess.run([sys.executable, "-X", "utf8", "-c", script],
                                   env=env, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=60,
                                   check=False)
        out = (completed.stdout or "").strip().splitlines()
        if completed.returncode != 0 or not out or not out[-1].startswith("OK True True True"):
            failures.append(f"解压旅程（PYTHONPATH=解压根，零平台仓路径）引擎装载/公开面/供给件"
                            f"不入包三面之一违例: rc={completed.returncode} "
                            f"out={(out[-1] if out else '')[:80]} "
                            f"err={(completed.stderr or '')[-160:]}")

    settle(failures)


if __name__ == "__main__":
    main()
