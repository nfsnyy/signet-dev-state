---
requirement_id: conformance-probe-generality
title: conformance 探测通用化：外部项目路径参数/探测体/探测账号三面去 signet 特化（#107/F-13 根修）
status: confirmed
priority: P1
owner: nfsnyy
source: 走查反馈
created_at: 2026-12-04T07:24:32.251Z
updated_at: 2026-12-04T07:31:10.621Z
---

# conformance 探测通用化

## 背景

signet dogfood（novel-platform-foundation，106 实证）：外部项目 verify 的 conformance 阶段 19 条 findings 中 15 条为检查器自身缺陷而非被测面漂移——`aidev/conformance.py`（0.3.0）的路径参数替换写死 `{task_id}/{user}/{name}` 三个 signet 参数名（conformance.py:394-398），其余占位符原样发出致活体 404；POST 探测体按四个钉死 signet 路径白名单合成（`_probe_body`:234-249），其余 POST 一律空体致外部项目正确返 422 撞缺省声明；`{user}` 探测账号经 `authn.load_users/save_users` 直写 signet 服务端 users.json，对 http/asgi 外部 surface 该账号在被测面不存在，探测语义错位。

owner 裁定方向（2026-12-04）：与 #105「源码零 signet 特化字面量」同向续账——检查器必须通用化。novel 侧另案（A 案契约适配 refreeze v4）由 novel operator 处置，不属本需求。

## 目标

让 conformance 探测对被测项目的路径形态与请求形态零先验：契约声明什么就探什么，signet 自家路径不再是特例。修后外部项目无需为检查器缺陷在契约中自证 404/422。

## 边界

- 不改 verify 流水线结构与 findings 语义分类（status_mismatch/auth_mismatch/field 三族维持）。
- 不触碰在飞/已冻结契约（历史合同不动，新口径随新 freeze 生效）。
- novel A 案（refreeze v4 补字段声明与 404/422 期望）不并入本需求，两侧独立推进。
- client zip 重发行（0.3.1）随本需求交付面（verify --execute 纯客户端执行，检查器住客户端包内）。

## 判据条目

- REQ-1：路径参数替换通用化：检查器解析端点 path 模板中的全部占位符集合，未知参数名一律合成语法合法的探测值（稳定随机 id 形态，四凭据族共用），仅 signet 编排语义保留特殊供给（`{task_id}` 从 sigt/task 解析、`{user}`/`{name}` 探测资源）；conformance.py 源码零具体业务路径字面量（守卫用例钉死），signet 在飞/存量契约探测行为零回归。
- REQ-2：探测体按契约声明合成：interfaces 端点增可选请求声明（如 `request.body` 字段 schema）；有声明即按声明合成最小合法探测体；无声明的 POST/PUT/PATCH 保持空体探测，且缺省期望集合容纳 4xx（空体探测返 400/404/422 不再判 mismatch），契约无需为迁就检查器自证错误码。c2 interfaces schema 与三件套编写规范 §2.1 同步（surface/request 声明范式）。
- REQ-3：探测账号作用域修正：`{user}` 探测供给不得直写非被测面的凭据存储——http/asgi 外部 surface 下探测账号在该面不可得时，按声明作用域显式降级（跳过正向 2xx 探测并留 finding 级说明，不造假凭据）；signet in-proc 面现行正向探测行为零回归。
- REQ-4：机测锚：①外部 SUT 探测案（测试内假 ASGI/http 实例）覆盖未知参数名合成、按声明合成探测体、无声明空体 4xx 容纳三类，修复前红/修复后绿两态留证；②signet 本体零回归案（存量 interfaces 声明端点全量探测 findings 集不变）；③零特判守卫案（conformance.py 源码扫描无业务路径字面量）；④quick 层计数钉更新并全绿。
- REQ-5：交付面含 client zip 0.3.1 重发行与 RELEASE_NOTES（检查器住客户端包，106 novel operator 需新包复跑 verify）；skill/三件套编写规范的 interfaces 声明口径同步；§15 #107 偿还注记随 close 落笔。
