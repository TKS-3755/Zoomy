#!/usr/bin/env python3
"""test_rmw.py: two native code shapes for array items (integer mode).
  item K of A = (item K of A) op V      the key is worked out and checked once      (ZOOMY_NO_RMW=1 turns it off)
  X op item J of B                      the item goes straight into rcx, no push    (ZOOMY_NO_DIRECTLOAD=1 turns it off)
Each program is built with both switched on and both off; the output, the exit code and the error text must be identical,
including when an index is out of range."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
fails = 0


def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails += 1
        print("   ", why[-500:])


HEAD = "from now on, use integers instead of floats\nCreate an array named boards with 13 slots\nCreate an array named bits with 64 slots\nCreate an array named acc with 8 slots\n" \
       "Let numbers be called piece, sq, i, j, k, total, t and u\n"
PROGRAMS = {
    "xor with a computed key": HEAD + "set piece to -4 and sq to 9\nset item sq of bits to 1000\nbitwise xor item (piece + 6) of boards with item sq of bits\nbitwise xor item (piece + 6) of boards with item sq of bits\n"
                                      "bitwise xor item (piece + 6) of boards with item 5 of bits\nprint item 2 of boards\n",
    "or and and": HEAD + "set sq to 3 and piece to 2\nset item sq of bits to 255\nset item 4 of boards to 15\nbitwise or item (piece + 2) of boards with item sq of bits\n"
                         "bitwise and item (piece + 2) of boards with 7\nprint item 4 of boards\n",
    "add in a loop": HEAD + "for i from 0 to 100:\n    set item (i mod 8) of acc to item (i mod 8) of acc + i * 3\n    set j to i mod 64\n    set item j of bits to i\n    set item (i mod 8) of acc to item (i mod 8) of acc + item j of bits\nset total to 0\nfor k from 0 to 7:\n    add item k of acc to total\nprint total\n",
    "bit statements with items on the right": HEAD + "set sq to 12\nfor i from 0 to 63:\n    set item i of bits to i * 2654435761\nset t to 0\nfor i from 0 to 62:\n    set u to item i of bits + item (i + 1) of bits\n    bitwise xor t with item i of bits\n    bitwise or t with item (i + 1) of bits\nprint t, \" \", u, \" \", item sq of bits - item 3 of bits\n",
    "key in memory, in a register, constant": HEAD + "set i to 5\nset j to 60\nset t to item i of bits + item j of bits + item 7 of bits\nset item i of bits to t\nset u to item 9 of bits - item i of bits\nprint t, \" \", u\n",
    "out of range key (store)": HEAD + "set piece to 9\nbitwise xor item (piece + 6) of boards with 1\nprint \"unreachable\"\n",
    "out of range key (right operand, variable)": HEAD + "set i to 64\nset t to 5 + item i of bits\nprint \"unreachable\"\n",
    "out of range key (right operand, negative)": HEAD + "set i to 3 - 4\nset t to 5 + item i of bits\nprint \"unreachable\"\n",
    "out of range key (rmw add)": HEAD + "set i to 8\nset item (i + 0) of acc to item (i + 0) of acc + 1\nprint \"unreachable\"\n",
}
with tempfile.TemporaryDirectory() as t:
    def build(src, off, tag):
        exe = os.path.join(t, tag)
        env = dict(os.environ)
        if off:
            env.update(ZOOMY_NO_RMW="1", ZOOMY_NO_DIRECTLOAD="1")
        r = subprocess.run([sys.executable, ZOOMY, src, "--native", "-o", exe], capture_output=True, text=True, cwd=t, env=env)
        return exe if r.returncode == 0 else None, r.stdout + r.stderr

    for label, text in PROGRAMS.items():
        p = os.path.join(t, "p.zmy"); open(p, "w").write(text)
        (a, ea), (b, eb) = build(p, True, "off"), build(p, False, "on")
        if a is None or b is None:
            check(label, False, f"build failed: off {ea!r} on {eb!r}")
            continue
        ra = subprocess.run([a], capture_output=True, text=True); rb = subprocess.run([b], capture_output=True, text=True)
        same = (ra.returncode, ra.stdout, ra.stderr) == (rb.returncode, rb.stdout, rb.stderr)
        error_case = label.startswith("out of range")
        ok = same and (rb.returncode != 0 if error_case else rb.returncode == 0)
        check(f"{label}  ->  {(rb.stdout.strip() or rb.stderr.strip())[:50]!r} exit {rb.returncode}", ok, f"off {ra!r}\n on {rb!r}")
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
