#!/usr/bin/env python3
"""The learning lessons (examples/learn) and games (examples/games) must
  * compile (games: to a native ELF; lessons may use Python-only features such as tables),
  * run without a runtime error (lessons: with no input; games: with seeded random key presses),
  * follow the collection rules: no abbreviated names, and an educational-purposes disclaimer on every homage game."""
import glob, os, random, re, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
ZOOMY = os.path.join(ROOT, "zoomy.py")
HOMAGE = {"block_tumble", "maze_muncher", "hillside_hopper", "shadow_courier", "the_chronicles_of_dorrit_nance"}   # genre homages to commercial games
KEYS = {"star_defender": "adfdadfq", "endless_corridor_runner": "adwdaa", "orbit_duel": "adwfjliha",
        "paddle_rally": "wssw", "snake_garden": "wasd", "block_tumble": "adwsx", "maze_muncher": "wasd",
        "hillside_hopper": "adddwwa", "shadow_courier": "wasddssxf", "the_chronicles_of_dorrit_nance": "wasdwasdaehrpitblc", "ascii_rpg_engine": "xxclltbipwheasr1234"}
DECLARATION = re.compile(r"^\s*(?:Let|Create|make)\b.*?\b(?:called|named|be)\b\s+(.*)$", re.I)
LESSON_INPUT = {"23_secret_messages_with_a_caesar_cipher": "Hello, World\n3\n"}   # lessons that ask questions
fails = 0
def fail(name, why):
    global fails; fails += 1; print("FAIL", name, "-", why)
for path in sorted(glob.glob(os.path.join(ROOT, "examples", "learn", "*.zmy")) + glob.glob(os.path.join(ROOT, "examples", "games", "*.zmy"))):
    name = os.path.basename(path)[:-4]; game = "/games/" in path
    text = open(path).read()
    with tempfile.TemporaryDirectory() as t:
        exe = os.path.join(t, "prog")
        b = subprocess.run([sys.executable, ZOOMY, path, "-o", exe] + (["--native"] if game else []), capture_output=True, text=True)
        if b.returncode != 0 or (game and "ELF" not in b.stdout):
            fail(name, "did not build" + (" natively" if game else "") + ": " + (b.stdout + b.stderr).strip()[:160]); continue
        cmd = [sys.executable, exe] if "Python program" in b.stdout else [exe]
        runs = [LESSON_INPUT.get(name, "")]
        if game:
            rnd = random.Random(name); alphabet = KEYS.get(name, "wasd") + "x"
            runs = ["".join(rnd.choice(alphabet) for _ in range(200)) for _ in range(5)]
        for stdin in runs:
            r = subprocess.run(cmd, input=stdin.encode(), capture_output=True, timeout=120, cwd=t)
            out = r.stdout.decode(errors="replace") + r.stderr.decode(errors="replace")
            if "runtime error" in out or "Traceback" in out:
                fail(name, "runtime error: " + out[-160:]); break
    if name in HOMAGE and "FOR EDUCATIONAL PURPOSES" not in text:
        fail(name, "missing the educational-purposes disclaimer")
    for line in text.splitlines():
        m = DECLARATION.match(line)
        if m:
            for word in re.split(r",|\band\b", re.sub(r"\bwith\b.*", "", m.group(1))):
                word = word.strip().strip(".").split(" ")[-1] if word.strip() else ""
                if re.fullmatch(r"[a-z]{1,2}", word) and word not in {"a", "an"}:
                    fail(name, f"abbreviated name '{word}' in: {line.strip()}")
    print("PASS", name) if fails == 0 or True else None
r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "make_ascii_rpg.py"), "--check"], capture_output=True, text=True)
if r.returncode: fail("ascii_rpg_engine", "generated file is stale: " + r.stdout.strip())
print(f"\n{fails} failure(s)"); sys.exit(1 if fails else 0)
