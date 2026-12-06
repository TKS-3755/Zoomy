# Zoomy 8.3
<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="zoomy_logo_dark.svg">
    <img src="zoomy_logo.svg" alt="Zoomy — Pseudocode that compiles" width="660">
  </picture>
</p>

<p align="center">
  <b>A programming language that reads like English, and compiles to a real program.</b><br>·
  <a href="docs/README.md">Documentation</a> ·
  <a href="CHANGELOG.md">Changelog</a>
</p>

<p align="center">
  <img alt="version" src="https://img.shields.io/badge/Zoomy-8.3-f97316">
  <img alt="native" src="https://img.shields.io/badge/native-static%20x86--64%20ELF-0f172a">
  <img alt="wasm" src="https://img.shields.io/badge/WebAssembly-WASI%20%2B%20browser-654ff0">
  <img alt="dependencies" src="https://img.shields.io/badge/dependencies-none-2ea44f">
</p>

For decades, computer science professors have explained algorithms on a whiteboard using pseudocode. They don't write C++ or Python; they write clean, informal English steps because actual programming syntax gets in the way of the logic. Students write theoretical pseudocode to prove they understand the concept, only to struggle translating it into cryptic syntax. 

Zoomy bridges the gap: Zoomy makes those steps a program. write what you mean, run it.

<a href="https://htmlpreview.github.io/?https://github.com/TKS-3755/zoomy/blob/main/playground.html"><b>Try it in your browser</b></a>

## Thirty seconds

```
(Hello, Zoomy: variables, a loop and a result for the shell.)
Let numbers be called n and total
action start:
    print "Hello from Zoomy!"
    set n to 5
    while n is greater than 0:
        add n to total
        subtract 1 from n
    print "1+2+3+4+5 = ", total
    finish with total
```

```console
$ python3 zoomy.py hello.zmy --run
[Success] Zero-dependency static ELF created: hello (3087 bytes)
Hello from Zoomy!
1+2+3+4+5 = 15
$ echo $?
15
```

That `hello` is a complete 3 KB executable. No gcc, no assembler, no linker, no libc: `zoomy.py` writes the ELF itself. You only need Python 3.8 or newer.

## Why Zoomy is different

* **Zero-dependency native compiler.** Programs that use numbers compile straight to a static x86-64 Linux ELF, with a register allocator, inlining, SIMD (AVX2) and bit instructions (BMI2) behind plain English statements.
* **WebAssembly and WASI.** The same programs build as a WASI module or a web page (`--wasm`, `--wasm-html`), so they run on Windows, macOS, ARM, phones and in a browser.
* **Big Numbers and Big Decimals.** Integers and decimals of 1024 bits, in native and WebAssembly code; the arithmetic library is itself written in Zoomy.
* **A garbage-collected native heap.** Text, lists and tables in native programs live on a mark-and-sweep heap, so strings and collections need no libc either.
* **Grammar that forgives.** Many phrasings and "voices" are accepted, `--explain` shows how a line was read, and mistakes get a plain-English message with a one-click fix.
* **Python when you need it.** Anything the native compiler cannot do (libraries, files, `ask`) becomes one standalone `.py` file.

## Built with Zoomy

<p align="center">
  <img src="docs/assets/apexz-logo.svg" alt="APEX-Z" width="520">
</p>

**APEX-Z** is a UCI chess engine written entirely in Zoomy and compiled to a single static binary of about 190 KB. It has magic bitboards, principal-variation search with the usual pruning and reductions, a transposition table, Lazy SMP threads, Polyglot opening books, Syzygy tablebase probing and an optional NNUE evaluation. It searches about a million positions per second per thread on the development machine. Its tests are honest: changes are kept only when a match says so (see [its search log](https://github.com/TKS-3755/Apex-Z/blob/main/SEARCH-ROADMAP.md)). [APEX-Z has its own repository](https://github.com/TKS-3755/Apex-Z).

<p align="center">
  <img src="nodoom/preview.png" alt="NoDoom: a 3D scene rendered by a Zoomy program" width="640">
</p>

**NoDoom** is a small 3D engine in Zoomy: an exact raycaster for walls, and a software rasteriser with a z-buffer, near-plane clipping, back-face culling and Lambert shading. It draws into a terminal with 24-bit colour, and the picture above is a capture of its output: no graphics library, no window system, only Zoomy. Build it with `python3 zoomy.py nodoom/nodoom.zmy -o nodoom_demo` and run it in a colour terminal; `nodoom/` holds the pieces (`rays.zmy`, `render3d.zmy`, `gfx.zmy`). There is also **NoCalc**, a library of number functions (`nocalc/`), and runnable [examples](examples/) from hello world to a five-million-slot sieve.

## Documentation

| | |
| :-- | :-- |
| [Language](docs/LANGUAGE.md) | Grammar, statements, expressions, constants, voices, number modes, a complete example |
| [Backends](docs/BACKENDS.md) | The native ELF, the heap and garbage collector, WebAssembly, AVX2 and BMI2, workers, files and system calls |
| [Tools](docs/TOOLS.md) | `--explain`, `--trace`, the formatter, the language server and VS Code extension, the playground, migrating old programs, tests, the file map |
| [APEX-Z](https://github.com/TKS-3755/Apex-Z) | The chess engine (its own repository) |
| [Changelog](CHANGELOG.md) | What each Zoomy version added |

## Run it

Python 3.8 or newer is all it takes; the native backend needs a Linux x86-64 machine to run its output, and the Python and WebAssembly backends run anywhere.

```console
$ python3 zoomy.py program.zmy            # compile to ./program
$ python3 zoomy.py program.zmy --run      # compile and run
$ python3 zoomy.py program.zmy --wasm     # WebAssembly (WASI)
$ python3 tests/run.py                    # the test suite
```

Licensed under the terms in [LICENSE](LICENSE).
