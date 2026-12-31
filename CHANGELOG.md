# Changelog

The Zoomy version is `VERSION` in `zoomy.py` (`python3 zoomy.py --version`); the newest entry here must match it. `tests/test_version.py` fails when they disagree, so a release means: change the number, add an entry here, run the suite.

The chess engine APEX-Z has its own repository and version since 7.2 ([github.com/TKS-3755/Apex-Z](https://github.com/TKS-3755/Apex-Z)); its history up to 7.2 stays below.

## Zoomy 9.2 (2026-12-31)

Arrays of one, two or three dimensions, and graphics for web pages.

* `Create an array of dimension 2 named M with 2 by 3 slots` (a matrix of exactly 2 x 3), `of dimension 3 ... with 2 by 3 by 4 slots` (a cube of exactly 2 x 3 x 4); one size, as in `with 4 slots`, makes every dimension that size; `of dimension 1` is a vector, the same as `Create an array named ...`. Index with `item (i, j) of M`, `item (i, j, k) of C` (row-major within the shape), and `set item (i, j) of M to v`; the indices count from 0, rows first. The parser rewrites them to the flat arrays the backends already have, so every backend gets them without change. Wrong index counts are errors. Known limit: only the total is checked for two- and three-dimensional indices, so an index past its row's end lands in the next row.
* Graphics for web pages (`--wasm-html`): `start the graphics with width W and height H`, `send the array A to the graphics as texture T with width W and height H`, `send the array A to the graphics as mesh M with C vertices` (8 numbers a vertex: position, normal, texture coordinates), `set the view and projection to the array M`, `set the light direction to X and Y and Z`, `draw mesh M with texture T and model matrix array A`, `clear the graphics to R and G and B`, `update the graphics frame`. WebGL2 in the browser, depth testing, one directional light. Native and Python builds refuse graphics with a message; plain `--wasm` does too. Example: `examples/graphics/lap_chase_3d.zmy`.
* Version numbers are gone from the code, docs and file names; `VERSION` in `zoomy.py` is the only place a version is written (plus this file's entries). `--help` no longer names a version.

## Zoomy 9.1 (2026-12-30)

Real-time terminal games: a program can wait for a time and read keys without stopping to wait for them. Native, Python and WebAssembly (Node.js) builds all do it.

* `wait N seconds` (Python backend: `wait` of a negative time waits for nothing, as the native build always did; it used to be a crash). Native: `nanosleep` in the runtime (entry +130).
* `turn on key mode` / `turn off key mode`: no line buffering and no echo, so a key is read the moment it is pressed. Native: `termios` ioctls in the runtime (entries +135, +140); the terminal is given back on every exit, including runtime errors. A standard input that is not a terminal is left alone.
* `read a key into k without waiting`: the next byte if one is waiting, else -1. Never waits. Native: `poll` plus a one-byte read (entry +145).
* New example `examples/games/lap_chase.zmy`: a real-time three-lap terminal racer with rivals, bends, hills and a km/h readout. Built on these statements.
* WebAssembly: `wait N seconds` is one `poll_oneoff` call with a clock subscription, so Node.js sleeps for real (`Atomics.wait`); a page cannot sleep, so it spins until the time has passed. `read a key ... without waiting` uses the same readiness check as `read the waiting input`. `turn on key mode` is a host call (`zoomy.key_mode`): Node.js runs `stty -icanon -echo min 0 time 0` on the terminal and puts the saved settings back on exit, including after a runtime error; the web page does nothing with it.
* Big Numbers: `wait` takes the low 64 bits of the number as seconds (native and WebAssembly), and `read a key into k without waiting` reads a key as a Big Number (-1 when none is waiting).
* Fix (Big Numbers): converting a negative 64-bit value to a Big Number (`bn_small`) gave the positive value 2^64 - 1 for -1 and other negative values. Sign extension now sets every high limb, tested by the key and wait checks.
* `examples/games/lap_chase.zmy` now uses the hills: going uphill slows the car and downhill speeds it up, and the screen shows the road's slope.
* `tests/test_keys.py` covers piped input, that `wait` really waits (and a negative wait does nothing), Big Numbers waiting and reading keys, key mode on a real pseudo-terminal (a key arrives with no Enter, and the terminal is restored after a normal exit and after a runtime error), on all three backends.
* Still not available: key mode in a web page (a page has no terminal to change); `read a key into` an array item on WebAssembly (the same limit `read` has there today).

## Zoomy 9.0 (2026-12-29)

* New logo: a sliced Z bridges pseudocode (grey lines, orange) and compiled code (`>_`, pink). The lettering is drawn as shapes, so it looks the same on every computer.
* The native and WebAssembly garbage collector now also runs in functions and routines, including recursive ones and ones called in the middle of an expression (long runs there ran out of memory). In WebAssembly, such programs keep the variables of non-recursive functions in globals. New heap cases `gc5.zmy`, `gc6.zmy` and checks in `tests/test_gc.py`.
* Fix (native, WebAssembly): a program that used `sine`, `cosine`, `tangent`, `arctangent`, `natural log` or `exp` together with text, lists or tables was refused. It now builds. New heap case `math1.zmy`.
* Tables are much faster in native and WebAssembly builds: lookups use a hash index instead of comparing every key (150,000 entries used to take minutes to fill). Order, printing and results are unchanged. New heap case `table3.zmy`.
* `read the waiting input` now works in WebAssembly builds (it always gave 0). The module asks with WASI `poll_oneoff`; `zoomy_wasm_host.js` answers it itself because Node's own version does not report when input can be read, and the web page answers that its input box is ready. The question waits up to 1 ms, because `wasmtime` reports nothing waiting when asked to wait no time at all.
* Fix (Python backend): `read the waiting input` gave 0 when the next bytes had already been read into Python's buffer (several lines sent in one burst). It now gives 1, as the native build does.
* Fix (tests): `tests/test_waiting_input.py` printed no `0 failures` line, so `tests/run.py` reported it as failed although every check passed.

## Zoomy 8.9 (2026-12-26)

One new statement, for programs that must keep listening while they work (a UCI chess engine that has to hear `stop`).

* `read the waiting input into n` gives 1 when a byte of standard input can be read right now without waiting, or when the input has ended, and 0 otherwise. Native: `poll` with a zero timeout (runtime entry +125); Python: `select`; WebAssembly: always 0. `tests/test_waiting_input.py` covers it.
* APEX-Z uses it for `go infinite` / `go ponder` and `stop` (see its changelog).
* Fixes from an outside review (formerly listed under 8.8): building with a custom `--heap-slots` or `ZOOMY_GC_STRESS=1` no longer leaves temporary library files behind; `include X as m` stops with a clear error when the library has a top-level name that is also a plain word of the language; dead code removed in `lex`, `compile_python` and `zoomy_heap.py`.

## Zoomy 8.8 (2026-12-23)

Tighter code for array updates. Programs compile to the same results as before.

* `set item K of A to item K of A <op> V` (xor, or, and, add, and so on) with a computed key `K` now works out `K` once, checks it once and reads and writes the element through the same address, instead of twice. A computed key on the right of an operator (`x + item (i * 8 + j) of table`) is loaded straight into `rcx` without going through the stack. `ZOOMY_NO_RMW=1` and `ZOOMY_NO_DIRECTLOAD=1` turn them off.
* Out-of-range keys still stop with the same error. `tests/test_rmw.py` builds each shape both ways and compares output and errors.
* Measured on APEX-Z: 3.5 % fewer executed instructions (callgrind, 3 positions of 30 000 nodes), searches identical (nodes, score, best move) to 8.6 and 8.7. Wall-clock time moves by less than this machine's 3 to 9 % noise, so the claim is instructions, not seconds.

## Zoomy 8.7 (2026-12-20)

Grouped commands, and faster native code. Programs compile to the same results as before.

**Grouped commands** (one sentence, several things; every form below is rewritten into plain statements, so it stays native and works on all three backends):

* `set a, b and c to 0`: one value for every name, worked out once (`set a, b to random between 1 and 6` gives both the same number).
* `set a, b to 1, 2`: one value for each name, all read before any is changed, so `set a, b to b, a` swaps and `set a, b to b, a + b` is a Fibonacci step. Values that need an order get one; a cycle uses a hidden variable.
* `swap a and b`, `swap a with b`, `swap item 0 of scores and item 1 of scores`, `swap items i and j of scores` (also `swap ... if ...`).
* `add 1 to a, b and c`, `increase a, b by 2`, `multiply a, b and c by 3`: commas work as well as `and` between the names.
* `append 1, 2, 3 to scores`; `read a, b and c`.
* `Let numbers be called a, b and c and set them all to 0` (also `each of them`, `all of them`).
* Mixing with the older forms still works: `set a, b to 1, 2 and c to 3`.
* New errors: a name twice in one `set`, a different number of names and values, `swap` with nothing to swap with. `tests/test_group.py` checks every form on the Python, native and WebAssembly backends (a bubble sort with `swap` included).
* `fmt` accepts the hidden `__g` variables the group forms make.

**Faster native code** (integer mode):

* Division by a constant is a multiply by its reciprocal instead of `idiv`: `n / 7`, `n mod 1000003`, `remainder of n divided by 641` (any constant from 3 to 2^31, powers of two were already shifts). `ZOOMY_NO_MAGICDIV=1` turns it off. Checked against the hardware divide for 25 constants and random and edge values on every build (`tests/test_magicdiv.py`, plus 83 000 comparisons by hand): 1.4x on a loop whose body is a `mod`.
* A program with no functions or routines keeps its four hottest variables in registers without `--regs` (`ZOOMY_NO_AUTOREGS=1` turns it off): 3.6x on a plain counting loop. Programs with functions keep the leaf-function allocation. `tests/test_autoregs.py` builds crafted programs and every native example both ways and compares the output.
* Fix: with `--regs`, the first four program variables were never eligible for a register (the check protected 8 runtime slots; the runtime owns 4).

## Zoomy 8.6 (2026-12-18)

Native and WebAssembly backends can now do what a real program needs, so a large game can run without the Python backend.

* New statements: `open the file named by ARR for reading|writing|appending`, `write the byte E to the written file`, `close the written file`, `delete the file named by ARR`, `read the environment variable named by ARR into ARR2 and store the length in N`, `read the terminal size into COLS and ROWS`.
* Text-level forms work on all three backends: `write ... to file`, `append ... to file`, `read file ... into`, `file X exists`, `delete file`, `environment variable "NAME"` (empty text if unset), `terminal width`, `terminal height`.
* Native `terminal size` uses the terminal ioctl only (0 when piped); WebAssembly reads `COLUMNS` and `LINES`. WebAssembly files live in the preopened current directory (relative paths).
* WebAssembly: heaps up to about 4 GB (`--heap-slots`), fixed large-address global initialisers.
* Fix: the scoping pass now renames the target variables of the new statements inside functions.
* Tests: `tests/test_86.py`, `tests/test_wasm_heap.py`.

## Zoomy 8.5 (2026-12-13)

Found by writing a large collection of example programs (`examples/learn`, `examples/games`) and playing them.

* `Let numbers be called a and b and c` is accepted: `and` may join every name, not only the last one.
* Native compiler: `set array to 1, 2, 3` on a fixed-size array now builds as machine code (it is expanded into one store per value).
* Error messages: a name that ends in `s` (`sides`, `turns`) is read as a collection; the "cannot take the remainder of a list" error now says so and suggests a singular name.
* "Did you mean" suggestions never change the number of `{` `}` in a line, so they no longer break `{placeholders}` in strings.
* Examples: 25 lessons and 9 games (`examples/learn`, `examples/games`), written to the rule that no name is abbreviated and that code reads like English. Games that echo the genre of commercial titles carry a "for educational purposes" disclaimer and original names. `tests/test_example_collection.py` builds and plays them all.

## Zoomy 8.4 (2026-12-09)

* Fix: a name that is also a statement word (`stop`, `slot`) can end a list of names: `Let numbers be called total, slot and stop` is one declaration, not a declaration plus a statement.

* Several assignments in one sentence: after `set a to ...`, each further `and PLACE to VALUE` is another assignment, so the repeated `set` can be left out: `set row to item sq of rowof and fl to item sq of colof`, `set item 16 of letter to 71 and item 17 of letter to 87`. It mixes with the older pipeline (`set x to 3 and add 4 and y to x + 1`) and works on every backend. A boolean `and` is not affected: the new reading only applies when the name after `and` is followed by `to`.

## Zoomy 8.3 (2026-12-06)

Smaller code, so more of it fits in the CPU's instruction cache; programs compile to the same results as before.

* Dead stores are dropped: a `Let a number be called x` (a store of 0) whose value is overwritten before any read, and any other `set` nobody reads, produce no code (`ZOOMY_NO_DSE=1` turns it off). APEX-Z shrinks by 3.6 % and runs about 4 % faster with identical node counts; a simulated 32 KB instruction cache misses 15 % less.
* `--layout FILE` places the functions named in FILE (hottest first) together at the start of the code, and the rest after them. `tools/hot_layout.py program.zmy input.txt hot.txt` makes such a file from a callgrind profile. On APEX-Z it cut the simulated instruction-cache misses by another 28 % (the hot code, 99 % of the instructions run, is 36 KB of the 188 KB) and gave about 0 to 2 % more speed on the test machine.
* `ZOOMY_LAYOUT=:reverse` puts every function in the opposite order; the test suite passes with it.

## Zoomy 8.2 (2026-12-03)

Speed and memory; programs compile to the same results as before.

* Native arrays larger than the 4 MB frame spill into a shared mmap region; arrays may be larger than 2 GB (only the start must lie below 2 GB); the native heap size is configurable (`--heap-slots`, `ZOOMY_HEAP_SLOTS`).
* `--map FILE` writes the address of every function, for profiling with a sampler.
* Tiny `define` functions (set statements, then one `give back`) are expanded at the call (`ZOOMY_NO_INLINE=1` turns it off; `--trace` turns it off).
* Leaf functions with many hot variables also use rbx and r12-r14; array indexes held in a register are checked once and not again until the register changes; `lea` for register additions; non-recursive functions skip the extra call and return in their entry code.
* Recursive functions save only the variables that are still live at a recursive call (`ZOOMY_NO_LIVESAVE=1` turns it off).
* Measured on APEX-Z, same node counts: about 1.01 to 1.16 million nodes per second on the test machine (+11 to 15 %).
* Libraries: NoCalc `extra.zmy`; NoDoom 3D renderer (`gfx`, `render3d`, `rays`); modernised examples.
* New tests: big memory, NoCalc extra, NoDoom, examples, recursion and speedups.

## Zoomy 8.1

Native `sin cos tan atan ln exp` of floats through `zoomy_fmath.zmy` (accuracy test `tests/test_fmath.py`).

## Zoomy 6.3 and earlier

6.3 general 64-bit integer instructions and the register code generator; 6.1 integer mode; 5.6 unsigned integers; 5.5 workers (shared memory, processes), integer mode and the bitwise statements. Older history is not recorded here.

## APEX-Z 7.2

Four search fixes, found by an audit of the search and tested one at a time with fastchess (balanced openings, 20k nodes per move, 1 thread, SPRT [0, 12] Elo), then together. Default `Features` is now 13537758150607.

* Captures that give up a bigger piece for a smaller one are demoted only when SEE says the exchange loses (bit 2^36): +47 +- 27.
* The transposition table is probed and stored at depth 1 (2^38): +25 +- 19.
* Reverse futility pruning to depth 8, margin 85, +40 when the evaluation is rising (2^42): +30 +- 21.
* Late move pruning halves its move count when the evaluation is not rising (2^43): +25 +- 18.
* All four together: +68 +- 32 at 20k nodes; see `SEARCH-ROADMAP.md` for the rejected experiments and the 80k-node check.
* Killer moves are private to each search thread (they were shared by the helper threads); UCI option numbers may have 16 digits.

## APEX-Z 7.1

Static exchange evaluation (SEE) prunes losing captures and late losing captures are reduced: +45 +- 39 Elo over 200 games, on by default.

Since 7.1, in the source but off by default (UCI `Features`, see the header of `Apex-Z.zmy`): `go nodes N`, pawn hash, correction history, node-type reductions, eval trend, self-calibrating reductions. None of the first group measured stronger at 20k nodes; see `SEARCH-ROADMAP.md` for the log.

## APEX-Z 7.0

Optional NNUE (HalfKAv2). Not measurably stronger than 6.2, so off by default. `Features` 1048576 lifts the 22 ply limit to 60; 2097152 is a modern pruning set (neither measured stronger, both off).

## APEX-Z 6.x

6.0: tapered evaluation, safe mobility, king safety, pawn cache; two-entry TT buckets with ageing and a `Hash` option; history with gravity, continuation and capture history; staged move generation; singular extensions with multi-cut and double extensions; PV-stability and node-based time control; automatic depth (14 / 13 / 17 plies); optional PEXT tables.

## APEX-Z 2.1 to 5

2.1 rewrite on Zoomy 5.1 (loops, functions, recursion); 3.0 real search (iterative deepening, aspiration windows, PVS, TT, null move, LMR/LMP, futility, razoring, check extensions, quiescence, killers and history); 3.1 richer evaluation, mate-distance pruning, internal iterative reduction; 4 UCI and Polyglot books; 5 magic bitboards.
