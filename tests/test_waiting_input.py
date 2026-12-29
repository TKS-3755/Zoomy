#!/usr/bin/env python3
"""test_waiting_input.py: 'read the waiting input into n' is 1 when a byte of standard input can be read now without waiting
(or the input has ended) and 0 otherwise. Native, Python and (when Node is installed) WebAssembly builds."""
import os, shutil, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__)); ZOOMY = os.path.join(os.path.dirname(HERE), "zoomy.py")
fails = 0


def check(label, ok, why=""):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails += 1
        print("   ", why[-500:])


SRC = "from now on, use integers instead of floats\nLet numbers be called w and i\nread the waiting input into w\nprint w\nset i to 0\nwhile w is 0 and i is less than 400000000:\n    add 1 to i\n    read the waiting input into w\nprint w\nread the next byte into i\nset w to 0\nset i to 0\nwhile w is 0 and i is less than 400000000:\n    add 1 to i\n    read the waiting input into w\nprint w\n"
with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "p.zmy")
    open(src, "w").write(SRC)
    burst = os.path.join(tmp, "b.zmy")
    open(burst, "w").write("from now on, use integers instead of floats\nLet numbers be called b and w\nread the next byte into b\nprint b\nread the waiting input into w\nprint w\n")
    builds = [("native", ["--native"], "p", []), ("python", [], "p.py", [sys.executable])]
    if shutil.which("node"):
        builds.append(("wasm", ["--wasm"], "p.wasm", ["node", os.path.join(os.path.dirname(HERE), "zoomy_wasm_host.js")]))
    else:
        print("SKIP wasm: Node.js is not installed")
    for label, flag, out, run in builds:
        exe = os.path.join(tmp, out)
        r = subprocess.run([sys.executable, ZOOMY, src] + flag + ["-o", exe], capture_output=True, text=True)
        check(f"{label}: the program builds", r.returncode == 0, r.stdout + r.stderr)
        cmd = run + [exe]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        time.sleep(0.3)
        p.stdin.write("x")
        p.stdin.flush()
        time.sleep(0.3)
        p.stdin.close()
        o = p.communicate()[0].split()
        # the first answer is 0 or 1 (a race with the writer); after the byte arrived it is 1; at the end of the input (EOF) it is 1
        check(f"{label}: waiting input is seen after a byte arrives", len(o) == 3 and o[1] == "1", str(o))
        check(f"{label}: waiting input at the end of the input", len(o) == 3 and o[2] == "1", str(o))
        q = subprocess.run(cmd, stdin=subprocess.DEVNULL, capture_output=True, text=True)
        check(f"{label}: a closed input counts as ready", q.stdout.split()[:1] == ["1"], q.stdout)
        with open(src) as f:                                    # a file as standard input is always ready
            q = subprocess.run(cmd, stdin=f, capture_output=True, text=True)
        check(f"{label}: a file counts as ready", q.stdout.split()[:1] == ["1"], q.stdout)
        # several bytes sent in one burst: after the first is read, the rest still count as waiting while the input stays open
        exe2 = os.path.join(tmp, "b" + out)
        r = subprocess.run([sys.executable, ZOOMY, burst] + flag + ["-o", exe2], capture_output=True, text=True)
        check(f"{label}: the burst program builds", r.returncode == 0, r.stdout + r.stderr)
        p = subprocess.Popen(run + [exe2], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        p.stdin.write("ab\n")
        p.stdin.flush()
        time.sleep(0.5)
        o = p.communicate()[0].split()
        check(f"{label}: bytes already buffered count as waiting", o == ["97", "1"], str(o))
print(f"{fails} failure(s)")
sys.exit(1 if fails else 0)
