# -*- coding: utf-8 -*-
"""起草轮两态冒烟驱动器：逐案子进程运行 + 末行 verdict 解析 + 假绿剔除。

用法：python run-smoke.py <标签 red|green>
输出：evidence/<标签>-smoke.log（UTF-8 字节忠实，含逐案 exit/stage/codes）
纪律：末行 verdict 解析——ok:true 仅 stage=assert 计入绿；stage=fixture 一律
按未执行论（规范 §2.4 #53）。
"""
import json
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CASES = HERE.parent / "draft" / "cases"
EVIDENCE = HERE.parent / "evidence"


def _last_json(text):
    """从 stdout 尾向前解析最后一个 JSON 对象（settle 输出为 indent 多行形态）。"""
    lines = text.strip().splitlines()
    for index in range(len(lines) - 1, -1, -1):
        if lines[index].strip() != "{":
            continue
        candidate = "\n".join(lines[index:])
        try:
            parsed = json.loads(candidate)
        except ValueError:
            continue
        if isinstance(parsed, dict) and "ok" in parsed:
            return parsed
    for line in reversed(lines):
        try:
            parsed = json.loads(line)
        except ValueError:
            continue
        if isinstance(parsed, dict) and "ok" in parsed:
            return parsed
    return None


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "red"
    log = EVIDENCE / f"{label}-smoke.log"
    lines = [f"# T40 两态冒烟 [{label}]  head-cwd={CASES}", ""]
    tally = {"assert": 0, "fixture": 0, "crash": 0, "green": 0, "red": 0}
    env = dict(__import__("os").environ)
    env["PYTHONUTF8"] = "1"
    for script in sorted(CASES.glob("case-*.py")):
        start = time.time()
        completed = subprocess.run([sys.executable, "-X", "utf8", script.name],
                                   cwd=str(CASES), capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", env=env,
                                   timeout=600, check=False)
        elapsed = round(time.time() - start, 1)
        out = completed.stdout or ""
        verdict = _last_json(out)
        lines.append(f"===== [{script.stem}] exit={completed.returncode} elapsed={elapsed}s =====")
        lines.append(out.rstrip())
        if completed.stderr and completed.stderr.strip():
            lines.append("--- stderr ---")
            lines.append(completed.stderr.rstrip()[:4000])
        if verdict is None:
            tally["crash"] += 1
            lines.append(f"VERDICT[{script.stem}] = crash（无 JSON 结算）")
        else:
            stage = verdict.get("stage", "assert")
            ok = verdict.get("ok") is True
            if stage == "fixture":
                tally["fixture"] += 1
            elif ok:
                tally["green"] += 1
            else:
                tally["red"] += 1
            codes = sorted({str(f)[:60] for f in (verdict.get("failures") or [])})
            lines.append(f"VERDICT[{script.stem}] ok={ok} stage={stage} failures={len(codes)}")
        lines.append("")
    lines.append(f"TALLY {json.dumps(tally, ensure_ascii=False)}")
    log.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps({"log": str(log), **tally}, ensure_ascii=False))
    return 0 if tally["crash"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
