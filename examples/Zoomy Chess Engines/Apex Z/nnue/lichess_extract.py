#!/usr/bin/env python3
"""lichess_extract.py IN.jsonl[.zst] OUT.txt [--mind 30] [--max N] [--rate 1.0] [--black-view]
Turns the Lichess evaluation database (https://database.lichess.org/#evals, lichess_db_eval.jsonl.zst, CC0: one JSON object per line,
{"fen": "board side castling ep", "evals": [{"pvs": [{"cp": 20, "line": "..."}], "knodes": ..., "depth": 40}, ...]}) into training lines
fen|centipawns (white's view)|0.5   (no game result exists, so the third field is 0.5; train with RESID=1, which ignores it).
Per position the deepest evaluation with depth >= --mind is used, its first (best) line only; mate scores, positions in check and |cp| >= 3000 are skipped.
Scores are taken as white's view; if the file turns out to be side-to-move view, pass --black-view (it flips the sign for Black to move).  To check: label a sample with label.py and look at the correlation between the cp field and the hce field - it must be strongly positive.  Needs `zstd` on the PATH for .zst files."""
import sys, os, json, random, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cm
a = sys.argv[1:]; fin, fout = a[0], a[1]
opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
MIND = opt("--mind", 30); MAXN = opt("--max", 10**12); RATE = opt("--rate", 1.0)
rnd = random.Random(1)
src = subprocess.Popen(["zstd", "-dc", fin], stdout=subprocess.PIPE, text=True).stdout if fin.endswith(".zst") else open(fin)
out = open(fout, "w"); n = seen = 0
for line in src:
    seen += 1
    if RATE < 1.0 and rnd.random() >= RATE: continue      # sample before parsing: skipping lines is ~20x cheaper than json.loads
    try:
        o = json.loads(line); fen = o["fen"]
        best = max((e for e in o["evals"] if e.get("depth", 0) >= MIND), key=lambda e: (e["depth"], e.get("knodes", 0)), default=None)
        if best is None: continue
        pv = best["pvs"][0]
        if "cp" not in pv or abs(pv["cp"]) >= 3000: continue
        f = fen.split(); fen = " ".join(f[:4]) + " 0 1"
        if cm.Board(fen).in_check(): continue
    except Exception:
        continue
    cp = pv["cp"] if "--black-view" not in a else (pv["cp"] if f[1] == "w" else -pv["cp"])
    out.write(f"{fen}|{cp}|0.5\n"); n += 1
    if n >= MAXN: break
    if n % 200000 == 0: out.flush(); print(n, "positions of", seen, "lines", flush=True)
print("done", n, "positions of", seen, "lines")
