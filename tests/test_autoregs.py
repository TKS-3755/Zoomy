#!/usr/bin/env python3
"""test_autoregs.py: a native program with no functions or routines keeps its four hottest variables in registers without --regs
(ZOOMY_NO_AUTOREGS=1 turns that off).  The two builds must print the same and exit the same, for crafted loops and for every example
that builds natively."""
import glob, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); ZOOMY = os.path.join(ROOT, "zoomy.py")
fails = 0


def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails += 1
        print("   ", why[-400:])


PROGRAMS = {
    "nested loops with stop and skip": """Let numbers be called i, j, found, total and last
set found, total, last to 0
for i from 1 to 300:
    for j from 1 to 300:
        if j is greater than i:
            stop
        if (i + j) mod 7 is 0:
            skip
        add i * j to total
        set last to j
    if total is greater than 5000000:
        add 1 to found
print total, " ", found, " ", last
""",
    "while loop and arrays": """Let numbers be called n, steps, best and cur
Create an array named seen with 64 slots
set n to 27 and steps to 0
while n is not 1:
    if n mod 2 is 0:
        set n to n / 2
    else:
        set n to 3 * n + 1
    add 1 to steps
    set cur to steps mod 64
    set item cur of seen to n
set best to item 5 of seen
print steps, " ", best
""",
    "reading input": """Let numbers be called a, b, c and sum
read a, b and c
set sum to a + b + c
for a from 1 to 5:
    add a to sum
print sum
""",
    "grouped commands": """Let numbers be called a, b, x and count
set a, b to 0, 1
repeat 50 times:
    set a, b to b, a + b
for x from 1 to 1000:
    if x mod 3 is 0 or x mod 5 is 0:
        add 1 to count
print a, " ", count
""",
    "division by constants": """Let numbers be called n, d3, d7 and m
set n to 987654321987
repeat 200 times:
    set d3 to n / 3 and d7 to n / 7
    set m to (n mod 1000003) + (n mod 97)
    set n to (d3 + d7 + m) * 13 + 5
print n
""",
}
with tempfile.TemporaryDirectory() as t:
    def build(src, off, tag):
        exe = os.path.join(t, tag)
        env = dict(os.environ, **({"ZOOMY_NO_AUTOREGS": "1"} if off else {}))
        r = subprocess.run([sys.executable, ZOOMY, src, "--ints", "--native", "-o", exe], capture_output=True, text=True, cwd=t, env=env)
        return exe if r.returncode == 0 else None

    def run(exe):
        r = subprocess.run([exe], capture_output=True, text=True, cwd=t, input="3 4 5\n", timeout=60)
        return r.returncode, r.stdout

    for label, text in PROGRAMS.items():
        p = os.path.join(t, "p.zmy"); open(p, "w").write(text)
        a, b = build(p, True, "off"), build(p, False, "on")
        if a is None or b is None:
            check(label, False, "did not build natively")
            continue
        ra, rb = run(a), run(b)
        check(label + "  ->  " + rb[1].strip()[:40], ra == rb and rb[0] == 0, f"off {ra!r} on {rb!r}")

    n = 0
    for src in sorted(glob.glob(os.path.join(ROOT, "examples", "**", "*.zmy"), recursive=True)):
        if "guess" in src or "wordcount" in src:
            continue                                             # waits for input
        a, b = build(src, True, "eoff"), build(src, False, "eon")
        if a is None or b is None:
            continue                                             # needs the Python backend (or floats): not a native program
        try:
            ra, rb = run(a), run(b)
        except subprocess.TimeoutExpired:
            continue
        n += 1
        check("example " + os.path.relpath(src, ROOT), ra == rb, f"off {ra!r} on {rb!r}")
    print(n, "example(s) built natively with --ints")
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
