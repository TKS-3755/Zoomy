"""Zoomy 8.2 and 8.3 compiler speedups must not change results: recursive functions (variables saved only while live), tiny-function
inlining, leaf-function registers and removed bounds checks, dropped dead stores and a reordered function layout give the same answer as the Python backend and as ZOOMY_NO_* builds."""
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__))
root = os.path.dirname(here)
src = os.path.join(here, "recursion_live.zmy")
fails = 0
def run(cmd, env=None):
    return subprocess.run(cmd, capture_output=True, text=True, env={**os.environ, **(env or {})}, timeout=120)
want = run([sys.executable, os.path.join(root, "zoomy.py"), src, "--python", "--run"]).stdout.strip()
with tempfile.TemporaryDirectory() as d:
    for label, env in (("default", {}), ("no live save", {"ZOOMY_NO_LIVESAVE": "1"}), ("no inline", {"ZOOMY_NO_INLINE": "1"}), ("no leaf callee regs", {"ZOOMY_NO_LEAFCALLEE": "1"}),
                       ("no dead stores", {"ZOOMY_NO_DSE": "1"}), ("functions in reverse order", {"ZOOMY_LAYOUT": ":reverse"})):
        exe = os.path.join(d, "r")
        c = run([sys.executable, os.path.join(root, "zoomy.py"), src, "--native", "-o", exe], env)
        got = run([exe]).stdout.strip() if c.returncode == 0 else "compile failed: " + c.stdout[-200:]
        ok = got == want and want != ""
        print(("PASS " if ok else "FAIL ") + label + ("" if ok else f": {got!r} != {want!r}"))
        fails += not ok
    sizes = {}                                    # Zoomy 8.3: dropping dead stores must make the program smaller, never larger
    for label, env in (("dse", {}), ("nodse", {"ZOOMY_NO_DSE": "1"})):
        exe = os.path.join(d, "s")
        run([sys.executable, os.path.join(root, "zoomy.py"), src, "--native", "-o", exe], env)
        sizes[label] = os.path.getsize(exe)
    ok = sizes["dse"] < sizes["nodse"]
    print(("PASS " if ok else "FAIL ") + f"dead stores shrink the program ({sizes['nodse']} -> {sizes['dse']} bytes)")
    fails += not ok
    hot = os.path.join(d, "hot.txt")                # --layout FILE: the named function goes first; unknown names are ignored
    open(hot, "w").write("# hottest first\nno_such_function\n" + "\n".join(sorted({w for l in open(src) for w in l.replace(",", " ").split() if w.isidentifier()})) + "\n")
    exe = os.path.join(d, "l")
    c = run([sys.executable, os.path.join(root, "zoomy.py"), src, "--native", "--layout", hot, "-o", exe])
    got = run([exe]).stdout.strip() if c.returncode == 0 else "compile failed: " + c.stdout[-200:]
    ok = got == want and want != ""
    print(("PASS " if ok else "FAIL ") + "--layout FILE" + ("" if ok else f": {got!r} != {want!r}"))
    fails += not ok
print(f"\n{fails} failure(s)")
sys.exit(1 if fails else 0)
