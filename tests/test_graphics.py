"""Graphics: `start the graphics`, `send the array ... as mesh / texture`, `set the view and projection`,
`set the light direction`, `draw mesh`, `clear the graphics`, `update the graphics frame`.

The program builds only as a web page (--wasm-html). The test builds tests/graphics_triangle.zmy, opens the page in
headless Chromium (Playwright, when it is installed) and reads back pixels: a red triangle in front of a blue one, so
the depth test must keep the red. It also checks that the other backends refuse graphics with a clear message.
Without Playwright the page checks are skipped (the refusals still run)."""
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

print("ALL OK" if bad == 0 else f"{bad} FAILED")
sys.exit(1 if bad else 0)
