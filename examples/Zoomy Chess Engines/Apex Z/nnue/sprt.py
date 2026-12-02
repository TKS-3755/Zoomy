#!/usr/bin/env python3
"""SPRT A/B test of two engine builds (or option sets) over UCI, early stopping.
  sprt.py "pathA|opt=v;opt=v" "pathB|opt=v" [--nodes N | --time MS] [--elo0 0] [--elo1 5] [--max 4000] [--par 2] [--seed 1]
Games are played in colour-swapped pairs from random 8-ply openings. After every pair the log-likelihood ratio is updated
(normal approximation, as in fishtest):  accept H1 (A is at least elo1 better) / accept H0 (A is not better than elo0) / go on.
--nodes uses 'go nodes N' with Threads 1: the games are repeatable and independent of machine load (the usual way to test)."""
import subprocess, sys, os, random, math, time, argparse
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cm
ap = argparse.ArgumentParser()
ap.add_argument("A"); ap.add_argument("B")
ap.add_argument("--nodes", type=int, default=0); ap.add_argument("--time", type=int, default=100)
ap.add_argument("--elo0", type=float, default=0); ap.add_argument("--elo1", type=float, default=5)
ap.add_argument("--max", type=int, default=4000); ap.add_argument("--par", type=int, default=2); ap.add_argument("--seed", type=int, default=1)
ap.add_argument("--quiet", action="store_true")
a = ap.parse_args()
LOW, HIGH = math.log(0.05 / 0.95), math.log(0.95 / 0.05)
def start(spec):
    path, _, opts = spec.partition("|")
    p = subprocess.Popen([os.path.abspath(path)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1, cwd=os.path.dirname(os.path.abspath(path)))
    def send(s): p.stdin.write(s + "\n"); p.stdin.flush()
    send("uci")
    while p.stdout.readline().strip() != "uciok": pass
    send("setoption name Threads value 1\nsetoption name OwnBook value false\nsetoption name Hash value 32")
    for o in filter(None, opts.split(";")):
        k, _, v = o.partition("="); send(f"setoption name {k} value {v}")
    send("isready")
    while p.stdout.readline().strip() != "readyok": pass
    p.send = send
    return p
def go(p, fen):
    p.send(f"position fen {fen}\n" + (f"go nodes {a.nodes}" if a.nodes else f"go movetime {a.time}"))
    sc = None
    while True:
        l = p.stdout.readline()
        if not l: return None, None
        if l.startswith("info") and " score " in l:
            t = l.split(); i = t.index("score"); sc = (t[i + 1], int(t[i + 2]))
        if l.startswith("bestmove"): return l.split()[1], sc
def opening(k):
    r = random.Random(a.seed * 1000 + k)
    while True:
        b = cm.Board()
        for _ in range(8):
            ms = b.legal()
            if not ms: break
            b.push(r.choice(ms))
        else:
            if b.legal() and not b.in_check(): return b.fen()
def play(k):
    a_white = k % 2 == 0
    fen = opening(k // 2)
    A, B = start(a.A), start(a.B)
    b = cm.Board(fen); adj = 0; res = None
    w, bl = (A, B) if a_white else (B, A)
    for ply in range(400):
        ms = b.legal()
        if not ms:
            res = ("mate", not b.white) if b.in_check() else ("draw", None); break
        if b.half >= 100 or b.insufficient() or b.rep(): res = ("draw", None); break
        p = w if b.white else bl
        mv, sc = go(p, b.fen())
        if mv is None: res = ("crash", None); break
        if sc and (sc[0] == "mate" or abs(sc[1]) > 1000): adj += 1
        else: adj = 0
        if adj >= 6 and sc:
            res = ("adj", b.white if sc[1] > 0 else not b.white); break
        if ply > 300: res = ("draw", None); break
        try: b.push_uci(mv)
        except ValueError: res = ("illegal", not b.white); break
    for p in (A, B):
        try: p.send("quit"); p.wait(timeout=5)
        except Exception: p.kill()
    kind, white_won = res
    if white_won is None: return k, 0.5, kind
    return k, (1.0 if white_won == a_white else 0.0), kind
def escore(elo): return 1 / (1 + 10 ** (-elo / 400))
def llr(W, D, L):
    n = W + D + L
    if n < 2: return 0.0
    m = (W + D / 2) / n
    var = (W * (1 - m) ** 2 + D * (0.5 - m) ** 2 + L * (0 - m) ** 2) / n
    var = max(var, 1e-6)
    m0, m1 = escore(a.elo0), escore(a.elo1)
    return n * (m1 - m0) * (2 * m - m0 - m1) / (2 * var)
def elo_of(W, D, L):
    n = W + D + L; p = (W + D / 2) / n
    if not 0 < p < 1: return 999 if p >= 1 else -999, 0
    e = -400 * math.log10(1 / p - 1)
    var = (W * (1 - p) ** 2 + D * (0.5 - p) ** 2 + L * p ** 2) / n
    return e, 1.96 * math.sqrt(var / n) / (p * (1 - p) * math.log(10) / 400)
t0 = time.time(); W = D = L = 0; verdict = "max games reached"
with ThreadPoolExecutor(a.par) as ex:
    done = 0
    while done < a.max:
        batch = list(range(done, done + 2 * a.par))                  # whole colour-swapped pairs
        for k, r, kind in ex.map(play, batch):
            W += r == 1; D += r == 0.5; L += r == 0
        done += len(batch)
        x = llr(W, D, L); e, err = elo_of(W, D, L)
        if not a.quiet or done % 40 == 0:
            print(f"{done:5d} games  +{W} ={D} -{L}  Elo {e:+.1f} +- {err:.1f}  LLR {x:+.2f} [{LOW:.2f}, {HIGH:.2f}]  {time.time()-t0:.0f}s", flush=True)
        if x >= HIGH: verdict = f"H1 accepted: A is at least {a.elo1:+g} Elo better"; break
        if x <= LOW: verdict = f"H0 accepted: A is not {a.elo1:+g} Elo better"; break
e, err = elo_of(W, D, L)
print(f"RESULT {verdict}; A {W}-{D}-{L} of {W+D+L}, Elo {e:+.1f} +- {err:.1f}, {time.time()-t0:.0f}s")
