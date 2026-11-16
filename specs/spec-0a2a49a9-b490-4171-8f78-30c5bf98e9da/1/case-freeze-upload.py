"""case-freeze-upload：AC-04——三件套签署/冻结全内容上传成功路径。

freeze/refreeze/veto-propose 经 multipart 上传：服务端 specs/{spec_id}/{v}/ 落盘字节与上传内容
逐件 sha256 相等（三件套 + 资产）；请求形态无三件套服务端路径参数（用例在临时 CWD 运行，
服务端克隆内不存在送审文件——成功本身即证明未按 client 路径读）。
起草态：内容上传现行已通，但 asset_manifest 对象形态被现行 materialize_assets 拒绝
（现行要求纯字符串列表与文件数相等）→ veto/资产段红；无资产变体现行即绿的部分由断言全集兜住。
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from case_t16_common import (Checker, api_freeze, api_init_task, api_refreeze, freeze_files,
                             login, mini_three, request, sha256_bytes, state_repo, unique)


def spec_dir_of(task_id):
    task_md = state_repo() / "tasks" / task_id / "task.md"
    metadata = json.loads(task_md.read_text(encoding="utf-8").split("---\n", 2)[1])
    pin = metadata["spec_pin"]
    return state_repo() / "specs" / pin["spec_id"] / pin["acceptance_card"]["version"]


def main():
    checker = Checker()
    bearer = login()
    asset_name = "case-t16-fixture-asset.py"
    asset_bytes = b"print('{\"ok\": true}')\n"

    # freeze：三件套 + 资产对象清单
    task = api_init_task(bearer, unique("t16 upload freeze 夹具"))
    card, contract, mapping = mini_three()
    contract["assets"] = {asset_name: sha256_bytes(asset_bytes)}
    contract["cases"] = [{
        "case_id": "case-t16-fixture-asset", "title": "夹具资产用例",
        "command": ["python", asset_name], "fixtures": [asset_name],
        "expect": {"exit_code": 0, "stdout_contains": "\"ok\": true"},
    }]
    mapping["rows"] = [{"criterion_id": "AC-F1", "manual": False, "reqs": ["REQ-1"],
                        "case_ids": ["case-t16-fixture-asset"]}]
    status, payload = api_freeze(bearer, task, card, contract, mapping, extra_assets={asset_name: asset_bytes})
    checker.expect(status == 200 and payload.get("ok"), f"freeze 内容上传应成功，实际 {status}", payload)
    spec_dir = spec_dir_of(task)
    for filename, document in (("acceptance-card.json", card), ("contract.json", contract), ("mapping.json", mapping)):
        expected = json.dumps(document, ensure_ascii=False, indent=1).encode("utf-8")
        actual = (spec_dir / filename).read_bytes()
        checker.expect(sha256_bytes(actual) == sha256_bytes(expected),
                       f"specs 内 {filename} 字节应与上传一致", None)
    on_disk = spec_dir / asset_name
    checker.expect(on_disk.is_file() and on_disk.read_bytes() == asset_bytes,
                   "资产应按对象清单落盘且字节一致", None)

    # refreeze：v2 内容 == 第二次上传
    card2, contract2, mapping2 = mini_three(" v2")
    status, payload = api_refreeze(bearer, task, card2, contract2, mapping2, reason="t16 upload v2 probe")
    checker.expect(status == 200 and payload.get("ok"), f"refreeze 应成功，实际 {status}", payload)
    checker.expect(payload.get("result", {}).get("version") == "2", "refreeze 版本应 v2",
                   payload.get("result", {}).get("version"))
    spec_dir_v2 = spec_dir_of(task)
    actual = (spec_dir_v2 / "acceptance-card.json").read_bytes()
    expected = json.dumps(card2, ensure_ascii=False, indent=1).encode("utf-8")
    checker.expect(sha256_bytes(actual) == sha256_bytes(expected), "v2 三件套字节应与第二次上传一致", None)

    # veto-propose：同样内容上传（对象清单 + 摘要）
    fields, files = freeze_files(card, contract, mapping, extra_assets={asset_name: asset_bytes})
    fields.update({"actor": "t16-orch", "propose": "true", "task_id": task,
                   "reason": "t16 upload probe", "push": "false"})
    status, payload = request("POST", "/api/vetoes", bearer=bearer, fields=fields, files=files)
    checker.expect(status == 200 and payload.get("ok"), f"veto-propose 内容上传应成功，实际 {status}", payload)
    checker.expect(bool((payload.get("result") or {}).get("veto_id")), "veto-propose 应返回 veto_id",
                   payload.get("result"))
    return checker.emit()


if __name__ == "__main__":
    sys.exit(main())
