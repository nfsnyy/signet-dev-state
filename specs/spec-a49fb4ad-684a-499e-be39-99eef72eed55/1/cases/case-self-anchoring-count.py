# -*- coding: utf-8 -*-
"""case-self-anchoring-count：REQ-3④ 计数随动——本规格自证锚（首个吃新范式，当场绿）。

§2.5 新范式的落地形态（本案即示范）：
- 声明面 = 被 contract 钉值的独立资产件 `cases/self-anchor.json`（案数 + 案体 sha256
  集合 + 全交付件 asset_sha256）。**不能住在 contract.json 本体**：c3 要求每个
  dependency/fixture 都在 assets 有 64 位哈希，而 contract 无法钉自身哈希（自指不可能），
  所以范式落地必须带一个独立索引件——这正是本案要机检的"可机械对账"语义。
- **禁止**用 `python -m tests.run quick --collect-only` 全仓聚合数作等值断言；
  本案只把它当观察注记打到 stderr（卡面「观察注记而非断言目标」兑现）。
- 反向自证：全部交付案体（剥 docstring）零绝对全局计数钉形态——新范式禁用条款
  对交付物自身生效，不吃自己的狗粮即红。

探针：
① 索引自洽：case_count == len(case_ids) == len(case_sha256)，且 discipline 五锚齐备
   （§2.5 / §7.12 / #109 / 禁用形态 / 强制范围）；
② 逐件哈希对账：case_sha256 与 asset_sha256 全部对磁盘相符（漏交/偷改即红）；
③ 双向防漏：磁盘 case-*.py 全集恰好等于声明案集（多一案少一案皆红）；
④ 零绝对全局计数钉形态（禁用反模式自证）；
⑤ 观察注记：quick collect 现值仅打印，不参与判定。
"""
import re
import sys
from pathlib import Path

from t41_probe import (collect_quick, fail, load_source, platform_repo, self_anchor_index,
                       settle, sha256_file)

CASES_DIR = Path(__file__).resolve().parent
DISCIPLINE_KEYS = ("banned_form", "replacement", "effective", "debt_ref", "norm_ref",
                   "operator_ref")
ABSOLUTE_PIN_PATTERNS = (
    re.compile(r"QUICK_PIN\s*=\s*\s*\d+"),
    re.compile(r"\bcount\s*(?:==|!=)\s*\d+"),
    re.compile(r"collect(?:-only)?[^\"\n]{0,12}(?:==|!=)\s*\d+"),
)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    platform = platform_repo()
    index, index_path = self_anchor_index()

    # ① 索引自洽
    case_count = index.get("case_count")
    case_ids = index.get("case_ids") or []
    case_hashes = index.get("case_sha256") or {}
    if not isinstance(case_count, int) or not case_ids or not case_hashes:
        settle(["索引三键缺位（%s）" % index_path], stage="fixture")
    if not (case_count == len(case_ids) == len(case_hashes)):
        fail("① 索引量纲不齐 case_count=%s ids=%d hashes=%d（§2.5 案数+案体集合恒等）"
             % (case_count, len(case_ids), len(case_hashes)))
    if sorted(case_ids) != list(case_ids):
        fail("① case_ids 未升序（集合对账口径漂移）")
    discipline = index.get("discipline") or {}
    for key in DISCIPLINE_KEYS:
        if not str(discipline.get(key) or "").strip():
            fail("① discipline 缺锚「%s」——换轨依据的机读声明不全" % key)
    for token, where in (("\u00a72.5", "norm_ref"), ("\u00a77.12", "operator_ref"),
                         ("#109", "debt_ref")):
        if token not in str(discipline.get(where, "")):
            fail("① discipline.%s 缺编号「%s」（三载体编号一致性声明失效）" % (where, token))

    # ② 逐件哈希对账（索引内全部件必须是 freeze 时会落进执行目录的资产，
    #    即 contract.dependency_files ∪ 各案 fixtures —— 生成器已保证）
    root = CASES_DIR.parent
    drifted, absent = [], []
    for group in ("case_sha256", "asset_sha256"):
        for name, digest in (index.get(group) or {}).items():
            path = root / name
            if not re.fullmatch(r"[0-9a-f]{64}", str(digest)):
                fail("② %s[%s] 非 64 位十六进制哈希" % (group, name))
            elif not path.is_file():
                absent.append("%s[%s]" % (group, name))
            elif sha256_file(path) != digest:
                drifted.append("%s[%s]（清单=%s… 现值=%s…）"
                               % (group, name, str(digest)[:12], sha256_file(path)[:12]))
    if absent:
        fail("② 声明件缺席（漏交/被删）：%s" % absent[:6])
    if drifted:
        fail("② 声明哈希漂移（偷改，未同步索引=对账断链）：%s" % drifted[:6])

    # ③ 双向防漏：磁盘案集 == 声明案集
    on_disk = sorted("cases/%s" % path.name for path in CASES_DIR.glob("case-*.py"))
    declared = sorted(case_hashes)
    if on_disk != declared:
        fail("③ 案集双向核对不符 仅在磁盘=%s 仅在声明=%s"
             % (sorted(set(on_disk) - set(declared)), sorted(set(declared) - set(on_disk))))

    # ④ 交付案体零绝对全局计数钉形态（只扫案体；docstring 属历史叙述非执行态）
    offenders = []
    for path in sorted(CASES_DIR.glob("case-*.py")):
        body = re.sub(r'"""(?:.|\n)*?"""', "", load_source(path))
        for pattern in ABSOLUTE_PIN_PATTERNS:
            for match in pattern.finditer(body):
                offenders.append("%s: %s" % (path.name, match.group(0)))
    if offenders:
        fail("④ 交付案体出现绝对全局计数钉形态（§2.5 禁用反模式自证违例）：%s"
             % offenders[:6])

    # ⑤ 观察注记（不判定）
    count, rc = collect_quick(platform)
    print("OBSERVATION quick collect 现值=%s（rc=%s）——按 §2.5 仅作观察注记，"
          "本规格不对全仓聚合数作等值断言" % (count, rc), file=sys.stderr)

    settle()


if __name__ == "__main__":
    main()
