"""AC-03（#79）：平台仓补 .gitattributes（* text=auto eol=lf）根治工作树 EOL
漂移——存在性 + renormalize 后工作树干净的机器断言。

债务（T32 实现轮实证，提案 c025873e 转登）：平台仓依赖 core.autocrlf=true 而
无 .gitattributes，以 LF 整文件写回的工具会把工作树整体转 LF、git diff 噪声
满面（本会话 8 文件 CRLF 警告即此面）。

探针：
E1（目标红）：平台仓根 .gitattributes 在场且含 `* text=auto eol=lf`
   〔基线红=文件缺席〕。
E2（目标红）：renormalize 干净断言——临时克隆平台仓（只读源仓，不碰工作副本
   索引）→ 覆盖入工作副本的 .gitattributes 并提交 → `git add --renormalize .`
   → `git status --porcelain` 必须为空（任何 tracked blob 含 CRLF 或属性不
   生效即红）〔基线红=.gitattributes 缺席无法执行，按断言失败呈报非 fixture〕。
"""
import json
import shutil
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t33_common import fixture_fail, git, platform_root, report  # noqa: E402

GITATTRIBUTES_LINE = "* text=auto eol=lf"


def main():
    started = time.monotonic()
    case = "case-gitattributes-eol"
    failures = []
    root = Path(tempfile.mkdtemp(prefix="t33-eol-"))
    try:
        platform = platform_root()
    except Exception as error:  # noqa: BLE001
        return fixture_fail(f"夹具平台仓定位失败：{error!r}", started, case)

    # E1：.gitattributes 在场 + 内容钉（目标红）。
    attributes = platform / ".gitattributes"
    content = None
    if not bool(attributes.is_file()):
        failures.append("E1 平台仓根 .gitattributes 缺席（#79 债务本体）")
    else:
        content = attributes.read_text(encoding="utf-8")
        if not bool(GITATTRIBUTES_LINE in content):
            failures.append(f"E1 .gitattributes 缺 `{GITATTRIBUTES_LINE}` 行：{content[:200]!r}")

    # E2：renormalize 干净断言（目标红；源仓只读，临时克隆随案即弃）。
    if content is None:
        failures.append("E2 无法执行：.gitattributes 缺席（随 E1 同红，非 fixture）")
    else:
        try:
            clone = root / "clone"
            git(["clone", "--quiet", "--no-hardlinks", str(platform), str(clone)])
            shutil.copyfile(attributes, clone / ".gitattributes")
            git(["-C", str(clone), "add", ".gitattributes"])
            git(["-C", str(clone), "-c", "user.name=t33-fixture",
                 "-c", "user.email=t33@fixture.local", "commit", "--quiet",
                 "-m", "overlay .gitattributes"])
            git(["-C", str(clone), "add", "--renormalize", "."])
            status = git(["-C", str(clone), "status", "--porcelain"])
            if not bool(status.strip() == ""):
                dirty = [line for line in status.splitlines() if line.strip()][:10]
                failures.append(
                    f"E2 renormalize 后工作树非干净（tracked blob EOL 漂移或属性不生效）："
                    f"{dirty}")
        except Exception as error:  # noqa: BLE001
            return fixture_fail(f"夹具克隆/renormalize 执行失败：{error!r}", started, case)

    return report(not failures, failures, started, case=case)


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:  # noqa: BLE001
        print(json.dumps({"ok": False, "failures": [f"意外异常：{error!r}"], "stage": "fixture"},
                         ensure_ascii=False))
        sys.exit(1)
