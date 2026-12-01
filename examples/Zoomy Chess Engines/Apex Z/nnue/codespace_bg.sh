#!/bin/bash
# Run the pipeline in the background so closing the terminal does not stop it:   bash nnue/codespace_bg.sh 3000000 8 64
# Watch it with:   tail -f work/run.log        Finished steps (raw.txt, lab.txt) are kept and skipped on the next run.
# NOTE: a codespace stops after 30 minutes without activity even while a job runs. Raise the idle timeout (up to 240 min) at
# github.com/settings/codespaces -> Default idle timeout, and keep the browser tab open.
cd "$(dirname "$0")/.." || exit 1
mkdir -p work
RATE="${RATE:-0.2}" nohup bash nnue/codespace_pipeline.sh "$@" > work/run.log 2>&1 &
echo "started (pid $!), log: $(pwd)/work/run.log"
