"""One number per product, written everywhere it appears: this test fails when the places disagree.
Zoomy (the compiler): VERSION in zoomy.py = --version = the title of README.md = the newest 'Zoomy x.y' entry of CHANGELOG.md.
(APEX-Z, the chess engine, has its own repository and version: github.com/TKS-3755/Apex-Z.)  Comments in the code that say 'Zoomy x.y' may not name a version newer than the compiler."""
import os, re, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda *p: open(os.path.join(root, *p), encoding="utf-8").read()
fails = []
def check(what, got, want):
    ok = got == want
    print(("PASS " if ok else "FAIL ") + what + ("" if ok else f": found {got!r}, expected {want!r}"))
    if not ok:
        fails.append(what)
ver = re.search(r'^VERSION = "([^"]+)"', rd("zoomy.py"), re.M).group(1)
out = subprocess.run([sys.executable, os.path.join(root, "zoomy.py"), "--version"], capture_output=True, text=True).stdout.strip()
check("zoomy.py --version", out, f"Zoomy {ver}")
check("README.md title", (re.search(r"^# Zoomy (\S+)", rd("README.md"), re.M) or [0, None])[1], ver)
check("README.md badge", (re.search(r"badge/Zoomy-(\d+\.\d+)-", rd("README.md")) or [0, None])[1], ver)
log = rd("CHANGELOG.md")
check("CHANGELOG newest Zoomy entry", re.search(r"^## Zoomy (\d+\.\d+)", log, re.M).group(1), ver)
key = lambda v: tuple(int(x) for x in v.split("."))
newer = []
for f in ("zoomy.py", "zoomy_py.py", "zoomy_runtime.py", "zoomy_wasm.py", "zoomy_heap.py"):
    for m in re.finditer(r"Zoomy (\d+\.\d+)", rd(f)):
        if key(m.group(1)) > key(ver):
            newer.append((f, m.group(1)))
check("no comment names a version newer than the compiler", newer, [])
print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
