# -*- coding: utf-8 -*-
"""影响面关联集成案点名盘点（取证用，不入仓）。"""
import glob
import io
import re

PATTERNS = {
    "specs.c2": r"validate_interfaces|validate_three_piece|validate_environment_and_cases|interfaces_invalid",
    "conformance": r"aidev[. ]+conformance|check_contract|configure_probes|conformance",
    "local_verify": r"local_verify|run_conformance_locally|CONFORMANCE_BOOTSTRAP",
    "distribution": r"build_client_package|distribution|client-package",
    "norm-doc": r"三件套编写规范",
    "version": r"__version__|0\.3\.\d|client_version",
}

for f in sorted(glob.glob("tests/test_*.py")):
    text = io.open(f, encoding="utf-8").read()
    if "layer = \"integration\"" in text:
        layer = "integration"
    elif "layer = \"quick\"" in text:
        layer = "quick"
    else:
        layer = "unlabeled"
    hits = [name for name, pat in PATTERNS.items() if re.search(pat, text)]
    print(f"{f}  [{layer}]  {hits}")
