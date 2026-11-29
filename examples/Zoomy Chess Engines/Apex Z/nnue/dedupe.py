#!/usr/bin/env python3
"""dedupe.py IN.txt OUT.txt [--exclude OTHER.txt ...] [--average]
Removes duplicate positions from a training file (lines "fen|score|result[|hce]").  Two lines are the same position when board, side to move,
castling rights and en passant square agree (the move counters are ignored).  By default the first line of a position is kept; with --average the
score, result and hce of all copies are averaged into one line (less noisy than any single search).  --exclude removes every position that
occurs in another file, e.g. the held-out test set, so that nothing the net is tested on is also trained on."""
import sys
args = sys.argv[1:]; fin, fout = args[0], args[1]
avg = "--average" in args; excl = [args[i + 1] for i, a in enumerate(args) if a == "--exclude"]
key = lambda fen: " ".join(fen.split()[:4])
banned = set()
for fn in excl:
    for l in open(fn): banned.add(key(l.split("|", 1)[0]))
seen = {}; order = []; total = dropped_ex = 0
def num(x):
    try: return float(x)
    except ValueError: return None
for l in open(fin):
    f = l.rstrip("\n").split("|")
    if len(f) < 3: continue
    total += 1; k = key(f[0])
    if k in banned: dropped_ex += 1; continue
    if avg:
        v = [num(x) for x in f[1:]]
        if k in seen:
            s = seen[k]
            for j, x in enumerate(v):
                if x is not None: s[2 * j + 1] += x; s[2 * j + 2] += 1
        else:
            s = [f[0]]
            for x in v: s += [x or 0.0, 0 if x is None else 1]
            if len(f) > 1 and False: pass
            seen[k] = s; order.append(k)
    elif k not in seen: seen[k] = l.rstrip("\n"); order.append(k)
with open(fout, "w") as o:
    for k in order:
        s = seen[k]
        if avg:
            outf = []
            for j in range((len(s) - 1) // 2):
                sm, c = s[2 * j + 1], s[2 * j + 2]
                outf.append("NA" if c == 0 else ("%.3f" % (sm / c) if j == 1 else str(int(round(sm / c)))))
            o.write(s[0] + "|" + "|".join(outf) + "\n")
        else: o.write(s + "\n")
print(f"{total} lines, {total - len(order) - dropped_ex} duplicates removed, {dropped_ex} excluded, {len(order)} kept")
