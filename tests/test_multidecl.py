#!/usr/bin/env python3
"""test_multidecl.py: several names of one kind in one sentence ('Let a number be called a, b, c and d', 'Let there be a number called AB, BX',
'Create an array named xs, ys with 3 slots') and the older 'Let a number be called x and set x to 5' chaining give the expected result in the
Python backend and natively."""
import subprocess, sys, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); tmp = tempfile.mkdtemp(prefix="zmd")
z = lambda *a: subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py")] + list(a), capture_output=True, text=True, cwd=tmp)
CASES = [("multidecl.zmy", "12366775\nok\n"),
         ("multidecl_chain.zmy", "56\n7\n")]
open(os.path.join(HERE, "multidecl_chain.zmy"), "w").write("Create numbers called x and y, and set x to 5\nset y to x + 1\nprint x, y\nLet a number be called p and set p to 7\nprint p\n")
fails = 0
for name, want in CASES:
    src = os.path.join(HERE, name)
    py = os.path.join(tmp, name + ".py"); nat = os.path.join(tmp, name + ".bin")
    r1 = z(src, "-o", py); r2 = z(src, "--native", "-o", nat)
    got = [subprocess.run([sys.executable, py], capture_output=True, text=True).stdout if r1.returncode == 0 else "COMPILE " + r1.stderr,
           subprocess.run([nat], capture_output=True, text=True).stdout if r2.returncode == 0 else "COMPILE " + r2.stderr]
    for backend, g in zip(("python", "native"), got):
        if g != want:
            fails += 1; print("FAIL", name, backend, repr(g), "expected", repr(want))
BAD = ["Let a number be called a, 5\n", "Let a number be called a, b and c\n", "Let numbers be called a, b\n", "Let numbers be called a\n"]
for i, line in enumerate(BAD):
    open(os.path.join(tmp, "bad.zmy"), "w").write(line)
    r = z(os.path.join(tmp, "bad.zmy"), "-o", os.path.join(tmp, "bad.py"))
    if r.returncode == 0: fails += 1; print("FAIL bad line accepted:", line.strip())
    else: print("ok error:", (r.stdout + r.stderr).strip().splitlines()[-1][:150])
print(fails, "failure(s)"); sys.exit(1 if fails else 0)
