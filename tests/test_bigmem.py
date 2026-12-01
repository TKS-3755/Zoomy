"""Arrays larger than the 4 MB stack frame: native (spilled to mmap) must equal the Python backend."""
import os, subprocess, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = """Create an array named big with 5000000 slots
Create an array named small with 10 slots
Create numbers named i and total
Let i be 0
while i is below 5000000:
    set item i of big to i
    Let i be i + 1
Let i be 0
Let total be 0
while i is below 5000000:
    Let total be total + item i of big
    Let i be i + 1
set item 3 of small to 7
print total
print item 3 of small
print item 4999999 of big
"""
d = tempfile.mkdtemp()
p = os.path.join(d, "big.zmy"); open(p, "w").write(SRC)
out = {}
for name, tgt in (("native", os.path.join(d, "big")), ("python", os.path.join(d, "big.py"))):
    r = subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), p, "-o", tgt], capture_output=True, text=True)
    cmd = [tgt] if name == "native" else [sys.executable, tgt]
    out[name] = subprocess.run(cmd, capture_output=True, text=True).stdout
fail = 0
if out["native"] != out["python"] or not out["native"].startswith("12499997500000"):
    fail = 1; print(out)
print(f"{fail} failures (big arrays)")
