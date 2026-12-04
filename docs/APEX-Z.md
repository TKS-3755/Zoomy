<p align="center"><img src="assets/apexz-logo.svg" alt="APEX-Z" width="560"></p>

Back to the [overview](../README.md) or the [documentation index](README.md).

## APEX-Z chess engine

v7.1

A native chess engine written in Zoomy: negamax with principal-variation search, iterative deepening with aspiration windows, null-move pruning,
late-move reductions (logarithmic table), late-move pruning, futility and razoring, check extensions, quiescence search with SEE, mate-distance pruning,
repetition detection, and Lazy SMP multithreading. Move generation uses **magic bitboards** next to the mailbox board (perft-identical to the older generator).

The features below were added in v6.0; each one is a bit of the UCI `Features` option, so it can be switched off for testing:

- **Evaluation** (512 tapered, 1024 safe mobility, 2048 king safety, 4096 pawn cache): middlegame and endgame scores are both computed and blended over 24 phase steps instead of a hard material threshold; mobility ignores squares attacked by enemy pawns; king safety counts attackers on the king zone (quadratic penalty) and open lines to the king; pawn structure is cached in a pawn hash table.
- **Transposition table**: two-entry buckets (a depth-preferred and an always-replace slot), an age counter, and a `Hash` option (1 to 256 MB, default 64).
- **Move ordering**: history with gravity and malus, 1-ply and 2-ply continuation history, capture history (8192); history, killers and counter moves are shared by the helper threads; **staged move generation** (16384): TT move, captures, killers/counter, then quiet moves.
- **Singular extensions** (256) with multi-cut, plus double and negative extensions (32768).
- **Time**: node-based time control (65536) and a PV-stability extension of the soft limit by 1.5x when the best move changes (131072).
- **PEXT attack tables** (524288, off by default, needs a BMI2 CPU).
- **Automatic depth** in the console game: 14 plies in the opening, 13 in the middlegame, 17 in the endgame.

Measured here (2 cores, 150 ms per move, 24 games each, so only roughly): the new evaluation beat the old one 10 wins to 1 (match stopped early); history/continuation history won 9 to 2 (stopped early); singular with double extensions 10 to 4 with 10 draws; staged move generation was a wash (18 wins, 17 losses over 48 games), the same set without staged moves and the time features beat v50b (the bitboard engine without these features) 16 to 5 with 3 draws, and the final v6.0 beat v50b 14 to 1 with 1 draw (16 games). The helper threads and the clock-based time features were not strength-tested (the machine had only two cores).

    python3 zoomy.py "examples/Zoomy Chess Engines/Apex Z/Apex-Z.zmy" --native -o apexz
    ./apexz              console game: you are White

**Console game.** The first prompt asks for the depth (0 = automatic) and the number of threads (0 = 8).
**UCI.** Type `uci` (or `uciok`) at the first prompt and APEX-Z answers in the Universal Chess Interface instead, so it works in Arena, cutechess-cli, Lichess bots and so on:
`uci`, `isready`, `ucinewgame`, `position startpos|fen ... [moves ...]`, `go` with `wtime btime winc binc movestogo movetime depth`, `setoption name Threads value N`,
`setoption name OwnBook value true|false`, `quit`. Each finished depth prints an `info depth .. score cp|mate .. nodes .. time .. pv ..` line (only the first move of the line).
Time is managed from the clock: no new depth starts after about 45 % of the time slice, and the search is cut at 2.5 slices (never more than half the clock).
`go infinite` and `go ponder` search a fixed depth 12 and answer; there is no `stop` while thinking.
**Opening books.** `apexz_book.txt` (text lines of moves like `e2e4 e7e5 ... .`) gives Black replies. A **Polyglot** book is used for both colours: put it next to the engine
called `book.bin` (or `polyglot.bin`); no loading takes place - each position is found by binary search in the file (a 10 MB book answers in about 3 ms) and a move is picked in proportion to its weight.
The Polyglot key hashing (781 standard random numbers, castling, en-passant and turn terms) is checked against an independent implementation in `examples/Zoomy Chess Engines/Apex Z/pg_test.py`.
Polyglot moves that are illegal, zero weight, or under-promotions are skipped.

### Cores, automatic depth and time

* `Threads` defaults to the number of cores the machine gives the process (`read the core count`), up to 1024.
* Automatic depth is aimed at a time, about 1 second a move by default (console: type 0, or a number of
  milliseconds such as 500). The depth is predicted from the non-pawn material (NPM, 6400 at the start) and the
  measured speed, and the prediction adapts after every completed depth.
* The time is a target, not a wall. A new depth is only started if 70% of its predicted length fits; a depth
  that is at least 70% done when the time is up is finished (up to 1.7 times the time); a best move that
  changed, a score that dropped 25 cp or more, or a quiescence disagreement of 40 cp buys 50% more time.
* `ucifast` (UCI) switches those heuristics off for bullet and blitz (a plain 45% soft stop), `ucinormal` turns them on.

### Tablebases

APEX-Z reads **Syzygy** tablebases (`.rtbw` WDL and `.rtbz` DTZ), written in Zoomy from the algorithm of Fathom (MIT).
Syzygy is the only format that exists for 7 men; Nalimov and Gaviota stop at 6 and 5, so they are not supported.

```
setoption name SyzygyPath value /path/to/syzygy          (several folders separated by a colon)
setoption name SyzygyProbeDepth value 1
setoption name SyzygyProbeLimit value 7                  (largest number of men to look up)
```
* In the search a position with few enough men and no castling rights gets an exact result (win 30000 - ply,
  loss, or 0 for draws and for wins or losses cursed by the 50-move rule, because the engine does not count
  the 50-move clock). Captures are resolved first, as the tables require. Results are cached.
* At the root the moves are ranked with DTZ: a win keeps only the moves that reach the zeroing move soonest,
  a loss keeps the ones that delay longest, draws are all kept. If a DTZ file is missing the WDL file is used.
* Tables are not loaded up front: each probe opens the file, reads a few bytes and closes it, and a small
  per-worker cache keeps the decoded headers, so a 7-man set costs no memory. Only the first 64 workers probe.
* Tested: 2,800 random 3- and 4-man positions (35 table pairs) give the same WDL and DTZ as python-chess,
  both for the table decoder alone and inside the engine. **7-man files were not tested** (they are 140 TB;
  the code paths are the same, but the larger tables use longer symbol codes and pawn files that the 3- and
  4-man sets exercise only in part). Under-promotions are not generated in capture resolution (the engine
  only promotes to queens) and the en passant stalemate corner case is not handled.
* `tbprobe` in UCI mode prints the answer for the current position (a debugging aid).

### What v7.1 took from Stockfish

Measured with 100 ms games, colours swapped, random 8-ply openings (`nnue/match.py`; results are wins-draws-losses from the first engine's side, Elo with a 95% error):

* **Static exchange evaluation (SEE)** (`Features` bit 4194304): skips losing captures in quiescence and, at low depth, losing captures and quiet moves that lose material in the main search. +49 ± 55 over 100 games.
* **Reductions for late losing captures** (16777216): +45 ± 52 on top. Together the two are **+45 ± 39 over 200 games (78-70-52)**, so both are on by default (`Features` default 21233615; 262095 is the old default and plays exactly the old nodes).
* Tried and left **off** because they measured as no difference: ProbCut (8388608, +14 ± 57), a tempo bonus (67108864, -7 ± 54), threat terms for pieces attacked by pawns or left hanging (134217728, -14 ± 52). Piece-square tables fitted by least squares to the 600,000 TCEC scores lost outright (-35 ± 42 over 200 games; `nnue/fitpst.py` is the fitting script, nothing shipped).
* `nnue/bench.py` is a fixed-depth node and speed benchmark.

**Against Stockfish 11** (built from source, classical evaluation, its `UCI_Elo` limiter, which is only a rough scale at 100 ms a move): the old APEX-Z scored 16-4-40 (-147 ± 92) against `UCI_Elo` 2200 and 3-6-31 against 2600 (-301 ± 127); 7.1 scored 10-9-41 (-199 ± 92) against 2200 and 5-5-50 (-338 ± 120) against 2600. The differences are inside the error bars, so these games cannot show the +45. They put APEX-Z at very roughly 2000 to 2300 on that scale. The gain is tens of Elo, not hundreds: **APEX-Z is not near 3000.**

### NNUE (neural-network evaluation)

APEX-Z 7.0 can use a neural network (an NNUE with HalfKAv2 features, 45056 inputs per side, incrementally updated accumulators, integer arithmetic, written in Zoomy). What was built: the engine side (`apexz.nnue` is loaded at start; UCI options `EvalFile`, `UseNNUE`, `NNScale`, `NNDebug`; commands `nneval`, `hceval`), the training and data tools (folder `nnue/`: rules in Python, self-play data generator, trainer with a factorizer and mirrored boards, labeller, UCI match runner) and a test that checks the integer evaluation against a Python reference and every incremental update (castling, en passant, promotion, null moves, two threads) against a rebuild.

**What was measured, honestly:** no network is shipped and the engine plays with its hand-written evaluation, because every net I could train here played *worse*:
* a pure net trained on ~525,000 positions labelled by APEX-Z's own depth-7 search scored about 5% against the hand-written evaluation (100 games, 100 ms per move);
* a "residual" net (hand-written evaluation plus a net trained on what depth 7 finds beyond it) scored 18% at full weight and 26% at 40% weight.

The code runs at about 88% of the hand-written engine's speed, so speed is not the reason; the nets are simply less accurate than the tuned evaluation with this little data and no GPU (2 CPU cores). Public game archives would help only with much more data: ten or a hundred million positions labelled with game results or a strong engine's scores is the usual recipe. Nothing here shows that it would beat the hand-written evaluation, and I have not tried it.

**Search experiments.** Two search experiments are in as opt-in `Features` bits and both measured as no difference: 1048576 lifts the 22-ply search limit to 60 (and the array sizes that went with it; +12 ± 50 Elo over 120 games) and 2097152 is a set of modern pruning rules (improving flag, deeper reverse futility, adaptive null move, PV-aware LMR; +7 ± 39 over 200 games). Both stay off.

**TCEC games as training data.** `nnue/tcec_extract.py` turns the TCEC master archive (github.com/TCEC-Chess/tcecgames, PGNs whose move comments carry each engine's own score `wv=` and depth `d=`) into training lines: quiet positions (not in check, the played move is not a capture or promotion), depth 14 or more, no mate scores, 600,000 positions from about 11,000 games. A residual net (H=64, learns TCEC score minus the hand-written evaluation) trained on it overfits (validation loss about 0.12 against 0.01 on the training data) and loses to the hand-written evaluation: 11-76-13 at NNScale 50 (Elo -258 +- 79 over 100 games, 100 ms) and 22-51-7 at NNScale 20 (Elo -215 +- 71 over 80 games). No net is shipped. The extra cost of evaluating a net inside an engine written in Zoomy is part of why a net has to be clearly better to pay for itself. Fixed on the way: a FEN whose board field is longer than 63 characters (a position with about 30 pieces) ended the engine with an "array index out of range" error, in `position fen` (it was in every APEX-Z version; the token array is now 128 slots).

So **APEX-Z 7.0 is not measurably stronger than 6.2** (the strength gain of 7.1 comes from the SEE search features above, not from the net); with `UseNNUE false` (the default when no net file is present) it searches exactly the same nodes.

**NNUE version 2 (architecture only, off by default).** Ideas from current Stockfish networks, written from scratch (Stockfish is GPL, no code was copied): 32 king buckets with the board mirrored left to right (22528 inputs per side instead of 45056), a pairwise product of the two halves of each accumulator, a clipped and a squared copy of layer 1 feeding layer 2 plus a skip to the output, and one set of dense layers per piece-count bucket (8). The file magic is `APX2`; the engine loads `APXN` (version 1) and `APX2` files, `nnue/nnue2.py` is the integer reference and `nnue/train2.py` the trainer. `tests/test_apexz_nnue2.py` checks the engine against the reference on 144 random positions of every bucket, every incremental update against a rebuild (one thread and two) and that a version 1 file still loads. Stockfish's threat and pair input features were left out.

Trained on 3 million TCEC positions (eight extraction passes over the master archive, the labels are the TCEC engines' own scores at depth 14 or more; 5.96 million with mirrored boards, residual target = TCEC score minus the hand-written evaluation, H=64; 7.4% of the lines were duplicates, `nnue/dedupe.py` removes them): the version 2 net reaches the same validation loss as version 1 (0.160 at best, 0.163 at the end of 7 epochs; version 1: 0.162) but trains 2.5 times faster, and it overfits just as early (training loss 0.056). In play it is clearly worse than the hand-written evaluation: 82 games at 100 ms with NNScale 50, 25.5 points of 82 (about -140 Elo, error about 60), so the match was stopped. No net is shipped. The conclusion is the same as for version 1: the architecture is in place, what is missing is data, not code (Stockfish trains on billions of positions).

Retrained on 4.1 million TCEC positions of search depth 20 or more with the book plies skipped (`MIND=20 SKIP=16 RATE=1.0 nnue/tcec_extract.py`, then `nnue/dedupe.py`): the validation loss fell from 0.162 to 0.150 (the net explains 53% of the difference between the TCEC engines' score and the hand-written evaluation). Still worse in play at equal time: 5.5 of 24 games at NNScale 50 and 3.5 of 26 at NNScale 100. At equal search depth (5 plies) the older net scored 23-43-34 over 100 games (-38 +- 51), so the loss is mainly the cost of evaluating the net (about 2.5 times the time per node); the net itself is about even per ply, not better.

**Evaluation terms of v8 (bit 268435456, off).** Rook pair, doubled rooks, outposts, space, bad bishops, king file terms and passed-pawn count, fitted on the labelled data: +37 +- 41 over 200 games in one match, -15 over 192 in another and +5 over 149 (stopped early) in a third, so no measurable difference; it stays off.

### Time to reach a depth

Measured on v6.0, 1 thread, 2-core machine; in brackets the older v5.0.

| Depth | Opening | Kiwipete | Endgame |
|---|---|---|---|
| 12 | 0.71 s (0.52) | 2.80 s (1.41) | 0.28 s (0.14) |
| 13 | 1.00 s (1.22) | 3.75 s (2.48) | 0.57 s (0.22) |
| 14 | 1.50 s (2.24) | 7.13 s (3.56) | 0.91 s (0.31) |
| 15 | 1.83 s (2.98) | 11.89 s (6.47) | 1.02 s (0.57) |
| 16 | 4.51 s (5.64) | 14.51 s (10.34) | 1.78 s (0.92) |
| 17 | 13.38 s (7.49) | 28.17 s (15.38) | 2.82 s (1.77) |
| 18 | 17.40 s (15.94) | 33.65 s (24.01) | 5.08 s (4.25) |
| 19 | 26.62 s (19.47) | 44.41 s (49.69) | 7.33 s (5.22) |
| 20 | 44.16 s (24.27) | 82.27 s (77.08) | 7.69 s (6.88) |

The heavier evaluation and different pruning make v6.0 slower to reach a given depth than v5.0, but it plays much stronger (14 to 1 in the match above). Opening is the start position, Kiwipete is a tactical middlegame, the endgame is a rook and pawn ending.

---


## NNUE tools

_(Previously `nnue/README.txt`; the folder now points here.)_


The engine (../Apex-Z.zmy, v7.0) can evaluate with a small neural network, an NNUE with HalfKAv2 input features.
Everything in this folder is plain Python (numpy and scipy for training only).

```
  cm.py        chess rules in Python (legal moves, FEN, UCI moves) - perft-checked
  gen.py       self-play data:   python3 gen.py ENGINE DEPTH SECONDS SEED OUT.txt
               lines "fen|score|result": the engine's score at the given depth (white's view, centipawns),
               quiet positions only (no check, best move is not a capture), and the game result.
  nnue2.py     version 2 network: features, integer reference evaluation, file format APX2
  train2.py    python3 train2.py OUT.nnue EPOCHS H data...     (env NB, L1, L2, MIRROR, K, LAM, RESID) trains version 2
  nnue.py      the feature layout, the integer reference evaluation and the file format (apexz.nnue)
  train.py     python3 train.py OUT.nnue EPOCHS H data1.txt data2.txt ...     (env L1, L2, MIRROR, K, LAM, RESID, RCLIP)
  label.py     python3 label.py ENGINE in.txt out.txt   (adds the static evaluation as a 4th field, for RESID=1)
  match.py     A/B match over UCI with random 8-ply openings: python3 match.py GAMES MOVETIME_MS "A|Opt=v;Opt=v" "B|..."
  cmp_eval.py  compares the engine's `nneval` with nnue.py on many positions
```

#### The network
* Input: HalfKAv2 as in Stockfish 12-13: for each side's point of view, one feature per (own king square, piece plane,
  piece square): 64 x 11 x 64 = 45056 features per side (planes: own/enemy pawn, knight, bishop, rook, queen, and one for both kings;
  the board is turned over for Black).
* Layer 1 (feature transformer): 45056 -> H (H up to 64) per side, whole numbers (254 stands for 1.0), kept in an accumulator for every ply and
  changed by adding and taking away only the features a move changes. A king move rebuilds that side's accumulator.
* The two accumulators (side to move first) are clipped to 0..1 and go through dense layers 2H -> L1 -> L2 -> 1 (L1, L2 up to 16) with clipped
  ReLU; the file also stores the output scale K; weights are 16 bit whole numbers (1024 stands for 1.0). Everything is integer arithmetic, so the Zoomy engine and nnue.py
  give identical numbers (tests/test_apexz_nnue.py).
* Two ways to train: the plain one (net predicts the search score) and RESID=1 (net predicts score minus the engine's own static evaluation; the engine then uses hand-written evaluation + net). label.py adds the static evaluation to a data file. Neither beat the hand-written evaluation with 525k positions (see the main README); no net is shipped.
* Training uses the same layout in floating point, with a "factorizer" (a 704-row table shared by all king squares that is added to
  the king-square-specific rows while training and merged when the file is written), mirrored boards as extra data, Adam, and a loss on
  sigmoid(score / 400) blended with the game result.
* File: "APXN", H, L1, L2 (16 bit each, big endian), then the weights in the order of Net.save() in nnue.py.

#### Using it
    python3 zoomy.py Apex-Z.zmy --native -o apexz        (apexz.nnue next to the binary is loaded at start)
UCI options: EvalFile (a path), UseNNUE (true/false), NNScale (percent of the net's part, default 100), NNDebug (true: check the accumulators against a rebuild at every node, slow).
`nneval` (UCI) prints the static evaluation for the side to move.

#### Version 2 network (file "APX2")
Ideas taken from current Stockfish networks, written from scratch (Stockfish is GPL, no code is copied); off unless an APX2 file is loaded.
* King buckets with mirroring: 32 buckets (the own king square, turned so that the king is always on files a-d, with the board mirrored left to
  right when it is not) x 11 planes x 64 squares = 22528 inputs per side, half of HalfKAv2, so each weight sees twice the data.
* Pairwise product: each accumulator (clipped 0..254) is split in two halves; half 1 times half 2 / 254 gives H/2 values per side.
* Layer 1 -> L1 values c (clipped 0..127); layer 2 gets c and c*c/127 (a squared copy), and the output also gets a skip: c . skip weights.
* Output buckets: one set of layer 1, 2, output and skip weights for each piece count bucket, bucket = min(NB-1, (pieces-1) / 4), NB up to 8.
* File: "APX2", H, L1, L2, K, NB (16 bit each), then the feature transformer, then per bucket l1 weights, l1 bias, l2 weights, l2 bias, output weights, skip weights, output bias (nnue2.py Net2.save()).
* The engine loads APXN (version 1) and APX2 files by the magic; tests/test_apexz_nnue2.py checks the integer evaluation against nnue2.py, the incremental updates and the version 1 loader.
