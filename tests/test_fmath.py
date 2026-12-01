#!/usr/bin/env python3
"""Native sine / cosine / tangent / arctangent / natural log / exp (zoomy_fmath.zmy, added automatically to float programs that the
native compiler can take): accuracy against Python's math module, and the Python backend still uses math directly."""
import math, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
src = os.path.join(HERE, "fmath_acc.zmy")
tmp = tempfile.mkdtemp()
exe = os.path.join(tmp, "acc")
r = subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), src, "--native", "-o", exe], capture_output=True, text=True)
fails = 0
if r.returncode != 0:
    print("FAIL native build:", (r.stdout + r.stderr).strip()[-300:]); sys.exit(1)
out = subprocess.run([exe], capture_output=True, text=True).stdout.split()
vals = [float(t) for t in out]
if len(vals) != 3000 * 6:
    print("FAIL expected 18000 numbers, got", len(vals)); sys.exit(1)
worst = [0.0] * 6
for i in range(3000):
    x = i * 0.0137 - 20.0; z = (i + 1) * 0.37; w = x / 4.0
    ref = [(math.sin(x), 1e14), (math.cos(x), 1e14), (math.tan(x), 1e11), (math.atan(x * 3.0), 1e14), (math.log(z), 1e14), (math.exp(w), 1e12)]
    for k, (e, sc) in enumerate(ref):
        got = vals[i * 6 + k] / sc
        err = abs(got - e) / max(abs(e), 1.0)
        worst[k] = max(worst[k], err)
names = ["sin", "cos", "tan", "atan", "ln", "exp"]
LIMIT = 6e-16
for n, wv in zip(names, worst):
    ok = wv < LIMIT
    print("%-4s worst error %.2e (limit %.0e) %s" % (n, wv, LIMIT, "ok" if ok else "FAIL"))
    fails += not ok
# special values and the Python backend (which keeps Python's math functions)
sp = os.path.join(tmp, "sp.zmy")
open(sp, "w").write("Let a number be called a\naction start:\n    set a to natural log of 0.0\n    print a\n    set a to natural log of -1.0\n    print a\n    set a to exp of 800.0\n    print a\n    set a to exp of -800.0\n    print a\n    set a to arctangent of 1e300\n    print a\n")
nat = os.path.join(tmp, "sp"); subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), sp, "--native", "-o", nat], capture_output=True)
got = subprocess.run([nat], capture_output=True, text=True).stdout.split()
want = ["-inf", "nan", "inf", "0", "1.570796"]
for g, w in zip(got, want):
    if g.lower() != w: fails += 1; print("FAIL special value: got", g, "expected", w)
py = subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), src, "--python", "--run"], capture_output=True, text=True).stdout.split()
if len(py) != len(vals) or max(abs(float(a) - b) / max(abs(b), 1.0) for a, b in zip(py, vals)) > 1e-11:
    fails += 1; print("FAIL native and Python backends differ")
print("%d failures (native float math)" % fails); sys.exit(1 if fails else 0)
