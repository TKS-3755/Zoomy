#!/usr/bin/env python3
"""search_label.py ENGINE IN.txt OUT.txt [DEPTH 8] [PART NPARTS]
Fills in the score of lines  fen|NA|result  (from pgn_extract.py) by letting the engine search each position to DEPTH, and appends the engine's static
evaluation as the fourth field (like label.py), so the file can go straight into train2.py.  Scores are white's view in centipawns; mate scores and
|score| >= 3000 are dropped; lines that already have a number keep it.  PART/NPARTS splits the work over several processes."""
import sys, subprocess
eng, fin, fout = sys.argv[1:4]
depth = int(sys.argv[4]) if len(sys.argv) > 4 else 8
part, nparts = (int(sys.argv[5]), int(sys.argv[6])) if len(sys.argv) > 6 else (0, 1)
p = subprocess.Popen([eng], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
def send(s): p.stdin.write(s + "\n"); p.stdin.flush()
def until(prefix):
    out = []
    while True:
        l = p.stdout.readline()
        if not l: raise SystemExit("engine closed")
        out.append(l)
        if l.startswith(prefix): return out
send("uci"); until("uciok"); send("setoption name Hash value 16"); send("isready"); until("readyok")
n = 0
with open(fin) as f, open(fout, "w") as o:
    for i, line in enumerate(f):
        if i % nparts != part: continue
        t = line.rstrip("\n").split("|")
        if len(t) < 3: continue
        fen, sc, res = t[0], t[1], t[2]
        white = fen.split()[1] == "w"
        send("ucinewgame"); send("position fen " + fen)
        if sc == "NA":
            send(f"go depth {depth}"); lines = until("bestmove"); cp = None
            for l in lines:
                w = l.split()
                if w[:1] == ["info"] and "score" in w and "depth" in w and int(w[w.index("depth") + 1]) == depth:
                    k = w.index("score")
                    if w[k + 1] == "cp": cp = int(w[k + 2]) if white else -int(w[k + 2])
            if cp is None or abs(cp) >= 3000: continue
            sc = str(cp)
        send("hceval"); h = until("hceval")[-1].split()
        hv = int(h[1]); o.write(f"{fen}|{sc}|{res}|{hv if white else -hv}\n"); n += 1
        if n % 20000 == 0: o.flush(); print(n, flush=True)
send("quit"); print("done", n)
