# -*- coding: utf-8 -*-
"""case-full-endpoints-freeze：完整 endpoints 契约 freeze/refreeze 回归案（REQ-13④ 机测锚①）。

F-07 修复不得误伤合法契约：携带完整 interfaces 段（endpoints[] 含路径模板、嵌套
properties/required/const、auth 矩阵、空 forms/events 列表——裁剪自
novel-platform-foundation 真实契约）的 freeze 与 refreeze 必须成功。
本形态现行平台即绿（崩点仅在 type-as-list，见 case-type-as-list）；修复后必须继续绿
（零回退守护的正面）。
"""
import copy
import json
import sys
import tempfile

from t38_freeze_probe import (CARD, full_endpoints_interfaces, make_repo, make_task,
                              settle, write_json, write_three_piece)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    failures = []
    with tempfile.TemporaryDirectory(prefix="aidev-t38-full-") as temporary:
        repo = make_repo(temporary)
        from aidev.errors import PlatformError
        from aidev.specs import freeze_task, refreeze_task

        task_id = make_task(temporary, repo, "full")
        card_file, contract_file, mapping_file = write_three_piece(
            temporary, "full", full_endpoints_interfaces())
        try:
            freeze_task(str(repo), task_id, None, str(card_file), str(contract_file),
                        str(mapping_file), None, "nfsnyy", "nfsnyy")
        except Exception as error:  # noqa: BLE001
            failures.append(f"完整 endpoints 契约 freeze 应成功，实际 "
                            f"{getattr(error, 'code', None) or type(error).__name__} ({error})")
        else:
            # refreeze：改卡文本 + reason，共享校验代码路径必须同样通过
            card = copy.deepcopy(CARD)
            card["criteria"][0]["text"] = "探针判据一（refreeze v2 措辞微调）。"
            write_json(card_file, card)
            try:
                refreeze_task(str(repo), task_id, None, str(card_file), str(contract_file),
                              str(mapping_file), None, "nfsnyy", "nfsnyy",
                              "T38 回归探针：完整契约 refreeze 路径")
            except Exception as error:  # noqa: BLE001
                failures.append(f"完整 endpoints 契约 refreeze 应成功，实际 "
                                f"{getattr(error, 'code', None) or type(error).__name__} ({error})")
    settle(failures)


if __name__ == "__main__":
    main()
