# Instructions for AI assistants working on Zoomy

Read this file completely before you change anything. It tells you where Zoomy lives, how it is built, how to check your work and what the owner expects. (`CLAUDE.md` points here.)

## 1. What Zoomy is

Zoomy is a programming language that reads like English pseudocode ("Let numbers be called a, b and c", "while n is greater than 0:") and compiles to a real program. It has three backends from one front end:

| Backend | Flag | What it is |
| :-- | :-- | :-- |
| Python | `--python` (default for `--run`) | Generates Python. The most complete; the reference for behaviour. Can `use python's ...` libraries. |
| Native | `--native -o FILE` | A hand-written x86-64 assembler in Python producing a static, dependency-free ELF. Runtime in `runtime/zoomy_rt.asm`. Float mode by default, integer mode with `ints`. |
| WebAssembly | `--wasm -o FILE.wasm` | WASI module assembled by hand in `zoomy_wasm.py`; run under Node with `zoomy_wasm_host.js`, or in the browser playground. |

Text, lists and tables on native and WebAssembly are not built in: `zoomy_heap.py` *lowers* the program to a number-only program that uses one big heap array, and the library for that is Zoomy code in `zoomy_heap.zmy`.

Zoomy has no dependencies. Do not add any, and do not `pip install` anything.

## 2. Where everything is

- **Repository:** `https://github.com/TKS-3755/zoomy`, branch `main`. This is the only place Zoomy's compiler lives. Work from a clone of it and check `git log` first: the code moves quickly.
- **Other repositories (separate; never mix their files into the Zoomy repo):**
  - `https://github.com/TKS-3755/Apex-Z`: the APEX-Z chess engine. Ship nothing there unless it beats the previous version definitively.
  - `https://github.com/TKS-3755/Sovereign-Stratagem`: a board game written in Zoomy.
  - `https://github.com/TKS-3755/The-Chronicles-of-The-Whisper-light-Talon`: a story RPG written in Zoomy (native backend).
  These are programs *written in* Zoomy and good real-world tests of it. When one of them needs a compiler feature, add the feature to Zoomy properly (all three backends, tests, docs) rather than working around it.
- **Documentation (read these before touching the area they cover):**
  - `README.md`: overview. `docs/LANGUAGE.md`: grammar, statements, expressions, number modes, errors. `docs/BACKENDS.md`: bits, vectors, workers, files, system calls, the native subset, the heap and garbage collector, WebAssembly. `docs/TOOLS.md`: `--explain`, `--trace`, `zoomy fmt`, the language server, the tests and a map of the files. `CHANGELOG.md`: every release.
- **Source map:**
  - `zoomy.py`: command line and the native compiler. `zoomy_py.py`: parser, analysis and the Python code generator. `zoomy_grammar.py`: scoping, types and grammar checks. `zoomy_sentence.py`: the looser phrasings and voices. `zoomy_fmt.py`, `zoomy_suggest.py`: formatter and "Did you mean this sentence". `zoomy_runtime.py`: Python runtime. `zoomy_wasm.py` and `zoomy_wasm_host.js`: WebAssembly. `zoomy_heap.py` + `zoomy_heap.zmy`: text, lists and tables on native/WASM. `zoomy_big*.py/.zmy`, `zoomy_bdmath.zmy`, `zoomy_fmath.zmy`: big numbers and maths in Zoomy. `runtime/zoomy_rt.asm`: native runtime, built into a blob by `tools/build_runtime.py` (needs `nasm`).
  - `tools/`: `zoomy_lsp.py` (language server), `build_playground.py`, `migrate.py`, `bench.py`. `editors/vscode/`: extension. `nocalc/`, `nodoom/`: libraries written in Zoomy. `examples/`: programs (`learn/` lessons, `games/`).

## 3. How to start a job

1. Get the repository (clone it, or attach it to the session) and read `git log --oneline | head`, `CHANGELOG.md` (top entries) and the doc for your area.
2. Run the quick suite once so you know the baseline: `python3 tests/run.py --quick` (about a quarter of the full run). Know which checks were already red before you start.
3. Reproduce the problem or the missing feature with a small `.zmy` file, kept in a scratch folder (not in the repo), on **all three backends**:
   `python3 zoomy.py t.zmy --run`, `python3 zoomy.py t.zmy --native -o t && ./t`, `python3 zoomy.py t.zmy --wasm -o t.wasm && node zoomy_wasm_host.js t.wasm`.
4. Use `python3 zoomy.py t.zmy --explain` when a line is read differently than you meant, and `--trace` to follow an algorithm on the Python backend.
5. Decide where the change belongs (section 5) and make the smallest change that fixes the cause, not the symptom.

## 4. What to use, and when

- **Python backend** to learn what a program *should* do and for libraries; never as the only proof.
- **Native and WebAssembly** for anything the owner cares about at run time. A feature is not finished until it works, with the same output, on Python, native and WebAssembly (or the docs say plainly why one backend cannot).
- **`tests/run.py`** to check work (`--quick` while working, the full suite before a release, `-k NAME` for one area, `--list` to see the checks). Each check is its own process; failures print their output at the end.
- **`--explain` / `zoomy fmt`** to understand and normalise sentences. `fmt` must never change what a program means.
- **Fuzzers** (`tests/fuzz*.py`) after any change to the grammar, the heap lowering or code generation.
- **A subagent or second reader** for a review you want unbiased (give it the code, not your conclusion), or for large independent chunks such as one backend's share of a new statement. Do not delegate a check you could run in a few commands.
- **Search the web** only for things that really change (an OS or WASI detail, a CPU instruction). The language itself is documented in the repository.

## 5. How the code is organised: rules that bite

**Adding a statement or expression (the full checklist):**
1. Parser and analysis in `zoomy_py.py` (give the node a clear tuple shape; keep error messages in the project's plain-English voice).
2. Python code generation (`s_<kind>` method) and any helper in `zoomy_runtime.py`.
3. `zoomy_grammar.py`: register a scoping handler `r_<kind>`. A statement kind that is not registered there does not get its variables renamed inside functions (locals are renamed `name__N`), and the bug shows up only inside functions.
4. Native: a handler in `zoomy.py`; a new runtime routine goes in `runtime/zoomy_rt.asm` and the blob is rebuilt with `python3 tools/build_runtime.py`. Mind float mode versus integer mode (a number stored in float mode must be stored as a double).
5. WebAssembly: `zoomy_wasm.py` (and the host in `zoomy_wasm_host.js` if it needs a WASI call). WASI only reaches the preopened current directory: file paths must be relative there.
6. Text-level programs on native/WASM: `zoomy_heap.py` must know the statement (`infer_stmt` for types, an `st_<kind>` for lowering, and `ty_fn`/`lx_fn` for new expression forms); library helpers go in `zoomy_heap.zmy`.
7. Tests (a new `tests/test_NN.py` modelled on `tests/test_85.py` / `test_86.py`, and add it to `tests/run.py`), docs (`docs/LANGUAGE.md` or `BACKENDS.md`), `CHANGELOG.md`.

**Language details that trip people up** (read `docs/LANGUAGE.md` for the rest):
- Arithmetic is strictly left to right, except inside `Structurally:` blocks. Brackets are always honoured.
- Declarations: `Let numbers be called a, b and c` needs `and` before the last name; one name is `Let a number be called x`; flags are `Let flags named x and y`.
- A parameter or variable whose name ends in `s` can be read as a collection (`pennies`, `items`): name single things in the singular.
- `define` takes parameters and gives back a value; `routine` takes none. Comments in parentheses must not contain stray parentheses.
- Native heap garbage is collected only at safe points of top-level loops, not inside routines. A long-running program should drive its main loop from the top level.
- Native `read the terminal size` uses an ioctl only (0 when piped); WebAssembly reads `COLUMNS`/`LINES`.

**Releases.** The version is written in four places that `tests/test_versions.py` keeps equal: `VERSION` in `zoomy.py`, the `# Zoomy x.y` title and the badge in `README.md`, and the newest entry of `CHANGELOG.md`. A release means: change them all, add the changelog entry in the format of the previous ones, run the full suite, commit, push.

## 6. Quality bar and habits

- Verify, then claim. Run the thing; do not say a backend "should" work. Report failures and anything you could not run plainly.
- A fix needs a test that fails without it. A new feature needs docs and a changelog line.
- Match existing style. No new dependencies. No drive-by rewrites. Do not delete or weaken tests to get green.
- Example programs and lessons follow the owner's naming rules: **no abbreviated variable names**, and names that read like an English phrase (`remaining_health`, not `rh`). Programs must read like the language: plain sentences.
- Keep scratch files out of the repo (use a temp folder), and delete stray build outputs before committing.
- Do not install anything from PyPI. `nasm` and Node are used for the runtime and WebAssembly checks; if they are missing, say which checks you could not run.
- Never put the games or stories (Sovereign's Stratagem, The Whisper-light Talon) or the chess engine into the Zoomy repository.
- If a decision is genuinely the owner's (a language-design choice with two good answers, a release, deleting something), ask once, with the options and your recommendation. Otherwise decide, and say what you decided.

## 7. Git and publishing

- Commit as author `TKS-3755`, email `tonmoy.pheonexgameer@gmail.com`. Follow any attribution trailers your session gives you. Push to `origin main` only when asked or when the task says to ship.
- Small, focused commits with a message that says what changed and why. Do not rewrite published history.
- If you cannot reach GitHub with your normal tools, attach the repository through the session's GitHub connector instead of improvising a credential.

## 8. Finishing a task

Tell the owner, in a few plain sentences: what now works, how you checked it (which suites, which backends), what you did not or could not check, and any judgment call they may want to reverse. Offer one real next step if there is one.
