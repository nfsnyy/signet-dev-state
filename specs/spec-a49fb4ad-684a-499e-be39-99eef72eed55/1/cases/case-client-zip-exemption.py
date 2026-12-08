# -*- coding: utf-8 -*-
"""case-client-zip-exemption：REQ-4① client zip 重发行评估（当场绿守护 + 反向自证）。

豁免命题（卡面口径：conformance/specs 引擎面零改动即豁免并注明；tests 面不入包）：
① 引擎成员集合不变：AIDEV_ENGINE_MEMBERS 逐名在场，且其文件哈希对基线恒等
   → 0.3.1 包内引擎件与源码树同源，无需重发行；
② tests 面不入包：真 zip 成员集合中零 `tests/` 前缀、零 `workspaces/` 文件件
   （目录占位项 `workspaces/` 系既有 CLIENT_WORKSPACES_ENTRY，另行断言其恒为目录项）；
③ 版本钉不变：aidev.__version__ == 0.3.1（本任务零版本触改）；
④ 反向自证（豁免依据失效时的处置锚）：若引擎面哈希漂移而版本号未升 → 红，
   即「豁免」不是无限免责，一旦被自身改动证伪就必须改判重发行。

探针全部走 distribution 内存构建通道（与出包同源），不落盘、不触 8000。
"""
import sys
from pathlib import Path

from t41_probe import (ensure_platform_on_path, fail, platform_repo, settle,
                       sha256_file)

import json

EXPECTED_VERSION = "0.3.1"
ENGINE_FILES = ("aidev/conformance.py", "aidev/specs.py", "aidev/distribution.py")


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    baseline_path = Path(__file__).resolve().parent / "frozen-baseline.json"
    if not baseline_path.is_file():
        settle(["基线快照缺席（fixture）"], stage="fixture")
    baseline = json.loads(baseline_path.read_text(encoding="utf-8"))
    ensure_platform_on_path(platform)

    from aidev import distribution

    members = tuple(distribution.AIDEV_ENGINE_MEMBERS)
    if members != ("__init__.py", "conformance.py"):
        fail("① AIDEV_ENGINE_MEMBERS 集合变动作 %s——zip 成员面已动，"
             "豁免结论失效须改判重发行" % (members,))

    # ③ 版本钉
    import aidev
    version = getattr(aidev, "__version__", None)
    if version != EXPECTED_VERSION:
        fail("③ aidev.__version__=%s ≠ %s（本任务声明零版本触改）"
             % (version, EXPECTED_VERSION))

    # 内存构建真包（与出包同源，不落盘）：返回 {"content","client_version",...}
    artifact = distribution.build_client_package(str(platform))
    if not isinstance(artifact, dict) or not artifact.get("content"):
        settle(["build_client_package 返回形态异常 %r（fixture）" % (sorted(artifact) if isinstance(artifact, dict) else artifact,)],
               stage="fixture")
    blob = artifact["content"]
    import io
    import zipfile
    try:
        archive = zipfile.ZipFile(io.BytesIO(blob))
        names = archive.namelist()
    except Exception as error:  # noqa: BLE001
        settle(["zip 解析失败 %r（fixture）" % error], stage="fixture")
        return

    # ② tests 面不入包
    tests_members = [n for n in names if n.startswith("tests/") or "/tests/" in n]
    if tests_members:
        fail("② zip 含 tests 面成员：%s" % tests_members[:6])
    workspace_files = [n for n in names if n.startswith("workspaces/") and not n.endswith("/")]
    if workspace_files:
        fail("② zip 含 workspaces 文件成员：%s（历史冻结案草稿绝不可入包）"
             % workspace_files[:6])
    for entry in names:
        if entry.startswith("workspaces/"):
            if not entry.endswith("/"):
                fail("② workspaces 条目应为目录占位项，实际 %s" % entry)
            info = archive.getinfo(entry)
            if info.file_size != 0:
                fail("② workspaces 目录项非空：%s" % entry)

    # ① + ④ 引擎件同源性与豁免有效性
    drifted = []
    for relative in ENGINE_FILES:
        declared = (baseline.get("engine_face") or {}).get(relative)
        actual = sha256_file(platform / relative)
        if declared and declared != actual:
            drifted.append(relative)
    if drifted:
        fail("④ 引擎面已改动 %s 而版本仍为 %s——「零改动即豁免」被证伪，"
             "须改判重发行并升版本" % (drifted, version))
    member_names = {n for n in names if n.startswith("aidev/") and n.endswith(".py")}
    expected_members = {"aidev/__init__.py", "aidev/conformance.py"}
    if member_names != expected_members:
        fail("① 包内 aidev 成员集合 %s ≠ 期望 %s" % (sorted(member_names),
                                                     sorted(expected_members)))
    for entry in sorted(expected_members):
        inside = archive.read(entry)
        source = (platform / entry).read_bytes()
        if inside != source:
            fail("① 包内 %s 与源码树不同源（zip 与仓内容漂移）" % entry)

    settle()


if __name__ == "__main__":
    main()
