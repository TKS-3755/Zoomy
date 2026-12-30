"""unreleased: `wait N seconds`, `read a key ... without waiting` and `turn on/off key mode`.

Native and Python must agree on piped input; key mode is checked on a real pseudo-terminal
(a key arrives with no Enter, and the terminal is given back after the program exits, even after
a runtime error). WebAssembly refuses these statements with a clear message."""
import os, select, subprocess, sys, tempfile, termios, time
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
ZOOMY = os.path.join(root, "zoomy.py")
bad = 0

def fail(msg):
    global bad
    bad += 1
    print("FAIL", msg)

def build(src, backend, d):
    out = os.path.join(d, "prog" + (".py" if backend == "py" else ""))
    args = [sys.executable, ZOOMY, os.path.join(here, src), "-o", out] + (["--python"] if backend == "py" else ["--native"])
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"build failed for {src} ({backend}): {r.stdout}{r.stderr}")
    return [sys.executable, out] if backend == "py" else [out]

# 1. piped input: the same output on both backends, and the key reads never wait
d = tempfile.mkdtemp()
outs = {}
for backend in ("native", "py"):
    cmd = build("keys_demo.zmy", backend, d)
    r = subprocess.run(cmd, input="ab", capture_output=True, text=True, timeout=20)
    outs[backend] = r.stdout
expected = "waited long enough: yes\nkey 97\nkey 98\nkey -1\nkey -1\n"
for backend, text in outs.items():
    if text != expected:
        fail(f"piped output on {backend}: {text!r}")
print("piped input (native and Python):", "ok" if outs["native"] == outs["py"] == expected else "differs")

# 2. wait really waits, and a negative wait waits for nothing (both backends)
wait_src = os.path.join(d, "wait.zmy")
with open(wait_src, "w") as f:
    f.write("Let a number be called t0\nLet a number be called t1\nread the clock into t0\nwait 0.3 seconds\nread the clock into t1\n"
            "print t1 - t0 is at least 290\nwait -5 seconds\nprint \"negative waits do nothing\"\n")
wait_expected = "yes\nnegative waits do nothing\n"
for backend in ("native", "py"):
    out = os.path.join(d, "wprog" + (".py" if backend == "py" else ""))
    args = [sys.executable, ZOOMY, wait_src, "-o", out] + (["--python"] if backend == "py" else ["--native"])
    subprocess.run(args, check=True, capture_output=True)
    cmd = [sys.executable, out] if backend == "py" else [out]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
    if r.stdout != wait_expected or r.returncode != 0:
        fail(f"wait on {backend}: rc={r.returncode} out={r.stdout!r}")
print("wait 0.3 seconds, negative wait (native and Python):", "ok" if r.returncode == 0 and r.stdout == wait_expected else "see above")

# 3. Big Numbers with a wait: the Python backend runs it; native refuses with a clear message
big_py = build("keys_big.zmy", "py", d)
r = subprocess.run(big_py, capture_output=True, text=True, timeout=20)
if r.returncode != 0 or r.stdout.strip() != str(2 ** 70):
    fail(f"big numbers with wait on python: rc={r.returncode} out={r.stdout!r}")
print("big numbers with wait (Python):", "ok" if r.returncode == 0 and r.stdout.strip() == str(2 ** 70) else "differs")
r = subprocess.run([sys.executable, ZOOMY, os.path.join(here, "keys_big.zmy"), "--native", "-o", os.path.join(d, "bigx")],
                   capture_output=True, text=True)
if r.returncode == 0 or "cannot be used with Big Numbers" not in r.stdout:
    fail(f"big numbers native should refuse wait clearly: rc={r.returncode} out={r.stdout!r}")
print("big numbers with wait (native refuses clearly):", "ok" if r.returncode != 0 and "cannot be used with Big Numbers" in r.stdout else "NO")

# 4. key mode on a real terminal
def terminal_run(cmd, on_start):
    master, slave = os.openpty()
    proc = subprocess.Popen(cmd, stdin=slave, stdout=slave, stderr=slave, close_fds=True, start_new_session=True)
    seen = [b""]
    def read_until(text, limit):
        end = time.time() + limit
        while time.time() < end and text not in seen[0]:
            ready, _, _ = select.select([master], [], [], 0.05)
            if ready:
                try:
                    seen[0] += os.read(master, 4096)
                except OSError:
                    break
        return text in seen[0]
    time.sleep(0.4)
    arrived = on_start(master, read_until)
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        raise
    after = termios.tcgetattr(slave)
    restored = bool(after[3] & termios.ICANON) and bool(after[3] & termios.ECHO)
    os.close(slave)
    os.close(master)
    return arrived, proc.returncode, restored, seen[0]

def typed_key(master, read_until):
    os.write(master, b"x")                          # a key, no Enter
    got = read_until(b"got 120", 3.0)
    os.write(master, b"q")
    read_until(b"done", 3.0)
    return got

for backend in ("native", "py"):
    cmd = build("keys_pty.zmy", backend, d)
    arrived, rc, restored, _ = terminal_run(cmd, typed_key)
    if not arrived or rc != 0 or not restored:
        fail(f"key mode on {backend}: key arrived={arrived} exit={rc} terminal restored={restored}")
    print(f"key mode on a terminal ({backend}): key without Enter arrived={arrived}, terminal restored={restored}")

# the terminal comes back even when the program stops with a runtime error
cmd = build("keys_error.zmy", "native", d)
_, rc, restored, seen = terminal_run(cmd, lambda m, u: True)
if rc != 255 or not restored:
    fail(f"runtime error in key mode: exit={rc} terminal restored={restored}")
print("terminal restored after a runtime error:", "ok" if rc == 255 and restored else "NO")

# 5. WebAssembly refuses these statements with the clear message
r = subprocess.run([sys.executable, ZOOMY, os.path.join(here, "keys_demo.zmy"), "--wasm", "-o", os.path.join(d, "x.wasm")],
                   capture_output=True, text=True)
if r.returncode == 0 or "WebAssembly backend cannot do yet" not in r.stdout:
    fail(f"wasm refusal: rc={r.returncode} out={r.stdout!r}")
print("WebAssembly refuses them clearly:", "ok" if r.returncode != 0 and "cannot do yet" in r.stdout else "NO")

print("test_keys:", "ALL OK" if not bad else f"FAILED ({bad})")
sys.exit(bad)
