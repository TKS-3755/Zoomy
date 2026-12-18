"""text, lists and tables on the WebAssembly backend: every program in tests/heap_cases is built with --wasm and run under Node.js;
the output and the exit code must equal the Python backend's (the reference).  The programs go through the same rewrite
(zoomy_heap.py) as the native build, with a 4,000,000 slot heap by default; the second round collects at every safe point."""
import glob, os, shutil, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Z = [sys.executable, os.path.join(HERE, "zoomy.py")]
NODE = shutil.which("node")
fails = 0


def check(name, ok, info=""):
    global fails
    if not ok:
        fails += 1
        print("FAIL", name, str(info)[:600])


if not NODE:
    print("Node.js is not installed: skipping the WebAssembly heap tests")
    print("0 failure(s)")
    sys.exit(0)
quick = "--quick" in sys.argv
with tempfile.TemporaryDirectory() as d:
    for path in sorted(glob.glob(os.path.join(HERE, "tests", "heap_cases", "*.zmy"))):
        name = os.path.basename(path)[:-4]
        inp = path[:-4] + ".in"
        data = open(inp, "rb").read() if os.path.exists(inp) else b""
        ref = subprocess.run(Z + [path, "--python", "--run"], input=data, capture_output=True, cwd=d, env={**os.environ, "ZOOMY_NO_HEAP": "1"})
        want = b"\n".join(l for l in ref.stdout.split(b"\n") if not l.startswith(b"[Success]"))
        wasm = os.path.join(d, name + ".wasm")
        for stress in ((False,) if quick else (False, True)):
            tag = name + (" (collect at every safe point)" if stress else "")
            b = subprocess.run(Z + [path, "--wasm", "-o", wasm], capture_output=True, text=True, cwd=d,
                               env={**os.environ, **({"ZOOMY_GC_STRESS": "1"} if stress else {})})
            if "[Success]" not in b.stdout:
                check(tag + " builds for WebAssembly", False, b.stdout + b.stderr)
                continue
            out = subprocess.run([NODE, os.path.join(HERE, "zoomy_wasm_host.js"), wasm], input=data, capture_output=True, cwd=d)
            check(tag + " output", out.stdout == want, "wasm %r\npython %r" % (out.stdout[-300:], want[-300:]))
            check(tag + " exit code", out.returncode == ref.returncode, (out.returncode, ref.returncode, out.stderr))
    # --heap-slots: a bigger and a smaller heap both build and run; the module's memory follows the heap
    src = os.path.join(d, "h.zmy")
    open(src, "w").write('Let a string be called s\nset s to "abc"\nprint s, s\n')
    for slots in ("1000000", "4000000", "20000000", "200000000"):
        wasm = os.path.join(d, "h%s.wasm" % slots)
        b = subprocess.run(Z + [src, "--wasm", "--heap-slots", slots, "-o", wasm], capture_output=True, text=True, cwd=d)
        out = subprocess.run([NODE, os.path.join(HERE, "zoomy_wasm_host.js"), wasm], capture_output=True, cwd=d)
        check("heap-slots " + slots, out.stdout == b"abcabc\n" and out.returncode == 0, (b.stdout, out.stdout, out.stderr))
print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
