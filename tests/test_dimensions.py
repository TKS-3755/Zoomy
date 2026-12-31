"""Arrays of 1, 2 or 3 dimensions: `Create an array of dimension D named X with N slots` (N slots along each dimension),
`item (i, j) of X` and `set item (i, j, k) of X to v`. The same program must print the same on every backend;
the bad cases must give clear errors. One dimension is an ordinary array."""
import os, shutil, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
ZOOMY = os.path.join(root, "zoomy.py"); HOST = os.path.join(root, "zoomy_wasm_host.js")
NODE = shutil.which("node")
bad = 0
def fail(msg):
    global bad
    bad += 1; print("FAIL", msg)

d = tempfile.mkdtemp()
def write(name, text):
    p = os.path.join(d, name + ".zmy")
    open(p, "w").write(text)
    return p

GOOD = """Create an array of dimension 2 named matrix with 3 slots
Create an array of dimension 1 named vector with 3 slots
Create an array named plain with 3 slots
for row from 0 to 2:
    for column from 0 to 2:
        set item (row, column) of matrix to row * 10 + column
set item 1 of vector to 5
set item 2 of plain to 9
print item (2, 1) of matrix, " ", item 1 of vector, " ", item 2 of plain
Create an array of dimension 3 named cube with 2 slots
set item (1, 1, 1) of cube to 8
print item (1, 1, 1) of cube, " ", item (0, 1, 0) of cube
"""
EXPECTED = "21 5 9\n8 0\n"
src = write("dims", GOOD)

def build_run(backend, src, name):
    if backend == "py":
        r = subprocess.run([sys.executable, ZOOMY, "--python", "--run", src], capture_output=True, text=True, timeout=120)
    elif backend == "native":
        out = os.path.join(d, name)
        r = subprocess.run([sys.executable, ZOOMY, src, "-o", out, "--native"], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            return r
        r = subprocess.run([out], capture_output=True, text=True, timeout=60)
    else:
        out = os.path.join(d, name + ".wasm")
        r = subprocess.run([sys.executable, ZOOMY, src, "-o", out, "--wasm"], capture_output=True, text=True, timeout=120)
        if r.returncode != 0:
            return r
        r = subprocess.run(["node", HOST, out], capture_output=True, text=True, timeout=60)
    return r

backends = ["py", "native"] + (["wasm"] if NODE else [])
for backend in backends:
    r = build_run(backend, src, "dims_" + backend)
    if r.stdout != EXPECTED:
        fail(f"{backend}: expected {EXPECTED!r}, got {r.stdout!r} {r.stderr[:200]}")

# a size that is an expression works on the Python backend (it is written out at each index)
var = write("dims_var", "Let a number be called n\nset n to 3\nCreate an array of dimension 2 named grid with n slots\n"
                        "set item (2, 2) of grid to 4\nprint item (2, 2) of grid\n")
r = subprocess.run([sys.executable, ZOOMY, "--python", "--run", var], capture_output=True, text=True, timeout=120)
if r.stdout.strip() != "4":
    fail("variable size on the Python backend: " + r.stdout + r.stderr)

# an exact shape: 'with 2 by 3 by 4 slots' is 2 x 3 x 4 cells, and item (i, j, k) is row-major within that shape
SHAPE = """Create an array of dimension 3 named c with 2 by 3 by 4 slots
Create an array named flat with 24 slots
for i from 0 to 1:
    for j from 0 to 2:
        for k from 0 to 3:
            set item (i, j, k) of c to (i * 100) + (j * 10) + k
            set item i * 12 + j * 4 + k of flat to (i * 100) + (j * 10) + k
print item (1, 2, 3) of c, " ", item (0, 1, 2) of c, " ", item 23 of flat
print item (1, 0, 0) of c, " ", item 12 of flat
"""
for backend in ["py", "native"] + (["wasm"] if NODE else []):
    r = build_run(backend, write("shape", SHAPE), "shape_" + backend)
    if r.stdout != "123 12 123\n100 100\n":
        fail(f"shape ({backend}): expected the 2 x 3 x 4 layout, got {r.stdout!r} {r.stderr[:200]}")

# clear errors
def expect_error(name, text, words):
    r = subprocess.run([sys.executable, ZOOMY, "--run", write(name, text)], capture_output=True, text=True, timeout=60)
    if r.returncode == 0 or not all(w in r.stdout + r.stderr for w in words):
        fail(f"{name}: expected an error with {words}, got {r.stdout}{r.stderr}")
expect_error("four_dims", "Create an array of dimension 4 named m with 2 slots\n", ["1, 2 or 3 dimensions"])
expect_error("wrong_count", "Create an array of dimension 2 named m with 2 slots\nset item 1 of m to 3\n", ["2 dimensions"])
expect_error("sizes_count", "Create an array of dimension 2 named m with 2 by 3 by 4 slots\n", ["needs 2 sizes"])
expect_error("three_for_two", "Create an array of dimension 2 named m with 2 slots\nprint item (1, 1, 1) of m\n", ["2 dimensions"])

print("ALL OK" if bad == 0 else f"{bad} FAILED")
sys.exit(1 if bad else 0)
