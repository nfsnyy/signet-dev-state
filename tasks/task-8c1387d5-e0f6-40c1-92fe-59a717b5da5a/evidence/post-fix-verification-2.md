# T28 修改后自验（6 冻结案 + quick 34 + py_compile）

平台仓 HEAD 基线 5f6202a + 本任务 12 文件 delta（未提交、未 push）。

## 6 冻结案（contract/ 逐案实跑，终态全部 ok:true + stage=assert）

环境：SIGNET_PLATFORM_REPO=C:/myFolder/dsh/ai-registry/辅助开发平台/iteration-1，PYTHONUTF8=1。

| case | verdict | 耗时 |
|---|---|---|
| case-claim-human-only | {"ok": true, "failures": [], "stage": "assert"} | 15.4s |
| case-sigt-no-lease | {"ok": true, "failures": [], "stage": "assert"} | 23.6s |
| case-sigt-reissue-derived | {"ok": true, "failures": [], "stage": "assert"} | 16.9s |
| case-sigt-overreach | {"ok": true, "failures": [], "stage": "assert"} | 56.4s |
| case-handoff-delegation-regression | {"ok": true, "failures": [], "stage": "assert"} | 33.4s |
| case-skill-anchor-sync | {"ok": true, "failures": [], "stage": "assert"} | 0.0s |

## 快速层（T26 分层口径）

```
$ python -m tests.run quick
....................................
----------------------------------------------------------------------
Ran 34 tests in 76.177s
OK
{"count": 34, "layer": "quick", "ok": true}
```

计数钉 34 复核：collect-only 同样返回 34；test_operator_skill.py 13 方法 / test_skill.py 10 方法，仅既有方法内断言修订，零新增。

## py_compile（全部 Python 资产）

```
python -m py_compile aidev/service/claims.py aidev/service/__init__.py aidev/web/routes_tasks.py \
  aidev/web/authnz.py aidev/web/models.py signet_client/cli.py signet_client/requests.py \
  tests/test_skill.py tests/test_operator_skill.py workspaces/t28-impl/contract/*.py
→ ALL-COMPILE-OK
```

## 关键探针实证摘录

- 编排账号门禁：`agent-t28a/spec-t28b` Bearer claim Ready/Draft → 403 authz.claim_human_only，events/metadata/git HEAD 三不变。
- 无租约拒收：释放租约/过期租约出示自有 sigt → 403 claim.not_claimed 零副作用；活跃租约续期仍 lease.renewed（+24h、恰 1 事件、无二次 claimed）。
- reissue：无 actor/伪造 actor 两探针响应 actor 恒=签发人；与 claim 时 handoff_token 逐字一致；无记录任务 409 claim.not_claimed；sigt/PAT 403 authz.operator_only；CLI `sigt-reissue --actor` → exit 2 + "unrecognized arguments: --actor mallory"。
- 委托旅程：claim 事件 actor=签发人 obo=执行者（钉死）；执行者零登录接管 obo 派生自 claim 记录 → lease.renewed；换执行者委托转交 task.claimed；sigt 直通道 submit 受理。
