"""The version lives in one place: VERSION in zoomy.py. This test checks that:
  - `zoomy.py --version` prints it, and `--help` does not name any version (it never goes stale),
  - the README title and badge carry no version number,
  - the newest entry of CHANGELOG.md is VERSION (the changelog keeps history, so it is the only file that lists versions),
  - no code, document or test file names a version such as 'Zoomy 9.1' (CHANGELOG.md is the exception)."""
import os, re, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
rd = lambda p: open(os.path.join(root, p), encoding="utf-8").read()
fails = []
def check(what, ok, detail=""):
    print(("PASS " if ok else "FAIL ") + what + ("" if ok or not detail else f": {detail}"))
    if not ok:
        fails.append(what)
ver = re.search(r'^VERSION = "([^"]+)"', rd("zoomy.py"), re.M).group(1)
out = subprocess.run([sys.executable, os.path.join(root, "zoomy.py"), "--version"], capture_output=True, text=True).stdout.strip()
check("--version prints VERSION", out == f"Zoomy {ver}", repr(out))
helptext = subprocess.run([sys.executable, os.path.join(root, "zoomy.py"), "--help"], capture_output=True, text=True)
helptext = helptext.stdout + helptext.stderr
check("--help names no version", not re.search(r"Zoomy \d", helptext), re.search(r"Zoomy \d\S*", helptext).group(0) if re.search(r"Zoomy \d", helptext) else "")
readme = rd("README.md")
check("README title has no version", not re.search(r"^# Zoomy \d", readme, re.M))
check("README has no version badge", not re.search(r"badge/Zoomy-\d", readme))
newest = re.search(r"^## Zoomy (\d+\.\d+)", rd("CHANGELOG.md"), re.M).group(1)   # the newest numbered entry (an Unreleased one may sit above it)
check("newest numbered CHANGELOG entry is VERSION", newest == ver, f"{newest} vs {ver}")
tracked = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True, text=True).stdout.split()
named = []
for f in tracked:
    if f == "CHANGELOG.md" or not f.endswith((".py", ".md", ".zmy", ".asm", ".js", ".sh")):
        continue
    if f.startswith("tests/test_version.py"):
        continue
    for m in re.finditer(r"Zoomy[ -]\d+(\.\d+)*", rd(f)):
        named.append(f"{f}: {m.group(0)}")
check("no file names a version outside CHANGELOG.md", not named, "; ".join(named[:5]))
print(f"\n{len(fails)} failure(s)")
sys.exit(1 if fails else 0)
