#!/usr/bin/env python3
"""Zoomy 8.3: make a --layout file from a profile.

    python3 tools/hot_layout.py program.zmy input.txt hot.txt [--limit 60]
    python3 zoomy.py program.zmy --layout hot.txt -o program

It builds the program with --map, runs it once under valgrind (callgrind) with input.txt on its standard input, counts the
instructions each function ran, and writes the functions that matter, hottest first.  --layout then places them together at the
start of the code, so the code that runs all the time is packed into as few cache lines as possible and the cold code
(setup, tablebases, printing) stays out of the way.  Needs valgrind; a stale layout file is harmless (unknown names are ignored)."""
import bisect, collections, os, subprocess, sys, tempfile

def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    prog, inp, out = argv[:3]
    limit = int(argv[argv.index("--limit") + 1]) if "--limit" in argv else 60
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    with tempfile.TemporaryDirectory() as d:
        exe, mp, cg = (os.path.join(d, n) for n in ("prog", "prog.map", "cg.out"))
        r = subprocess.run([sys.executable, os.path.join(root, "zoomy.py"), prog, "-o", exe, "--map", mp], capture_output=True, text=True)
        if r.returncode:
            print(r.stdout + r.stderr)
            return 1
        with open(inp, "rb") as f:
            subprocess.run(["valgrind", "--tool=callgrind", "--dump-instr=yes", f"--callgrind-out-file={cg}", exe], stdin=f,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        syms = sorted((int(a, 16), n) for a, n in (l.split() for l in open(mp)))
        addrs = [a for a, _ in syms]
        cost, last, skip = collections.Counter(), 0, False
        for line in open(cg):
            if line.startswith("calls="):
                skip = True
                continue
            if not line or line[0] not in "0+-*":
                continue
            t = line.split()
            p = t[0]
            last = int(p, 16) if p.startswith("0x") else last + int(p) if p[0] in "+-" else last
            if skip:
                skip = False
                continue
            i = bisect.bisect_right(addrs, last) - 1
            if i >= 0:
                cost[syms[i][1]] += int(t[2])
    names = [n for n, c in cost.most_common(limit) if c]
    with open(out, "w") as f:
        f.write("# made by tools/hot_layout.py: functions by instructions run, hottest first\n")
        f.writelines((n[2:] if n.startswith(("F_", "R_")) else n) + "\n" for n in names)
    print(f"{len(names)} functions written to {out}")
    return 0

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
