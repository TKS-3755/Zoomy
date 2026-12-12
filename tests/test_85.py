#!/usr/bin/env python3
"""Zoomy 8.5: chained 'and' in declarations, native array-literal assignment, the plural-name hint and brace-safe suggestions."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
def run(source, *flags):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "a.zmy"); open(p, "w").write(source)
        b = subprocess.run([sys.executable, ZOOMY, p, "-o", os.path.join(t, "a")] + list(flags), capture_output=True, text=True)
        if b.returncode: return b.returncode, b.stdout + b.stderr
        exe = os.path.join(t, "a"); cmd = [sys.executable, exe] if "Python program" in b.stdout else [exe]
        r = subprocess.run(cmd, capture_output=True, text=True); return 0, b.stdout + r.stdout + r.stderr
fails = 0
def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok: fails += 1; print("   ", why[-300:])
code, out = run('Let numbers be called a and b and c\nset a to 1\nset b to 2\nset c to 3\nprint "{a} {b} {c}"\n')
check("declaration with chained and", code == 0 and "1 2 3" in out, out)
code, out = run('Create an array named xs with 3 slots\nset xs to 5, 6, 7\nprint "{item 0 of xs} {item 2 of xs}"\n', "--native")
check("native array literal", code == 0 and "ELF" in out and "5 7" in out, out)
code, out = run('define f with sides:\n    give back sides mod 2\nprint f(3)\n')
check("plural-name hint", code != 0 and "ends in s" in out, out)
code, out = run('Let a number be called total\nset total to 1\nprint "{rounded total to 2 palces}"\n')
check("suggestion keeps braces balanced", "{rounded total to 2 places" not in out.split("Did you mean")[-1] or out.count("{") == out.count("}") , out)
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
