# -*- coding: utf-8 -*-
"""REQ-6 取证②：11 件迁移目标的案体依赖面（同目录兄弟件、写盘原语、体积）。"""
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[3]
T39 = ROOT / "signet-dev-state/specs/spec-1d5032be-134e-4913-aa5b-0c923af35adb/2"
T40 = ROOT / "signet-dev-state/specs/spec-36b34c92-f195-4a46-901b-64d33b836902/1/cases"

CASES39 = ["case-conformance-external-sut.py", "case-conformance-override.py",
           "case-surface-schema-c2.py"]
CASES40 = [p.name for p in sorted(T40.glob("case-*.py"))
           if p.name != "case-zero-specialization-guard.py"]

WRITE = re.compile(r"write_text|write_bytes|\.mkdir\(|unlink\(|rmtree|shutil\.copy")
REF = re.compile(r"\"([\w-]+\.(?:py|json))\"")

for tag, d, names in (("T39", T39, CASES39), ("T40", T40, CASES40)):
    print("=====", tag, "migrate", len(names), "cases")
    total = 0
    for n in names:
        p = d / n
        t = p.read_text(encoding="utf-8")
        deps = sorted(set(REF.findall(t)))
        sib = [x for x in deps if (d / x).is_file()]
        ext = [x for x in deps if not (d / x).is_file()]
        writes = sorted(set(m.group(0) for m in WRITE.finditer(t)))
        selfloc = sorted(set(re.findall(r"__file__", t)))
        print("  %-44s %6dB sibling=%s external=%s write=%s selfloc=%s"
              % (n, p.stat().st_size, sib, ext, writes or "-", selfloc))
        total += p.stat().st_size
        for s in sib:
            total += (d / s).stat().st_size
    print("  dir files:", sorted(x.name for x in d.iterdir()))
    print("  复制总量（案体+其同目录兄弟引用件，粗算）: %d B" % total)
