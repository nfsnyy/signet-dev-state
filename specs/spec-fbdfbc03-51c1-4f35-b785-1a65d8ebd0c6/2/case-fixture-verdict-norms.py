"""AC-04（目标红）：三件套编写规范增补 fixture 与终态 verdict 纪律（新 §2.4，#53 配套）。

静态 walk（净室纯读，零服务依赖）：doc/三件套编写规范.md 须同时满足——
1. 存在 §2.4 级标题且含 fixture 字样（§2.3 仅覆盖分层口径，不覆盖本条，起草轮已核）；
2. 锚①：fixture 失败不得呈现 ok:true（前置失败一律 ok:false）；
3. 锚②：终态 verdict 必须区分 stage（ok:true 只允许 stage=assert 或纯断言无 stage 形态）；
4. 锚③：freeze/refreeze 前自验须排查"全绿"清单无 stage=fixture 型 verdict。
基线红理由=§2.4 不存在（缺失能力本身）；修复后绿。
"""
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t27_common import platform_root, report  # noqa: E402


def main():
    started = time.monotonic()
    failures = []
    document = platform_root() / "doc" / "三件套编写规范.md"
    try:
        text = document.read_text(encoding="utf-8")
    except OSError as error:
        return report(False, [f"规范文件不可读：{error}"], started, stage="fixture")
    flat = re.sub(r"\s+", "", text)

    heading = re.search(r"^#{2,5}\s*2\.4[^\n]*$", text, re.M)
    if not heading:
        failures.append("规范缺 §2.4 级标题（fixture 与终态 verdict 纪律条款，#53 配套目标红）")
    elif "fixture" not in heading.group(0):
        failures.append(f"§2.4 标题应含 fixture 字样：{heading.group(0)}")
    if "fixture失败" not in flat or "不得呈现ok:true" not in flat:
        failures.append("锚①缺失：机测案 fixture 失败不得呈现 ok:true（一律 ok:false）")
    if "终态verdict必须区分stage" not in flat:
        failures.append("锚②缺失：终态 verdict 必须区分 stage（ok:true 只允许 stage=assert 形态）")
    if "stage=fixture" not in flat or "自验" not in flat:
        failures.append("锚③缺失：冻结前自验须排查 stage=fixture 型 verdict")

    return report(not failures, failures, started, stage="assert", case="case-fixture-verdict-norms")


if __name__ == "__main__":
    sys.exit(main())
