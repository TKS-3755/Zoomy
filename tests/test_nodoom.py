#!/usr/bin/env python3
"""NoDoom engine checks: pictures rendered natively and by the Python backend agree, depth/culling/clipping behave, the DDA is exact.
    python3 tests/test_nodoom.py            last line: '0 failures (nodoom)'"""
import os, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
fails = 0

def build_run(src, backend):
    with tempfile.TemporaryDirectory() as t:
        p = os.path.join(t, "t.zmy"); open(p, "w").write("include nodoom's rays\n\n" + src)
        if backend == "python":
            r = subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), p, "--python", "--run"], capture_output=True, text=True, timeout=300)
            return r.stdout
        exe = os.path.join(t, "t")
        r = subprocess.run([sys.executable, os.path.join(ROOT, "zoomy.py"), p, "-o", exe, "--native"], capture_output=True, text=True)
        if r.returncode: raise SystemExit(r.stdout + r.stderr)
        return subprocess.run([exe], capture_output=True, text=True, timeout=60).stdout

def check(name, ok, info=""):
    global fails
    print(("PASS " if ok else "FAIL ") + name + ("" if ok else "  " + str(info))); fails += not ok

def ppm(text):
    tok = text.split(); w, h = int(tok[1]), int(tok[2]); v = list(map(int, tok[4:4 + w * h * 3]))
    return w, h, [tuple(v[i:i + 3]) for i in range(0, len(v), 3)]

SETUP = """action start:
    set gx_w to 64
    set gx_h to 40
    run gx_init
    set gx_clear_col to 2105376
    run gx_clear
    run mesh_clear
    set gx_cull to 1
    set light_x to 0.5
    set light_y to 1
    set light_z to -0.6
    set light_ambient to 0.3
"""
def shapes(extra, cull=1):
    return SETUP.replace("set gx_cull to 1", f"set gx_cull to {cull}") + """
    set mesh_oy to -1
    set mesh_oz to 6
    set mesh_size to 6
    set mesh_nseg to 6
    set mesh_color to 9079434
    set mesh_color2 to 6710886
    run mesh_floor
    set mesh_ox to -1.5
    set mesh_oy to 0
    set mesh_oz to 5
    set mesh_rot to 0.6
    set mesh_size to 1
    set mesh_color to 13369344
    run mesh_cube
    set mesh_ox to 1.5
    set mesh_oy to -0.5
    set mesh_oz to 4.5
    set mesh_size to 0.8
    set mesh_color to 52224
    run mesh_pyramid
    set mesh_ox to 0.2
    set mesh_oy to 0
    set mesh_oz to 3
    set mesh_size to 0.8
    set mesh_nseg to 12
    set mesh_color to 3368703
    run mesh_sphere
    set cam_x to 0
    set cam_y to 1.5
    set cam_z to -2
    set cam_yaw to 0
    set cam_pitch to -0.2
    run cam_setup
    run render_scene
""" + extra

# 1. the same picture on every backend (the two may differ by a pixel where an edge lies exactly on a pixel centre)
nat = ppm(build_run(shapes("    run gx_ppm\n"), "native")); pyb = ppm(build_run(shapes("    run gx_ppm\n"), "python"))
diff = sum(1 for a, b in zip(nat[2], pyb[2]) if a != b)
check("3D scene: native = Python backend (<= 0.3% pixels differ)", nat[:2] == pyb[:2] and diff <= 0.003 * len(nat[2]), diff)
cols = set(nat[2]); check("3D scene: has background, floor, cube, pyramid and sphere colours", len(cols) > 20, len(cols))
w, h, px = nat
def at(x, y): return px[y * w + x]
check("3D scene: sky colour at the top corner", at(0, 0) == (32, 32, 32) or at(0, 0)[0] == 32, at(0, 0))
reds = sum(1 for r, g, b in px if r > 2 * g and r > 2 * b and r > 40); greens = sum(1 for r, g, b in px if g > 2 * r and g > 2 * b and g > 40); blues = sum(1 for r, g, b in px if b > 2 * r and b > 2 * g and b > 40)
check("3D scene: red cube, green pyramid and blue sphere are all visible", reds > 10 and greens > 5 and blues > 20, (reds, greens, blues))

# 2. depth order: a near blue box hides a far red one in the same direction, whichever is added first
def two(near_first):
    a = "    set mesh_ox to 0\n    set mesh_oy to 0\n    set mesh_oz to 3\n    set mesh_size to 0.5\n    set mesh_color to 255\n    run mesh_cube\n"
    b = "    set mesh_oz to 8\n    set mesh_size to 3\n    set mesh_color to 16711680\n    run mesh_cube\n"
    return SETUP + (a + b if near_first else b + a) + "    set cam_z to 0\n    run cam_setup\n    run render_scene\n    set gx_px to 32\n    set gx_py to 20\n    run gx_get\n    print gx_pc\n    print gx_tris\n"
for nf in (True, False):
    out = build_run(two(nf), "native").split()
    c = int(float(out[0])); check(f"depth order (near box added {'first' if nf else 'last'}): centre pixel is blue", (c & 255) > 20 and (c >> 16) < 20, c)

# 3. culling draws fewer triangles than a double-sided render
cull1 = int(float(build_run(shapes("    print gx_tris\n", 1), "native").split()[-1])); cull0 = int(float(build_run(shapes("    print gx_tris\n", 0), "native").split()[-1]))
check("back-face culling skips triangles", cull1 < cull0, (cull1, cull0))

# 4. near-plane clipping: the camera is inside a big box and next to a wall; nothing crashes and the picture is filled
clip = SETUP.replace("set gx_cull to 1", "set gx_cull to 0") + "    set mesh_size to 2\n    set mesh_oz to 0.5\n    set mesh_color to 8421504\n    run mesh_cube\n    set cam_z to 0\n    run cam_setup\n    run render_scene\n    run gx_checksum\n    print gx_sum\n    set gx_px to 32\n    set gx_py to 20\n    run gx_get\n    print gx_pc\n"
o = build_run(clip, "native").split()
check("near-plane clipping: camera inside a box sees its walls", int(float(o[1])) != 2105376 and int(float(o[1])) >= 0, o)

# 5. the DDA is exact: the wall 12.5 units ahead is 2 * scale / 12.5 = 8 rows tall in the middle column (screen 100 rows high)
dda = "action start:\n    set gx_w to 41\n    set gx_h to 100\n    run gx_init\n    run ray_demo_map\n    set cam_x to 2.5\n    set cam_z to 2.5\n    set cam_yaw to 0\n    set cam_focal to 1.0\n    run ray_render\n    Let numbers be called y and n\n    set y to 0\n    set n to 0\n    while y is below 100:\n        set gx_px to 20\n        set gx_py to y\n        run gx_get\n        Structurally:\n            Let a number be called zz\n            load from gx_z at index y * 41 + 20 into zz\n        if zz is below 1000:\n            add 1 to n\n        add 1 to y\n    print n\n    load from gx_z at index 50 * 41 + 20 into gx_pz\n    print gx_pz\n"
o = build_run(dda, "native").split(); rows, dist = int(float(o[0])), float(o[1])
check("raycaster: centre column wall rows and distance are exact", abs(rows - 8) <= 1 and abs(dist - 12.5) < 1e-6, o)

# 6. the raycaster gives the same picture natively and in Python
rp = "action start:\n    set gx_w to 64\n    set gx_h to 40\n    run gx_init\n    run ray_demo_map\n    set cam_x to 2.5\n    set cam_z to 2.5\n    set cam_yaw to 0.7\n    run ray_render\n    run gx_ppm\n"
a, b = ppm(build_run(rp, "native")), ppm(build_run(rp, "python")); d = sum(1 for x, y in zip(a[2], b[2]) if x != y)
check("raycaster: native = Python backend (<= 0.3% pixels differ)", d <= 0.003 * len(a[2]), d)

# 7. collision: walking into the wall slides along it and stops at the body radius
col = "action start:\n    run ray_demo_map\n    set cam_x to 1.5\n    set cam_z to 3.5\n    set ray_dx to -5\n    set ray_dz to 0.4\n    run ray_move\n    print cam_x\n    print cam_z\n    set ray_dx to 0.3\n    set ray_dz to 0\n    run ray_move\n    print cam_x\n"
o = [float(v) for v in build_run(col, "native").split()]
check("collision: blocked in x, sliding in z, free to move away", o[0] == 1.5 and abs(o[1] - 3.9) < 1e-9 and abs(o[2] - 1.8) < 1e-9, o)

# 8. output formats
fm = SETUP + "    set gx_clear_col to 16711680\n    run gx_clear\n    run gx_ansi\n    run gx_ascii\n"
o = build_run(fm, "native"); check("ANSI half blocks and ASCII output", "\x1b[38;2;255;0;0m" in o and "▀" in o and "\n" in o)
print(f"\n{fails} failures (nodoom)"); sys.exit(1 if fails else 0)
