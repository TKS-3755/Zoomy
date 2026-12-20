#!/usr/bin/env python3
"""test_magicdiv.py: dividing by a constant (n / 7, n mod 1000003, remainder of n divided by 641) is a multiply by the reciprocal in
native integer code.  For many constants and many values (random 64-bit patterns and the edges of the range) the constant path must
give exactly what the hardware divide (a variable divisor) gives."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
CONSTS = [3, 5, 6, 7, 9, 10, 11, 12, 13, 25, 60, 100, 127, 129, 255, 257, 641, 1000, 4095, 10007, 65537, 1000003, 999999937, 2147483647, 6561]
EDGES = ["-9223372036854775807 - 1", "9223372036854775807", "0", "1", "-1", "{c}", "-{c}", "{c} - 1", "-{c} + 1", "{c} * 1000", "-{c} * 1000", "-9223372036854775807"]
out = ["from now on, use integers instead of floats", "Let numbers be called n, d, bad, q1, q2, r1, r2, m1, m2 and tested", "set bad, tested to 0", "action start:"]
for c in CONSTS:
    out += [f"    set d to {c}", "    set n to -9223372036854775807 - 1", "    repeat 300 times:", "        Structurally,",
            "            set n to n * 6364136223846793005 + 1442695040888963407"]
    block = [f"set q1 to n / {c} and q2 to n / d", f"set r1 to n mod {c} and r2 to n mod d",
             f"set m1 to remainder of n divided by {c} and m2 to remainder of n divided by d", "add 1 to tested",
             "if q1 is not q2 or r1 is not r2 or m1 is not m2:", "    add 1 to bad"]
    out += ["        " + b for b in block]
    for e in EDGES:
        out.append(f"    set n to {e.format(c=c)}")
        out += ["    " + b for b in block]
out.append('    print "tested ", tested, " bad ", bad')
with tempfile.TemporaryDirectory() as t:
    p = os.path.join(t, "dv.zmy"); open(p, "w").write("\n".join(out) + "\n")
    fails = 0
    for flags in (["--ints", "--regs"], ["--ints"]):
        exe = os.path.join(t, "dv")
        r = subprocess.run([sys.executable, ZOOMY, p, "-o", exe] + flags, capture_output=True, text=True, cwd=t)
        if r.returncode != 0:
            print("FAIL compile", flags, r.stdout + r.stderr); fails += 1; continue
        res = subprocess.run([exe], capture_output=True, text=True).stdout.strip()
        ok = res.endswith("bad 0") and res.startswith("tested ")
        print(("PASS " if ok else "FAIL ") + " ".join(flags) + ": " + res)
        fails += 0 if ok else 1
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
