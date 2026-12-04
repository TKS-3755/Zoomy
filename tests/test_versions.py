"""One number per product, written everywhere it appears: this test fails when the places disagree.
Zoomy (the compiler): VERSION in zoomy.py = --version = the title of README.md = the newest 'Zoomy x.y' entry of CHANGELOG.md.
APEX-Z (the engine): the header and console banner of Apex-Z.zmy, its UCI name, its README.txt, the docs/APEX-Z.md section and the
newest 'APEX-Z x.y' entry of CHANGELOG.md.  Comments in the code that say 'Zoomy x.y' may not name a version newer than the compiler."""
import os, re, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda *p: open(os.path.join(root, *p), encoding="utf-8").read()
eng = ("examples", "Zoomy Chess Engines", "Apex Z")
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
src = rd(*eng, "Apex-Z.zmy")
ev = re.search(r"APEX-Z\s+- v(\d+\.\d+) : NATIVE", src).group(1)
check("engine UCI name", re.search(r'id name APEX-Z (\S+)"', src).group(1), ev)
check("engine console banner", re.search(r"APEX-Z \(v(\d+\.\d+)\) : CHESS ENGINE", src).group(1), ev)
check("engine README.txt", re.match(r"APEX-Z (\S+)", rd(*eng, "README.txt")).group(1), ev)
check("docs/APEX-Z.md section", re.search(r"## APEX-Z chess engine\s+v(\d+\.\d+)", rd("docs", "APEX-Z.md")).group(1), ev)
check("CHANGELOG newest APEX-Z entry", re.search(r"^## APEX-Z (\d+\.\d+)", log, re.M).group(1), ev)
print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
