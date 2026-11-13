"""case-duration-lint：起草期时长纪律写入规范与 operator skill（REQ-3，规格目标红）。

lint 是编写规范/派活对账条款，不新增运行期门禁。两份文件均须锚定：按探针数/
子进程估算；SIGNET_CASE_TIMEOUT 缺省 60s 下预估 >45s 必须拆案并写理由；
T12 case-interfaces-schema argv 四部为示例。提高 env/单案上限不取消该默认口径。
"""
import json
import sys
from pathlib import Path

PLATFORM = Path(r"C:\myFolder\dsh\ai-registry\辅助开发平台\iteration-1")


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    targets = (
        (PLATFORM / "doc" / "三件套编写规范.md", "三件套编写规范"),
        (PLATFORM / "skills" / "aidev-operator" / "SKILL.md", "operator skill"),
    )
    anchors = {
        "SIGNET_CASE_TIMEOUT": "env 名",
        "60s": "缺省上限",
        "45s": "拆案阈值",
        "子进程": "估算依据",
        "拆案": "拆案动作",
        "理由": "拆分理由",
        "T12": "示例批次",
        "case-interfaces-schema": "示例用例",
        "argv": "argv 分部范式",
    }
    for path, label in targets:
        if not path.is_file():
            failures.append(f"{label}: 文件不存在 {path}")
            continue
        text = path.read_text(encoding="utf-8")
        for anchor, meaning in anchors.items():
            if not bool(anchor in text):
                failures.append(f"{label}: 缺{meaning}锚 {anchor}")
    if failures:
        print(json.dumps({"ok": False, "failures": failures}, ensure_ascii=False, indent=1))
        sys.exit(1)
    print(json.dumps({"ok": True}, ensure_ascii=False))


if __name__ == "__main__":
    main()
