# Tools, tests and files

`--explain`, `--trace`, the formatter, editor support, the playground, migrating old programs, the test suite and a map of the files. Back to the [overview](../README.md) or the [documentation index](README.md).

## Tools

### `--explain`
`--explain` shows how every line was read and why, without compiling or running anything:
```
    python3 zoomy.py lesson.zmy --explain
    2 ~ Kindly initialise x to a dozen
          I read this as:
              set x to a dozen
            because 'Kindly' is only a polite or chatty opening, so it is ignored
            because 'initialise' is a formal way to say 'set'
```
`=` marks a line that was already plain, `~` one that was read differently. A line that cannot be read still gets everything before it, then the error.

### `--trace`
`--trace[=N]` runs the program on the Python backend and shows each line as it runs, with the variables it changed (the first 200 steps, or N); the program's own output appears in between, in order. It is made for stepping through an algorithm: `[line 5] add i to total` is followed by `total = 6`. It follows function calls (indented), skips the line that only defines a function, and does not work with `extern`.

### `zoomy.py fmt`
`zoomy.py fmt` puts a program in one consistent style: `python3 zoomy.py fmt lesson.zmy` prints it, `-w` rewrites the file, `--check` is for scripts (exit 1 if a file would change), `--diff` shows what would change. A line that is already plain is kept word for word (re-indented to 4 spaces per level); a line in another voice, or with several actions, is rewritten as the plain statements `--explain` shows. Comments, a line broken over several lines and one blank line between groups stay. It never changes what a program does: the formatted program must compile to exactly the same code as the original, and a rewrite that would change it is left as written (a program that cannot be read is refused).

### Whole-sentence suggestions
When a line cannot be read, Zoomy tries small repairs of that one line (a misspelt keyword, a missing little word such as `to`, a stray word, a missing colon) and, under the error, prints `Did you mean this sentence: repeat 3 times:` - but only if the program really gets past that line with the repair. If nothing close reads, it says nothing rather than guess. (`tests/test_suggest.py`) The search for a repair gives up after 3 seconds, so a very big program with a mistake in it does not wait minutes before the error shows.

### Editor support
`tools/zoomy_lsp.py` is a small language server (standard input/output, no dependencies) for any editor that speaks LSP: red squiggles for up to 10 errors at once, a quick fix that applies the `Did you mean this sentence` suggestion, hover that shows how a line was read (the `--explain` text), and format-document (`zoomy fmt`, only when the program's meaning is unchanged). `editors/vscode/` is a VS Code extension: syntax colours (a TextMate grammar that works by itself) and a thin client that starts the server (run `npm install` once in that folder; the server is tested by `tests/test_lsp.py` and the extension's own code by `tests/test_vscode.py` under node with stand-ins for VS Code's modules - it has not been run inside a real VS Code).

### Browser playground
`playground.html` is one file: open it in a browser and write Zoomy on the left; the page checks your program as you type (plain-English error, a one-click `Change to: ...` fix), runs it (with a box for its input and a Stop button for programs that never end), and has tabs for how each line was read and for the generated Python, plus Format and a few examples. The whole compiler runs in the page through Pyodide (Python in WebAssembly), so nothing is sent anywhere - and because it uses the Python backend, text, lists, tables and Big Numbers all work (not only numbers). It loads Pyodide from a CDN, so the first visit needs a connection; `python3 tools/build_playground.py --pyodide URL` rebuilds it against your own copy. `tests/test_playground.py` drives it in a headless browser when `ZOOMY_PYODIDE` points at a Pyodide folder (it skips otherwise).

### Moving old programs
`python3 tools/migrate.py old.zmy -o new.zmy` rewrites an old-style program in the new grammar
(adds the `Let` lines, drops `global`, turns `allocate array` into `Create an array ... with N slots`, and rewrites the older phrasings such as `calculate absolute value of x store in y` into `calculate the absolute value of x and store the result in y`; `--numbers` assumes numbers for names it can't type). `--wording-only` applies just the phrasing changes to a program that already uses the new grammar. The older phrasings are compile errors (the message shows the new wording), so run the migrator on an old program first.

The statements that take an object always read as sentences, so the older shorter forms are errors that name the new form: `calculate the absolute value of x and store the result in y`, `count the set bits of x`, `count the trailing zeros of x`, `isolate the lowest bit of x`, `reverse the bytes of x`, `extract the bits of x using the mask m`, `read the next byte into c`, `read the next character into c`, `convert the character 'a' to a number and store the result in n`. `tools/migrate.py` rewrites old programs (see "Moving old programs" above).

---

## Tests
```
    sh tests/run_all.sh            (parallel: about 2.5 minutes on 2 cores; add --quick for the everyday tier, about 1 minute)
```
`sh tests/run_all.sh` runs the checks in parallel (about half the time on 2 cores, less on more); `sh tests/run_all.sh --quick` is the everyday tier (about a minute: the same checks with smaller random samples). `-k word` runs only the checks whose name contains `word`, `-j N` sets the number of processes, `--list` shows the checks. Use the full suite for a release.

What the suite checks:

* **Random programs** (formulas in both modes, pipelines, multi-target, `convert`, `Structurally` blocks, `and`/`or`/`not`, native loops, functions, recursion, flags and indexing) are compared with an independent reference interpreter that works on the program tree, not the text, in native, gcc and Python-backend modes (`tests/fuzz.py`); plus number formatting, a NaN/inf comparison matrix and input parsing.
* **Language and libraries:** every NoCalc routine against Python's `math` (native and Python), native-only programs, ~50 language tests, the sentence grammar of the looser phrasings, and every program in `examples/` (all must compile; the chess engine, hangman and the lessons also play a scripted session).
* **Integer mode and the machine:** integer mode, bit operations, workers, raw byte/seek/clock tests (`tests/test_ints.py`, `tests/test_io55.py`, `tests/test_workers.py`), vectors (`tests/test_vector.py`), the optimization flags (`tests/test_opt.py`) and the code generator (`tests/test_codegen.py`).
* **WebAssembly:** `tests/test_wasm.py` compares WebAssembly with the native build, and `fuzz.py --wasm N` does the same for random programs; both need Node.js.
* **Native text, lists and tables:** `tests/test_heap.py` compares hand-written programs (`tests/heap_cases/`) against the Python backend, and `tests/fuzz_heap.py` does the same for random programs; `tests/test_gc.py` checks the garbage collector.
* **Big Numbers and Big Decimals:** `tests/test_big.py`, `tests/test_big_backends.py`, `tests/test_bigdec.py` and `tests/test_bdmath.py` (see [Number modes](LANGUAGE.md#number-modes)).
* **Wording:** `tests/test_voices.py` (chatty / formal / old-fashioned wording), `tests/test_explain.py` (`--explain`, `--trace`), `tests/test_suggest.py`, `tests/test_fmt.py` and `tests/test_modules.py`.
* **Editors and playground:** `tests/test_lsp.py`, `tests/test_vscode.py` and `tests/test_playground.py`.
* **APEX-Z:** perft, UCI and Polyglot tests, and `tests/test_apexz_nnue.py`.

**Grammar fuzzing.** `tests/fuzz_grammar.py` writes a random program in the plain style and again in many other phrasings (trailing `if` / `unless` / `while` / `until`, one-line `if ... then ... otherwise ...`, `S twice`, statements joined with `;` / `then` / `, and`, filler words, `And` / `Also` links, `Print x.` sentences, every voice above, number words, contractions). Every phrasing means the same thing, so the compiler must produce *exactly the same Python* for all of them; a difference is a grammar bug. (It found one: `print "hi" twenty one times` was refused.)

`runtime/zoomy_rt.asm` is the native runtime (`tools/build_runtime.py` re-embeds it; needs NASM). `zoomy_runtime.py` is the Python runtime.

The test suite is not included in the official release, you have to download the `DEV` version to get the suite.

---

## Files

**Compiler**

* `zoomy.py` command line + native compiler
* `zoomy_py.py` full-language front end + Python code generator
* `zoomy_grammar.py` scopes, types and grammar checks
* `zoomy_sentence.py` the looser-phrasings sentence layer (and the voices)
* `zoomy_fmt.py` and `zoomy_suggest.py` the formatter and the "Did you mean this sentence" suggestions (used by the playground build)
* `zoomy_runtime.py` the Python runtime · `runtime/zoomy_rt.asm` the native runtime
* `zoomy_consts.py` the built-in constants
* `zoomy_wasm.py` WebAssembly compiler (`zoomy_wasm_host.js` runs its modules under Node.js)
* `zoomy_heap.py` + `zoomy_heap.zmy` native text, lists and tables
* `zoomy_big.py` + `zoomy_bignum.zmy` Big Numbers for the native and WebAssembly compilers (the arithmetic library is Zoomy)
* `zoomy_bigdec.zmy` the same for Big Decimals · `zoomy_bdmath.zmy` sine, cosine, tangent, arctangent, log and exp for Big Decimals (Zoomy)

**Libraries and programs**

* `nocalc/` numeric library (written with `Structurally` formulas; compiles to an ELF; `include nocalc's extra` adds exp, hypot, atan2, asin, acos, sinh/cosh/tanh, factorial, gcd, sort, median, cumsum, matrix multiply, polynomial value/integral, trapezoid and Newton root finding)
* `nodoom/` a small zero-dependency 3D engine written in Zoomy (compiles to an ELF): `gfx.zmy` (framebuffer + depth buffer, pixels, lines, rectangles, 24-bit ANSI / ASCII / PPM output), `render3d.zmy` (camera, meshes: cube, pyramid, sphere, tiled floor; near-plane clipping, back-face culling, Lambert shading, z-buffered triangles), `rays.zmy` (exact DDA grid raycaster with brick textures, fog and wall-sliding collision) and `nodoom.zmy` (interactive demo, `M` switches renderer); `nodoom/preview.png` shows both; `tests/test_nodoom.py` checks it (`include nodoom's render3d`, `include nodoom's rays`)
* `examples/` example programs: `hello`, `fizzbuzz`, `factorial`, `primes`, `temperatures`, `wordcount`, `guess`, `tictactoe`, `hangman`, `calculator`, `ecosystem_sim`, `python_libs`, `nocalc_demo`, `sieve` (5 million numbers, native), `floatmath` (native sin/cos/atan/ln/exp), `render3d` (a 3D scene in ASCII art with NoDoom), `zoomy5_manual`, a gradient-descent lesson, and the APEX-Z chess engines
* `tests/` · `tools/` (`migrate.py`, `zoomy_lsp.py`, `build_playground.py`, `build_runtime.py`, `bench.py`)

**Editors and web**

* `playground.html` browser playground · `editors/vscode/` VS Code extension
* `logo.svg`, `icon.svg`

Only the compiler and tools are included in the base version. To get the modules, example programs and the chess engine, you have to get the `DEV` version.

---
