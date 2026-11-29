#!/usr/bin/env python3
"""test_vector.py: 'vector ...' statements give the same numbers natively (AVX2) and in the Python backend."""
import subprocess, sys, os, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
src = os.path.join(HERE, "vec_demo.zmy"); tmp = tempfile.mkdtemp(prefix="zvec")
z = lambda *a: subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py")] + list(a), capture_output=True, text=True, cwd=tmp)
n = os.path.join(tmp, "nat"); py = os.path.join(tmp, "p.py")
assert z(src, "--native", "-o", n).returncode == 0
assert z(src, "-o", py).returncode == 0
a = subprocess.run([n], capture_output=True, text=True).stdout
b = subprocess.run([sys.executable, py], capture_output=True, text=True).stdout
asm = z(src, "--native", "--asm").stdout
ok = a == b and a.strip() != "" and "vpaddq" in asm
# a function's own variable named like a global must be the one used as the first slot
src2 = os.path.join(HERE, "vec_local.zmy"); n2 = os.path.join(tmp, "nat2"); py2 = os.path.join(tmp, "p2.py")
assert z(src2, "--native", "-o", n2).returncode == 0 and z(src2, "-o", py2).returncode == 0
a2 = subprocess.run([n2], capture_output=True, text=True).stdout; b2 = subprocess.run([sys.executable, py2], capture_output=True, text=True).stdout
ok = ok and a2 == b2 and a2.strip() != ""
# vector multiply (vpmuldq): negative and large 32-bit factors, same as the Python backend
src3 = os.path.join(HERE, "vec_mul.zmy"); n3 = os.path.join(tmp, "nat3"); py3 = os.path.join(tmp, "p3.py")
assert z(src3, "--native", "-o", n3).returncode == 0 and z(src3, "-o", py3).returncode == 0
a3 = subprocess.run([n3], capture_output=True, text=True).stdout; b3 = subprocess.run([sys.executable, py3], capture_output=True, text=True).stdout
ok = ok and a3 == b3 and a3.strip() != "" and "vpmuldq" in z(src3, "--native", "--asm").stdout
# vector dot (vpmuldq + vpaddq loop)
src4 = os.path.join(HERE, "vec_dot.zmy"); n4 = os.path.join(tmp, "nat4"); py4 = os.path.join(tmp, "p4.py")
assert z(src4, "--native", "-o", n4).returncode == 0 and z(src4, "-o", py4).returncode == 0
a4 = subprocess.run([n4], capture_output=True, text=True).stdout; b4 = subprocess.run([sys.executable, py4], capture_output=True, text=True).stdout
ok = ok and a4 == b4 and a4.split() == ["-177407008", "-24333544", "-3009188", "-66898148"] and "vpmuldq" in z(src4, "--native", "--asm").stdout
print("vector test:", "ok" if ok else "FAILED"); sys.exit(0 if ok else 1)
