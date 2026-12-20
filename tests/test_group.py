#!/usr/bin/env python3
"""test_group.py: grouped commands (Zoomy 8.7) give the same answer on the Python, native and WebAssembly backends:
  set a, b and c to 0          one value for every name (evaluated once)
  set a, b to 1, 2             one value for each name, all read before any is changed (set a, b to b, a swaps)
  swap a and b                 swap items 1 and 3 of scores
  add 1 to a, b and c          increase a, b and c by 2        (commas as well as 'and')
  append 1, 2, 3 to scores     read a, b and c
and the mistakes get a plain message."""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
fails = 0


def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails += 1
        print("   ", why[-500:])


HEAD = "Let numbers be called a, b, c and d\nCreate an array named scores\nCreate an array named L\n"
CASES = [
    ("one value for every name", HEAD + "action start:\n    set a, b and c to 7\n    set d to 1\n    print a, \" \", b, \" \", c, \" \", d\n", "7 7 7 1\n", ""),
    ("'and' only", HEAD + "action start:\n    set a and b and c to 4\n    print a, b, c\n", "444\n", ""),
    ("the value may use the names", HEAD + "action start:\n    set a to 5\n    set a, b to a + 1\n    print a, \" \", b\n", "6 6\n", ""),
    ("one value for each name", HEAD + "action start:\n    set a, b and c to 1, 2, 3\n    print a, b, c\n", "123\n", ""),
    ("values are read before any is changed (swap)", HEAD + "action start:\n    set a, b to 3, 4\n    set a, b to b, a\n    print a, \" \", b\n", "4 3\n", ""),
    ("rotation of three", HEAD + "action start:\n    set a, b, c to 1, 2, 3\n    set a, b, c to b, c, a\n    print a, b, c\n", "231\n", ""),
    ("a chain that needs an order but no copy", HEAD + "action start:\n    set a, b, c to 1, 2, 3\n    set a, b, c to b, c, 9\n    print a, b, c\n", "239\n", ""),
    ("fibonacci step", HEAD + "action start:\n    set a, b to 0, 1\n    repeat 10 times:\n        set a, b to b, a + b\n    print a\n", "55\n", ""),
    ("swap", HEAD + "action start:\n    set a to 1 and b to 2\n    swap a and b\n    print a, b\n", "21\n", ""),
    ("swap with", HEAD + "action start:\n    set a, b to 8, 9\n    swap a with b\n    print a, b\n", "98\n", ""),
    ("swap items", HEAD + "action start:\n    append 10, 20, 30 to scores\n    swap items 0 and 2 of scores\n    print item 0 of scores, \" \", item 1 of scores, \" \", item 2 of scores\n", "30 20 10\n", ""),
    ("swap two places", HEAD + "action start:\n    append 5, 6 to scores\n    swap item 0 of scores and item 1 of scores\n    print item 0 of scores, item 1 of scores\n", "65\n", ""),
    ("swap only when asked", HEAD + "action start:\n    set a, b to 9, 2\n    swap a and b if a is greater than b\n    print a, b\n    swap a and b if a is greater than b\n    print a, b\n", "29\n29\n", ""),
    ("swap in a loop and a function (bubble sort)",
     HEAD + "define sort_scores with n:\n    for pass from 1 to n:\n        for i from 0 to n - 2:\n            if item i of scores is greater than item i + 1 of scores:\n"
            "                swap items i and i + 1 of scores\n"
            "action start:\n    append 5, 3, 9, 1, 7, 2 to scores\n    call sort_scores with 6\n"
            "    for i from 0 to 5:\n        print item i of scores, \" \"\n", "1 \n2 \n3 \n5 \n7 \n9 \n", ""),
    ("several adds", HEAD + "action start:\n    set a, b and c to 1\n    add 2 to a, b and c\n    increase a, b by 10\n    print a, \" \", b, \" \", c\n", "13 13 3\n", ""),
    ("several multiplies", HEAD + "action start:\n    set a, b and c to 2\n    multiply a, b and c by 5\n    double a and b\n    print a, \" \", b, \" \", c\n", "20 20 10\n", ""),
    ("append several", HEAD + "action start:\n    append 1, 2, 3 to scores\n    append 4 to scores\n    print length of scores\n", "4\n", ""),
    ("read several", HEAD + "action start:\n    read a, b and c\n    print c, \" \", b, \" \", a\n", "30 20 10\n", "10 20 30\n"),
    ("declare and fill several names", "action start:\n    Let numbers be called p, q and r and set them all to 3\n    add 1 to p\n    print p, q, r\n", "433\n", ""),
    ("declare and fill, names listed", "action start:\n    Create numbers named p and q and set p, q to 2, 5\n    print p, q\n", "25\n", ""),
    ("grouped set in a pipeline", HEAD + "action start:\n    set a, b to 1, 2 and c to 3\n    print a, b, c\n", "123\n", ""),
    ("grouped set keeps the pipeline", HEAD + "action start:\n    set a, b and c to 5 and d to 6\n    print a, b, c, d\n", "5556\n", ""),
]
with tempfile.TemporaryDirectory() as t:
    for label, src, want, stdin in CASES:
        p = os.path.join(t, "case.zmy"); open(p, "w").write(src)
        for flag in ("--python", "--native", "--wasm"):
            r = subprocess.run([sys.executable, ZOOMY, p, flag, "--run"], capture_output=True, text=True, cwd=t, input=stdin)
            out = r.stdout.replace("\r", "")
            if out.startswith("[Success]"):
                out = out.split("\n", 1)[1]
            check(f"{flag[2:]:7s} {label}", out == want, f"got {out!r} want {want!r} {r.stderr}")

    # text and lists swap on the Python and native backends too (the hidden variable takes any kind of value)
    TEXTS = [("text", 'Let a text be called first\nLet a text be called second\naction start:\n    set first, second to "ant", "bee"\n    swap first and second\n    print first, " ", second\n', "bee ant\n"),
             ("flags", 'Let a flag be called fast\nLet a flag be called slow\naction start:\n    set fast to true and slow to false\n    swap fast and slow\n    print fast, " ", slow\n', "no yes\n")]
    for label, src, want in TEXTS:
        p = os.path.join(t, "text.zmy"); open(p, "w").write(src)
        for flag in ("--python", "--native"):
            r = subprocess.run([sys.executable, ZOOMY, p, flag, "--run"], capture_output=True, text=True, cwd=t)
            out = r.stdout.replace("\r", "")
            if out.startswith("[Success]"):
                out = out.split("\n", 1)[1]
            check(f"{flag[2:]:7s} swap {label}", out.lower() == want.lower(), f"got {out!r} want {want!r} {r.stderr}")

    p = os.path.join(t, "once.zmy")
    open(p, "w").write(HEAD + "action start:\n    set a, b to random between 1 and 1000000\n    if a is b:\n        print \"same\"\n    else:\n        print \"different\"\n")
    r = subprocess.run([sys.executable, ZOOMY, p, "--python", "--run"], capture_output=True, text=True, cwd=t)
    check("python  one random value goes to every name", r.stdout.strip().endswith("same"), r.stdout + r.stderr)

    BAD = [("a name twice", HEAD + "action start:\n    set a, a to 1, 2\n", "twice"),
           ("two names, three values", HEAD + "action start:\n    set a, b to 1, 2, 3\n", "values"),
           ("swap with nothing", HEAD + "action start:\n    swap a\n", "swap"),
           ("a name that does not exist", HEAD + "action start:\n    set a, zzz to 1\n", "zzz")]
    for label, src, word in BAD:
        p = os.path.join(t, "bad.zmy"); open(p, "w").write(src)
        r = subprocess.run([sys.executable, ZOOMY, p, "--python", "-o", os.path.join(t, "bad.py")], capture_output=True, text=True, cwd=t)
        msg = (r.stdout + r.stderr).strip()
        check(f"error: {label}", r.returncode != 0 and word in msg, msg)
        if r.returncode != 0:
            print("      ", msg.splitlines()[-1][:170])
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
