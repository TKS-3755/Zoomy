# Apex-Z classical engine: search and speed roadmap

Goal: make the hand-written engine (no NNUE) stronger, with evidence. Nothing is "better" until it wins at **equal time** with a stated error bar.
Machine: 2 cores, so every experiment is expensive. That shapes the plan: build cheap, low-noise measurements first, use games only to confirm.

## 0. Measuring (do first; without it every later number is noise)
| tool | what it gives | cost |
|---|---|---|
| fixed-node self-play (`go nodes N`) | removes timing noise; same result on every run | needs a `nodes` limit in UCI |
| SPRT script (early stop, H0 = 0 Elo, H1 = +5) | stops a match when the answer is clear | small script on top of `match.py` |
| bench (fixed depth over ~40 positions) | node count + nps: any change that should be speed-neutral must not move it | exists in `nnue/bench.py` |
| search statistics (`info string stats`) | first-move cutoff %, TT hit %, LMR re-search %, null-move cut %, nodes per depth | small counters in the engine |
| `Features` bitmask | every new idea ships behind a bit, so one binary A/B-tests itself | raise the option max |
Rule: a feature is switched on by default only after >= 1500 games (or an SPRT accept) at 100 ms and again at 400 ms, and the README gets the measured number.

## 1. Known techniques Apex-Z does not have yet (high prior, cheap)
1. **Correction history** (pawn / material / non-pawn keyed corrections of the static eval; also used for pruning margins). Typically the largest single gain left in a classical search.
2. **Node-type-aware reductions**: reduce more at expected cut nodes, less at PV nodes, less when the TT move is a capture, more when the TT move is noisy; deeper/shallower re-search after a reduced search.
3. **TT probe in quiescence** + storing quiescence results; stand-pat from the TT static eval.
4. **Fifty-move and repetition aware eval**: scale the score toward 0 as the halfmove clock grows; 2-fold repetition inside the search tree.
5. **Time manager**: stop early when the best move holds a large share of the nodes and the score is stable; give more time after a fail-low or a score drop (node-fraction + stability).
6. **Endgame scaling**: opposite-coloured bishops, pawnless endings, KPK bitbase (small, exact), KBN corner drive, rook-pawn draws. Scale factors on the eval.
7. **Quiet-check generation at the first qsearch ply** and check evasions that are not stand-pat.

## 2. Synthesised ideas (new combinations; each one has an offline metric so it can be judged before spending games)
A. **Self-calibrating LMR.** Reductions today come from a fixed ln(depth)*ln(move) table. Instead keep a running estimate of the re-search rate per (depth, move-number bucket, node type) and nudge the table so every bucket re-searches about 12-20 % of the time. Hypothesis: robust to eval changes and to time control, no hand tuning. Metric: re-search rate, bench nodes, games.
B. **Learned move ordering.** Logistic model over features of a move (TT, SEE sign, victim/attacker, main history, continuation histories, capture history, killer, counter, gives check, PST delta) trained on the engine's own search logs (label: "caused the cutoff"). Metric: first-move-cutoff % and nodes to depth, measured offline on logs before any game.
C. **Calibrated pruning margins.** Futility/razoring/reverse-futility margins are constants. Log |search score - static eval| by depth and phase, set each margin at a fixed quantile (and adapt it with the correction-history residual). Metric: wrongly pruned best moves per 1000 nodes vs nodes saved.
D. **Search-informed eval blending without a net**: use the correction history as a small online-learned eval residual (keyed by pawn structure + material) that is reset per game. Cheap cousin of NNUE with none of its cost.
E. **Pruning by trend instead of a flag**: replace the boolean `improving` by the eval trend over 2 and 4 plies (continuous), used in LMR, LMP and futility.
F. **Best-move-stability reductions** inside the search: if a node's first move has been best on the last 3 iterations, reduce the other moves one more ply at the root only (root-level search shaping).
G. **ProbCut and multi-cut re-tune** (both exist and are off or marginal): tune thresholds with SPSA at fixed nodes.

## 3. Speed (Elo per doubling of nps is roughly +50..70, so this competes with everything above)
- Profile the compiled engine (`perf` if available, else counters): move generation, make/unmake, eval, TT, history updates.
- Compiler work that helps the engine and every other program: more `--regs` candidates, inlining small `define`s, bounds-check hoisting in loops over fixed arrays, `popcnt`/`tzcnt` use already present (`pext`/`pdep` for magic-free attacks is an option).
- TT: prefetch-like ordering (compute the index early), smaller entries (two entries per 16 bytes).

## 4. Eval (offline metric: loss on the 4.1M TCEC depth-20 labels, no games needed to reject)
- Add a term, refit all weights by regression (`fitfeat.py`/`fitsub.py`), keep it only if held-out loss drops: threats on pieces, passed-pawn support/blockers, king-attack weights, rook on open/semi-open files tuned, bishop pair by pawn count, mobility by piece with safe squares.
- Then confirm with equal-time games.

## 5. Order of work
1. Phase 0 tools and baselines (nps, bench nodes, search statistics, SPRT).
2. 1.1 correction history, 1.2 node-type reductions, 1.3 qsearch TT, 1.5 time manager (each one SPRT-tested alone, in this order).
3. Speed profile; fix the top two hotspots (compiler or engine).
4. Ideas A, C, E (cheap, mostly parameters/logic), then B (needs logging + training), then D.
5. Eval terms (section 4) in parallel with games because they use the other core's idle time.
6. Every result goes in `depth_benchmark.md` or this file, including the ones that failed.

## Results log (fixed nodes, 1 thread, `nnue/sprt.py`, colour-swapped pairs, base = Features 21233615)
| experiment | Features bit | games | result | decision |
|---|---|---|---|---|
| 1.1 correction history, pruning only (pawn-keyed, per side, 16384 slots, weight min(depth+1,16)/256, cap 100 cp) | 536870912 | 2000 @20k nodes | -10.4 +- 12.4 | off |
| 1.1b same, also in quiescence stand-pat | 536870912 + 1073741824 | 2000 @20k nodes | -0.5 +- 12.5 | neutral, off. Offline metric: mean abs(search - eval) fell from 29.2 to 23.9 cp (-18 %), but that did not become strength at this node count |
Lesson: the correction must be applied everywhere the eval is used (leaves and pruning), otherwise the tree is inconsistent. 20k nodes is shallow for a table that has to learn; re-test at 100k+ nodes before discarding.
| 1.2a expected-cut-node reduction +1 (is_cut flag flipped parent to child) | 2147483648 | 2000 @20k nodes | -9.6 +- 12.5 | off |
| 1.2b reduce +1 when the TT move is a capture | 4294967296 | 2000 @20k nodes | -1.9 +- 12.5 | off |
| E eval-trend reduction (+-1 when the eval rose/fell by 80 cp over two plies; continuous `improving`) | 8589934592 | 2000 @20k nodes | +1.2 +- 12.3 | neutral, off |
| A self-calibrating LMR (per depth/move-number bucket, target 10-30 % re-search) | 17179869184 | 1220 @20k nodes | -36.9 +- 16.1 (H0 accepted) | rejected. Measured re-search rates are only 0-8 % in nearly every bucket, so the target pushed everything toward MORE reduction |
| LMR one ply less for late moves | 34359738368 | 800 @20k nodes (interrupted) | -11.7 +- 19.6 | off |
Also: `feature()`/`use()` now use bitwise and instead of divide+mod (identical search, about +1 % nps). Profile (sampled with gdb + `zoomy.py --map`): search 20 %, pick_best 13 %, eval and movegen the rest.
Reading: the engine's reduction table has already been tuned against its own history/improving terms; extra textbook reductions do not add anything measurable here. The measurement floor at 2000 games is about +-12 Elo, so only effects bigger than that can be found: next, speed (nps), time management and eval terms, where gains are larger than +-12.
