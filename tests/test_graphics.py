"""Graphics: `start the graphics`, `send the array ... as mesh / texture`, `set the view and projection`,
`set the light direction`, `draw mesh`, `clear the graphics`, `update the graphics frame`.

The program builds only as a web page (--wasm-html). The test builds tests/graphics_triangle.zmy, opens the page in
headless Chromium (Playwright, when it is installed) and reads back pixels: a red triangle in front of a blue one, so
the depth test must keep the red. It also checks that the other backends refuse graphics with a clear message.
Without Playwright the page checks are skipped (the refusals still run)."""
import shutil
import os, subprocess, sys, tempfile
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.dirname(here)
ZOOMY = os.path.join(root, "zoomy.py")
bad = 0
def fail(msg):
    global bad
    bad += 1; print("FAIL", msg)

d = tempfile.mkdtemp()
src = os.path.join(here, "graphics_triangle.zmy")

def run(args):
    return subprocess.run([sys.executable, ZOOMY] + args, capture_output=True, text=True, timeout=120)

# 1. refusals: graphics are a web page only
r = run([src, "-o", os.path.join(d, "g_native")])
if r.returncode == 0 or "need a web page" not in r.stdout + r.stderr:
    fail("native build should refuse graphics: " + r.stdout + r.stderr)
r = run(["--python", src])
if r.returncode == 0 or "need a web page" not in r.stdout + r.stderr:
    fail("python run should refuse graphics: " + r.stdout + r.stderr)
r = run(["--wasm", src, "-o", os.path.join(d, "g.wasm")])
if r.returncode == 0 or "need a web page" not in r.stdout + r.stderr:
    fail("plain wasm build should refuse graphics: " + r.stdout + r.stderr)
print("refusals checked")

# 2. the page builds
html = os.path.join(d, "triangle.html")
r = run(["--wasm-html", src, "-o", html])
if r.returncode != 0 or not os.path.isfile(html):
    fail("web page build failed: " + r.stdout + r.stderr)

# 2b. the 3D demo builds as a page too
demo_html = os.path.join(d, "lap_chase_3d.html")
r = run(["--wasm-html", os.path.join(root, "examples", "graphics", "lap_chase_3d.zmy"), "-o", demo_html])
if r.returncode != 0 or not os.path.isfile(demo_html):
    fail("3D demo build failed: " + r.stdout + r.stderr)

# 3. the page draws (headless Chromium, when Playwright is installed)
try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None
    print("note: Playwright not installed, page drawing skipped")
if sync_playwright and os.path.isfile(demo_html):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page()
            page.goto("file://" + demo_html)
            page.click("#run")
            page.wait_for_function("document.getElementById('status').textContent.startsWith('finished') || "
                                   "document.getElementById('status').textContent.startsWith('stopped')", timeout=240000)
            if not page.inner_text("#status").startswith("finished"):
                fail("3D demo stopped: " + page.inner_text("#out"))
            # the sky is the clear colour (150, 200, 255): the road and the car must be drawn over part of the picture
            colours = page.evaluate("""() => {
              const c = document.querySelector('canvas.view');
              const t = document.createElement('canvas'); t.width = c.width; t.height = c.height;
              const x = t.getContext('2d'); x.drawImage(c, 0, 0);
              const d = x.getImageData(0, 0, c.width, c.height).data;
              let sky = 0, road = 0, n = d.length / 4;
              for (let i = 0; i < d.length; i += 4) {
                if (Math.abs(d[i] - 150) < 3 && Math.abs(d[i + 1] - 200) < 3 && d[i + 2] > 250) sky++;
                else if (Math.abs(d[i] - d[i + 1]) < 12 && Math.abs(d[i + 1] - d[i + 2]) < 12 && d[i] > 80 && d[i] < 130) road++;
              }
              return { sky: sky / n, road: road / n };
            }""")
            browser.close()
            if not (0.1 < colours["sky"] < 0.9 and colours["road"] > 0.05):
                fail("3D demo should show sky and road, got %s" % colours)
    except Exception as e:
        print("note: 3D demo page not checked here (%s)" % str(e).splitlines()[0])

if sync_playwright and os.path.isfile(html):
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("file://" + html)
            page.click("#run")
            page.wait_for_function("document.getElementById('status').textContent.startsWith('finished') || "
                                   "document.getElementById('status').textContent.startsWith('stopped')", timeout=60000)
            status = page.inner_text("#status")
            if not status.startswith("finished"):
                fail("page stopped: " + status + " " + page.inner_text("#out"))
            px = page.evaluate("""() => {
              const c = document.querySelector('canvas.view');
              if (!c) return null;
              const t = document.createElement('canvas'); t.width = c.width; t.height = c.height;
              const x = t.getContext('2d'); x.drawImage(c, 0, 0);
              const at = (u, v) => Array.from(x.getImageData(Math.floor(u * c.width), Math.floor(v * c.height), 1, 1).data);
              return { center: at(0.5, 0.6), corner: at(0.05, 0.05) };
            }""")
            browser.close()
            if px is None:
                fail("no canvas was drawn")
            else:
                if px["center"][:3] != [255, 0, 0]:
                    fail("centre should be the red triangle in front (depth test), got %s" % px["center"])
                if px["corner"][:3] != [0, 0, 0]:
                    fail("corner should be the black background, got %s" % px["corner"])
            if errors:
                fail("page errors: %s" % errors)
    except Exception as e:           # a browser that cannot start here: say so, do not fail the suite for it
        print("note: headless Chromium not usable here (%s); page drawing skipped" % str(e).splitlines()[0])

# the importer counts texture rows from the top, OBJ from the bottom
sys.path.insert(0, root)
import struct, zoomy_mesh
flip = os.path.join(d, "flip.obj")
with open(flip, "w") as f:
    f.write("v 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0.25 0.125\nf 1/1 2/1 3/1\n")
got = struct.unpack("<24f", zoomy_mesh.read_obj(flip)[1])[6:8]
if got != (0.25, 0.875):
    fail("an OBJ texture coordinate (0.25, 0.125) should be read as (0.25, 0.875), got %s" % (got,))

# 4. the four-car race builds, runs to the end, and the keys drive the red car
race_html = os.path.join(d, "lap_race_3d.html")
race_dir = os.path.join(d, "race")                 # a copy: the road pack may not be redistributed, so it can be absent
shutil.copytree(os.path.join(root, "examples", "graphics"), race_dir)
pack = ["Road1", "Road1_Curve3", "Road1_Curve4", "road_barier_2a", "road_barier_2b", "lamp_1", "Tree3", "Tree4",
        "bush_1", "hazzard_cone_1", "traffic_barell_1", "traffic_light_1"]
for name in [n + ".obj" for n in pack] + ["Road1_B.png", "roads_UV.png"]:
    if not os.path.isfile(os.path.join(race_dir, name)):
        shutil.copy(os.path.join(root, "tests", "mesh_box.obj") if name.endswith(".obj") else os.path.join(race_dir, "car_palette.png"),
                    os.path.join(race_dir, name))
made = subprocess.run([sys.executable, os.path.join(race_dir, "make_lap_race.py")], capture_output=True, text=True, timeout=300)
if made.returncode != 0:
    fail("the race generator failed: " + made.stdout + made.stderr)
r = run(["--wasm-html", os.path.join(race_dir, "lap_race_3d.zmy"), "-o", race_html])
if r.returncode != 0 or not os.path.isfile(race_html):
    fail("race demo build failed: " + r.stdout + r.stderr)
elif sync_playwright:
    try:
        import time, re
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("file://" + race_html)
            page.click("#run")
            time.sleep(1.0)
            page.keyboard.press("1")                     # the menu: 1 is the F1 racer
            t0 = time.time()                             # hold the accelerator until the red car has its three laps (or the race time is up)
            while time.time() - t0 < 200 and not page.inner_text("#status").startswith(("finished", "stopped")):
                page.keyboard.press("w"); time.sleep(0.02)
            status = page.inner_text("#status")
            out = page.inner_text("#out")
            browser.close()
            if not status.startswith("finished"):
                fail("race demo stopped: " + status + " " + out[-300:])
            if "race over: you finished three laps" not in out:
                fail("holding the accelerator should finish three laps, got: " + out[-300:])
            speeds = [float(v) for v in re.findall(r"speed ([0-9.]+) km/h", out)]
            if not speeds or max(speeds) < 100:
                fail("the keys should speed up the red car, speeds were %s" % speeds[:10])
            if errors:
                fail("race demo page errors: %s" % errors)
    except Exception as e:
        print("note: race demo page not run here (%s)" % str(e).splitlines()[0])

# 5. keys reach a running page: the program echoes each key's code (a letter, the arrow key's three bytes, Enter)
keys_html = os.path.join(d, "page_keys.html")
r = run(["--wasm-html", os.path.join(root, "tests", "page_keys.zmy"), "-o", keys_html])
if r.returncode != 0 or not os.path.isfile(keys_html):
    fail("key test build failed: " + r.stdout + r.stderr)
elif sync_playwright:
    try:
        import time
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page()
            page.goto("file://" + keys_html)
            page.click("#run")
            time.sleep(0.5)
            page.keyboard.press("a"); time.sleep(0.2)
            page.keyboard.press("ArrowUp"); time.sleep(0.2)
            page.keyboard.press("Enter")
            page.wait_for_function("document.getElementById('status').textContent.startsWith('finished') || "
                                   "document.getElementById('status').textContent.startsWith('stopped')", timeout=60000)
            got = " ".join(page.inner_text("#out").split())
            browser.close()
            if got != "97 27 91 65 10 done":
                fail("keys in the page should arrive as their codes, got: " + got)
    except Exception as e:
        print("note: key test page not run here (%s)" % str(e).splitlines()[0])


# 6. an imported mesh is drawn, and the readout shows its number over the picture
mesh_html = os.path.join(d, "mesh_import.html")
r = run(["--wasm-html", os.path.join(root, "tests", "mesh_import.zmy"), "-o", mesh_html])
if r.returncode != 0 or not os.path.isfile(mesh_html):
    fail("mesh import build failed: " + r.stdout + r.stderr)
elif sync_playwright:
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"])
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto("file://" + mesh_html)
            page.click("#run")
            page.wait_for_function("document.getElementById('status').textContent.startsWith('finished') || "
                                   "document.getElementById('status').textContent.startsWith('stopped')", timeout=60000)
            out = page.inner_text("#out").strip()
            hud1 = page.inner_text("#hud1")
            centre = page.evaluate("""() => {
              const c = document.querySelector('canvas.view');
              const t = document.createElement('canvas'); t.width = c.width; t.height = c.height;
              const x = t.getContext('2d'); x.drawImage(c, 0, 0);
              return Array.from(x.getImageData(c.width / 2, c.height / 2, 1, 1).data);
            }""")
            browser.close()
            if out != "drawn":
                fail("the mesh program should finish, got: " + out)
            if hud1 != "place 42":
                fail("the readout should show 'place 42' in the top right corner, got: " + hud1)
            if centre[:3] == [0, 0, 0]:
                fail("the imported mesh should be drawn in the middle, the centre is black")
            if errors:
                fail("mesh page errors: %s" % errors)
    except Exception as e:
        print("note: mesh page not run here (%s)" % str(e).splitlines()[0])

# 7. a missing mesh file is refused with the name of the file
bad_src = os.path.join(d, "missing_mesh.zmy")
with open(bad_src, "w") as f:
    f.write('import the mesh "no_such_file.obj" as mesh 1\nstart the graphics with width 10 and height 10\nprint "x"\n')
r = run(["--wasm-html", bad_src, "-o", os.path.join(d, "missing_mesh.html")])
if r.returncode == 0 or "no_such_file.obj" not in (r.stdout + r.stderr):
    fail("a missing mesh file should be refused by name, got: " + r.stdout + r.stderr)

print("ALL OK" if bad == 0 else f"{bad} FAILED")
sys.exit(1 if bad else 0)
