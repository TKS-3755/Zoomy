#!/usr/bin/env python3
"""test_hygiene.py: two things that went wrong quietly before 8.8.
  1. building with ZOOMY_HEAP_SLOTS or ZOOMY_GC_STRESS wrote copies of the heap library to the temp folder and never removed them
  2. `include X as m` renames the library's top-level names in its text; a name that is also a word of the language
     (result, number, print ...) broke the library with a confusing parse error; it is now refused with a clear message"""
import glob, os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
fails = 0


def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails += 1
        print("   ", why[-500:])


def build(path, out, env=None):
    e = dict(os.environ, **(env or {}))
    r = subprocess.run([sys.executable, ZOOMY, path, "--native", "-o", out], capture_output=True, text=True, env=e, timeout=300)
    return r.returncode, r.stdout + r.stderr


with tempfile.TemporaryDirectory() as tmp:
    tmpdir = tempfile.gettempdir()
    prog = os.path.join(tmp, "p.zmy")
    open(prog, "w").write('define greet with name:\n    give back "Hello, {name}!"\nprint greet("x")\n')
    for label, env in (("a custom heap size", {"ZOOMY_HEAP_SLOTS": "2000000"}),
                       ("garbage collection at every safe point", {"ZOOMY_GC_STRESS": "1"})):
        before = set(glob.glob(os.path.join(tmpdir, "tmp*.zmy")))
        rc, out = build(prog, os.path.join(tmp, "p"), env)
        left = set(glob.glob(os.path.join(tmpdir, "tmp*.zmy"))) - before
        check(f"{label}: the build works", rc == 0 and "[Success]" in out, out)
        check(f"{label}: no temporary library file is left behind", not left, str(left))
        for f in left:
            os.remove(f)

    lib = os.path.join(tmp, "lib.zmy")
    main = os.path.join(tmp, "main.zmy")
    open(main, "w").write('include "lib" as m\nprint 1\n')
    for name in ("result", "number", "print"):
        open(lib, "w").write(f"Let a number be called {name}\n")
        rc, out = build(main, os.path.join(tmp, "m"))
        check(f"an included name that is a language word ('{name}') is refused clearly",
              rc != 0 and f"'{name}' is also a word of the language" in out and "give it another name" in out, out)
    open(lib, "w").write("Let a number be called total\ndefine add_up with a and b:\n    Let a number be called s\n    calculate a + b and store the result in s\n    give back s\n")
    open(main, "w").write('include "lib" as m\nprint m\'s add_up(2, 3)\n')
    rc, out = build(main, os.path.join(tmp, "m"))
    check("an ordinary library still includes with an alias", rc == 0 and "[Success]" in out, out)

print("\n%d failure(s)" % fails)
sys.exit(1 if fails else 0)
