# -*- coding: utf-8 -*-
"""复现 ④ 干净检出面里 test_t40_signet_legacy_parity 的红因（全量 FAIL 正文）。"""
import os
import pathlib
import subprocess
import sys
import tempfile

WS = pathlib.Path(__file__).resolve().parents[1]
CLONE = WS / "tmp-run2" / "platform"


def git_bash_bin():
    c = [pathlib.Path.home() / "AppData" / "Local" / "Programs" / "Git" / "usr" / "bin"]
    return next((p for p in c if (p / "sh.exe").is_file()), None)


def main():
    with tempfile.TemporaryDirectory(prefix="t41-dbg-") as td:
        proc = subprocess.run(["git", "archive", "--format=tar", "HEAD"],
                              cwd=str(CLONE), capture_output=True)
        assert proc.returncode == 0
        import io
        import tarfile
        dest = pathlib.Path(td) / "head"
        dest.mkdir()
        with tarfile.open(fileobj=io.BytesIO(proc.stdout)) as b:
            b.extractall(str(dest), filter="data")
        env = {k: os.environ[k] for k in
               ("PATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "USERPROFILE",
                "HOMEDRIVE", "HOMEPATH", "TEMP", "TMP") if k in os.environ}
        env["SIGNET_PLATFORM_REPO"] = str(dest)
        env["SIGNET_STATE_REPO"] = str(WS.parents[1] / "signet-dev-state")
        env["PYTHONUTF8"] = "1"
        b = git_bash_bin()
        if b:
            env["PATH"] = str(b) + os.pathsep + env["PATH"]
        for mod in ("tests.test_t40_signet_legacy_parity",
                    "tests.test_t40_signet_orchestration_parity"):
            r = subprocess.run([sys.executable, "-X", "utf8", "-m", "unittest", "-v", mod],
                               cwd=str(dest), env=env, capture_output=True,
                               text=True, encoding="utf-8", errors="replace", timeout=400)
            print("=====", mod, "rc=", r.returncode)
            print((r.stderr or "")[-2500:])
    return 0


if __name__ == "__main__":
    sys.exit(main())
