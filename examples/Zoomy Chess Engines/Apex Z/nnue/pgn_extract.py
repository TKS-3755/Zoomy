#!/usr/bin/env python3
"""pgn_extract.py PGN_FILE_OR_DIR OUT.txt [--per-game 2] [--skip 16] [--max N] [--seed 1] [--min-elo 0]
Quiet positions from ordinary PGN games (for example the Lichess Elite Database).  Plain Python 3, needs only cm.py from this folder, so it can run
on your own computer before anything is uploaded.  Output lines  fen|score|result  with score "NA" (a game has no engine score) unless the move comment
carries [%eval 0.31] or [%eval #3] (Lichess analysed games), then the score in centipawns from white's view (mate scores are skipped).
--per-game positions are drawn at random from each game (after the first --skip plies, not in check, the played move is not a capture or promotion,
not in the last 4 plies); --min-elo keeps only games where both players have at least that rating.  Lines with NA are given scores by search_label.py."""
import sys, os, re, random, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cm
a = sys.argv[1:]
opt = lambda n, d: type(d)(a[a.index(n) + 1]) if n in a else d
src, out = a[0], a[1]; PER = opt("--per-game", 2); SKIP = opt("--skip", 16); MAXN = opt("--max", 10**12); MINELO = opt("--min-elo", 0)
rnd = random.Random(opt("--seed", 1))
TOK = re.compile(r"\{([^}]*)\}|(\d+\.(?:\.\.)?)|(\$\d+)|(\S+)")
EV = re.compile(r"\[%eval ([-+]?\d+(?:\.\d+)?|#[-+]?\d+)\]")
def san_move(b, san):
    s = san.rstrip("+#!?")
    if s in ("O-O", "O-O-O", "0-0", "0-0-0"):
        want = 6 if s.count("-") == 1 else 2
        for m in b.pseudo():
            if b.b[m[0]] in ("K", "k") and abs(m[1] - m[0]) == 2 and (m[1] & 7) == want: return m
        return None
    promo = None
    if "=" in s: s, promo = s.split("="); promo = promo.lower()
    piece = "P"
    if s[0] in "KQRBN": piece = s[0]; s = s[1:]
    s = s.replace("x", "")
    to = cm.parse(s[-2:]); dis = s[:-2]
    for m in b.pseudo():
        if m[1] != to: continue
        c = b.b[m[0]]
        if c.upper() != piece: continue
        if (m[2] or None) != promo: continue
        if dis:
            if dis in "abcdefgh":
                if cm.name(m[0])[0] != dis: continue
            elif dis in "12345678":
                if cm.name(m[0])[1] != dis: continue
            elif cm.name(m[0]) != dis: continue
        n = b.copy(); n.push(m)
        if not n.attacked(n.king(not n.white), n.white): return m
    return None
files = sorted(glob.glob(os.path.join(src, "**", "*.pgn"), recursive=True)) if os.path.isdir(src) else [src]
fo = open(out, "w"); npos = ngames = bad = 0
def games(fn):
    cur = []
    with open(fn, encoding="utf-8", errors="replace") as f:
        for line in f:
            if line.startswith("[Event ") and cur: yield "".join(cur); cur = []
            cur.append(line)
    if cur: yield "".join(cur)
for fn in files:
    for g in games(fn):
        if npos >= MAXN: break
        head, _, body = g.partition("\n\n")
        if "[FEN " in head or "[Variant" in head or "[SetUp" in head: continue
        mres = re.search(r'\[Result "([^"]+)"\]', head)
        if not mres or mres.group(1) not in ("1-0", "0-1", "1/2-1/2"): continue
        if MINELO:
            e = [int(x) for x in re.findall(r'\[(?:White|Black)Elo "(\d+)"\]', head)]
            if len(e) < 2 or min(e) < MINELO: continue
        res = {"1-0": 1.0, "0-1": 0.0, "1/2-1/2": 0.5}[mres.group(1)]
        b = cm.Board(); recs = []; ev = {}; ok = True; ply = 0
        for t in TOK.finditer(body):
            c, num, nag, san = t.groups()
            if c is not None:
                m = EV.search(c)
                if m and ply and not m.group(1).startswith("#"):
                    ev[ply] = int(round(float(m.group(1)) * 100))      # [%eval] after move number ply, white's view = the position after that move
                continue
            if num is not None or nag is not None or san in ("1-0", "0-1", "1/2-1/2", "*"): continue
            ply += 1; fen = b.fen(); chk = b.in_check()
            m = san_move(b, san)
            if m is None: ok = False; break
            iscap = b.b[m[1]] is not None or (b.b[m[0]] in "Pp" and (m[0] & 7) != (m[1] & 7)) or m[2]
            b.push(m)
            recs.append((fen, ply, not (chk or iscap)))             # the position before move number ply
        if not ok: bad += 1; continue
        ngames += 1
        cand = [r for r in recs if r[2] and r[1] > SKIP and r[1] <= ply - 4]
        for fen, k, _ in rnd.sample(cand, min(PER, len(cand))):
            sc = ev.get(k - 1)
            if sc is not None and abs(sc) >= 3000: continue
            fo.write(f"{fen}|{'NA' if sc is None else sc}|{res}\n"); npos += 1
        if ngames % 20000 == 0: fo.flush(); print(ngames, "games", npos, "positions", bad, "unreadable", flush=True)
    if npos >= MAXN: break
print("done", ngames, "games", npos, "positions", bad, "unreadable")
