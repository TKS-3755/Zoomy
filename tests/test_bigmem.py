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

def build(src, *flags):
    q = os.path.join(d, "x.zmy"); open(q, "w").write(src)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), q, "--native", "-o", os.path.join(d, "x"), *flags], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr
def run_x():
    r = subprocess.run([os.path.join(d, "x")], capture_output=True, text=True); return r.stdout.split(), r.stderr
def expect(name, ok, info=""):
    global fail
    if not ok: fail += 1; print("FAIL", name, info)

# an array of 600,000,000 slots (4.8 GB of address space) only costs the pages it touches; its far end is reachable
rc, msg = build("Create an array named huge with 600000000 slots\nLet numbers be called i and n\naction start:\n    set n to 599999999\n    set item 0 of huge to 11\n    set item n of huge to 22\n    set item 300000000 of huge to 33\n    set i to 400000000\n    set item i of huge to 44\n    print item 0 of huge + item n of huge + item 300000000 of huge + item i of huge\n    print item 7 of huge\n")
expect("huge array builds", rc == 0, msg); out, err = run_x() if rc == 0 else ([], "")
expect("huge array values", out == ["110", "0"], (out, err))
# only the START of an array must be below 2 GB: a second array behind one of 2.4 GB is refused with a clear message
rc, msg = build("Create a shared array named a with 300000000 slots\nCreate a shared array named b with 10 slots\naction start:\n    set item 1 of b to 1\n    print item 1 of b\n")
expect("array behind 2 GB refused clearly", rc != 0 and "declare the biggest array last" in msg, msg)
# --heap-slots: a small heap still runs a loop that makes millions of short texts (the collector reclaims them) ...
TXT = "Let a text be called t\nLet a number be called i\naction start:\n    for i from 1 to 3000000:\n        set t to \"x\" + \"y\"\n    print \"done\"\n"
rc, msg = build(TXT, "--heap-slots", "1000000"); out, err = run_x() if rc == 0 else ([], "")
expect("small heap runs with the collector", rc == 0 and out == ["done"], (msg, out, err))
# ... and a list that really outgrows it stops with the 'out of memory' message, while the default heap holds it
LST = "Create a list named L\nLet a number be called i\naction start:\n    for i from 1 to 3000000:\n        append i to the L\n    print length of L\n"
rc, msg = build(LST, "--heap-slots", "1000000"); out, err = run_x() if rc == 0 else ([], "")
expect("small heap: list too big gives 'out of memory'", rc == 0 and "out of memory" in err, (msg, err))
rc, msg = build(LST); out, err = run_x() if rc == 0 else ([], "")
expect("default heap holds a 3,000,000 item list", out == ["3000000"], (msg, out, err))
rc, msg = build(LST, "--heap-slots", "12")
expect("bad --heap-slots refused", rc != 0 and "--heap-slots" in msg, msg)
print(f"{fail} failures (big arrays and heap size)")
