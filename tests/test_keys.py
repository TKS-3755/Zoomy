"""Real-time input (unreleased): `wait N seconds`, `read a key ... without waiting`, `turn on/off key mode`.

Native, Python and WebAssembly must agree on piped input. Key mode is checked on a real pseudo-terminal:
a key arrives with no Enter, and the terminal is given back after a normal exit and after a runtime error.
Big Numbers programs wait and read keys too. WebAssembly runs under Node.js (skipped without it)."""
import os, select, shutil, subprocess, sys, tempfile, termios, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
ZOOMY = os.path.join(root, "zoomy.py"); HOST = os.path.join(root, "zoomy_wasm_host.js")
NODE = shutil.which("node")
bad = 0
def fail(msg):
    global bad
    bad += 1; print("FAIL", msg)

def compile_to(src, backend, d, name):
    """build src for backend ('native', 'py' or 'wasm') into d; returns the command that runs it"""
    if backend == "py":
        out = os.path.join(d, name + ".py"); flags = ["--python"]
    elif backend == "wasm":
        out = os.path.join(d, name + ".wasm"); flags = ["--wasm"]
    else:
        out = os.path.join(d, name); flags = ["--native"]
    r = subprocess.run([sys.executable, ZOOMY, os.path.join(here, src), "-o", out] + flags, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"build failed for {src} ({backend}): {r.stdout}{r.stderr}")
    if backend == "py":
        return [sys.executable, out]
    if backend == "wasm":
        return ["node", HOST, out]
    return [out]

backends = ["native", "py"] + (["wasm"] if NODE else [])
if not NODE:
    print("note: Node.js not found, WebAssembly checks skipped")
d = tempfile.mkdtemp()

# 1. piped input: the same output on every backend, and the key reads never wait
expected = "waited long enough: yes\nkey 97\nkey 98\nkey -1\nkey -1\n"
for backend in backends:
    r = subprocess.run(compile_to("keys_demo.zmy", backend, d, "demo_" + backend), input="ab", capture_output=True, text=True, timeout=30)
    if r.stdout != expected or r.returncode != 0:
        fail(f"piped input on {backend}: rc={r.returncode} out={r.stdout!r}")
print("piped input:", "ok" if bad == 0 else "see above")

# 2. wait really waits, and a negative wait waits for nothing
wait_src = os.path.join(d, "wait.zmy")
with open(wait_src, "w") as f:
    f.write("Let a number be called t0\nLet a number be called t1\nread the clock into t0\nwait 0.3 seconds\nread the clock into t1\n"
            "print t1 - t0 is at least 290\nwait -5 seconds\nprint \"negative waits do nothing\"\n")
wait_expected = "yes\nnegative waits do nothing\n"
for backend in backends:
    r = subprocess.run(compile_to(wait_src, backend, d, "wait_" + backend), capture_output=True, text=True, timeout=30)
    if r.stdout != wait_expected or r.returncode != 0:
        fail(f"wait on {backend}: rc={r.returncode} out={r.stdout!r} err={r.stderr[-200:]!r}")
print("wait 0.3 seconds, negative wait:", "ok" if bad == 0 else "see above")

# 3. Big Numbers: a whole-second wait on every backend, and keys read as Big Numbers
for backend in backends:
    r = subprocess.run(compile_to("keys_big.zmy", backend, d, "big_" + backend), capture_output=True, text=True, timeout=30)
    if r.returncode != 0 or r.stdout.strip() != str(2 ** 70):
        fail(f"big numbers with wait on {backend}: rc={r.returncode} out={r.stdout!r}")
    r = subprocess.run(compile_to("keys_big_keys.zmy", backend, d, "bigkeys_" + backend), input="x", capture_output=True, text=True, timeout=30)
    if r.returncode != 0 or r.stdout.split() != ["120", "-1"]:
        fail(f"big numbers reading keys on {backend}: rc={r.returncode} out={r.stdout!r}")
print("big numbers wait and keys:", "ok" if bad == 0 else "see above")

# 4. key mode on a real terminal: a key arrives with no Enter, and the terminal is given back
def terminal_run(cmd):
    master, slave = os.openpty()
    proc = subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave, close_fds=True, start_new_session=True)
    seen = [b""]
    def pump(seconds, until=None):
        end = time.time() + seconds
        while time.time() < end:
            if until and until in seen[0]:
                return True
            ready, _, _ = select.select([master], [], [], 0.05)
            if ready:
                try:
                    seen[0] += os.read(master, 4096)
                except OSError:
                    break
        return bool(until and until in seen[0])
    pump(0.5)
    os.write(master, b"x")
    arrived = pump(3.0, b"got 120")
    os.write(master, b"q")
    pump(3.0, b"done")
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill(); raise
    after = termios.tcgetattr(slave)
    restored = bool(after[3] & termios.ICANON) and bool(after[3] & termios.ECHO)
    os.close(slave); os.close(master)
    return arrived, proc.returncode, restored

for backend in backends:
    arrived, rc, restored = terminal_run(compile_to("keys_pty.zmy", backend, d, "pty_" + backend))
    if not arrived or rc != 0 or not restored:
        fail(f"key mode on {backend}: arrived={arrived} exit={rc} restored={restored}")
    print(f"key mode on a terminal ({backend}): key without Enter arrived={arrived}, terminal restored={restored}")

# 5. the terminal is given back after a runtime error too
for backend in [b for b in backends if b != "py"]:
    master, slave = os.openpty()
    proc = subprocess.Popen(compile_to("keys_error.zmy", backend, d, "err_" + backend), stdin=slave, stdout=slave, stderr=slave,
                            close_fds=True, start_new_session=True)
    try:
        proc.wait(timeout=15)
    except subprocess.TimeoutExpired:
        proc.kill()
    after = termios.tcgetattr(slave)
    restored = bool(after[3] & termios.ICANON) and bool(after[3] & termios.ECHO)
    os.close(slave); os.close(master)
    if proc.returncode != 255 or not restored:
        fail(f"runtime error in key mode on {backend}: exit={proc.returncode} restored={restored}")
print("terminal restored after a runtime error:", "ok" if bad == 0 else "see above")

print("test_keys:", "ALL OK" if not bad else f"FAILED ({bad})")
sys.exit(bad)
