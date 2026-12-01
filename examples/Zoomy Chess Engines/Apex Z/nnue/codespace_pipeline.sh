#!/usr/bin/env bash
# Apex-Z data + training pipeline for a GitHub codespace (4 cores / 16 GB).
# Labels come from the Lichess evaluation database (CC0, engine evals at depth >= 30), so no search labelling is needed.
# Usage (from the "Apex Z" folder):  bash nnue/codespace_pipeline.sh [N_POSITIONS=3000000] [EPOCHS=8] [H=64]
# Output goes to ./work (git-ignored). Finished steps are skipped on a re-run.  UNTESTED: first run on a small N (e.g. 200000) to check.
set -euo pipefail
N=${1:-3000000}; EPOCHS=${2:-8}; H=${3:-64}
cd "$(dirname "$0")/.."; W=work; mkdir -p $W
ROOT=$(cd ../../.. && pwd)
URL=https://database.lichess.org/lichess_db_eval.jsonl.zst

[ -n "${SRC:-}" ] || command -v zstd >/dev/null || sudo apt-get install -y -qq zstd
python3 -c "import numpy, scipy" 2>/dev/null || pip install --quiet numpy scipy

# 1. engine (its hand-written evaluation gives the 4th field used by RESID=1 training)
[ -x $W/apexz ] || python3 "$ROOT/zoomy.py" Apex-Z.zmy --native -o $W/apexz

# 2. first N usable positions, streamed (the full file is 20+ GB and is never stored); lichess_extract.py stops after N
if [ ! -s $W/raw.txt ]; then
  # SRC=some_local.jsonl lets you test the pipeline without the download
  if [ -n "${SRC:-}" ]; then python3 nnue/lichess_extract.py "$SRC" $W/raw.part --mind 30 --rate "${RATE:-1}" --max "$N"
  else curl -fsSL "$URL" | zstd -dc 2>/dev/null | python3 nnue/lichess_extract.py /dev/stdin $W/raw.part --mind 30 --rate "${RATE:-1}" --max "$N" || true; fi
  [ -s $W/raw.part ] && mv $W/raw.part $W/raw.txt      # only a finished extraction counts: a killed run leaves raw.part, which is redone
  [ -s $W/raw.txt ] || { echo "ERROR: no positions extracted (download failed or format changed): check $URL"; exit 1; }
fi
# 3. add the hand-written evaluation as 4th field
[ -s $W/lab.txt ] || { python3 nnue/label.py $W/apexz $W/raw.txt $W/lab.part && mv $W/lab.part $W/lab.txt; }

# 4. sanity check + automatic fix: the score and the hce must correlate strongly (white's view). If the database scores are side-to-move view,
#    the correlation is near zero and flipping the sign for Black to move makes it strongly positive: then lab.txt is rewritten flipped.
python3 - <<PY
import numpy as np
rows=[l.rstrip("\n").split("|") for l in open("$W/lab.txt")]
sub=rows[:100000]
a=np.array([int(x[1]) for x in sub]); b=np.array([int(x[3]) for x in sub]); blk=np.array([x[0].split()[1]=="b" for x in sub])
c0=float(np.corrcoef(a,b)[0,1]); c1=float(np.corrcoef(np.where(blk,-a,a),b)[0,1])
print("corr(score, hce) = %.3f   with Black-to-move sign flipped: %.3f" % (c0,c1))
pc=np.array([sum(ch.isalpha() for ch in x[0].split()[0]) for x in sub])
print("diagnostics: mean pieces %.1f, share with >=28 pieces (opening) %.2f, white to move %.2f, std score %.0f, std hce %.0f, median |score| %.0f, median |hce| %.0f" % (pc.mean(), (pc>=28).mean(), 1-blk.mean(), a.std(), b.std(), np.median(abs(a)), np.median(abs(b))))
for x in sub[:5]: print("  sample:", "|".join(x))
if c1>c0+0.15:
    print("scores are side-to-move view -> flipping Black-to-move scores in lab.txt")
    with open("$W/lab.txt","w") as o:
        for x in rows:
            if x[0].split()[1]=="b": x[1]=str(-int(x[1]))
            o.write("|".join(x)+"\n")
elif c0<0.1: print("WARNING: no positive correlation either way; check the data before training on it")
else: print("scores are white's view (the flipped version correlates worse). A modest correlation (about 0.2) is normal here: the deeply analysed database positions are mostly balanced, so the scores vary little.")
PY

# 5. train
RESID=1 K=400 LAM=0.9 NB=8 python3 nnue/train2.py $W/net_h$H.nnue "$EPOCHS" "$H" $W/lab.txt
echo "net: $W/net_h$H.nnue  -> test at EQUAL TIME with nnue/matchd.py before using it"
