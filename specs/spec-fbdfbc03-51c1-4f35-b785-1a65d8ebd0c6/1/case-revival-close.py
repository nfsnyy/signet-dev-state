"""AC-03 复活重跑 E 部：case-merge-conflict + case-close-ship/retry/recovery（4 案）。

五部共享 runner（case_t27_common.run_revival_part）：T18 v2 冻结 Python 资产自
SIGNET_STATE_REPO 原样复制进共享资产目录（字节不改），_t18-shared 基线按契约顺序
跨部复用；每案隔离 USERPROFILE；编排账号 t18-orch 由验收人事先建立（登录探针，
未预置即 stage=fixture 收场，不呈 ok:true）；逐案末行 verdict 解析——ok:true 带
stage 标记一律假绿剔除，ok:true 无 stage 归一 assert。基线红=claims 无 package 致
16 案 fixture bail，runner 呈 ok:false+stage=fixture（#53 目标红）。本部为末部，
跑完全部五部后由验收人停用 t18-orch（与 T18 验收同口径）。
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t27_common import run_revival_part  # noqa: E402


def main():
    return run_revival_part("close")


if __name__ == "__main__":
    sys.exit(main())
