# Backends: native, WebAssembly and the system

Bit operations, vectors, workers, files and system calls; the native subset, the native heap and its garbage collector, WebAssembly and optimization. Back to the [overview](../README.md) or the [documentation index](README.md).

## Bits, workers, files and the system

### Bit operations
These are statements that change a variable or array item in place (integer mode only; in float mode they are a compile error):
```
    shift x left by 8 bits            shift x right by 8 bits          (logical: zeros come in)
    logical shift x left/right by 8 bits                               arithmetic shift x left/right by 8 bits  (right keeps the sign)
    rotate x left by 3 bits           rotate x right by 3 bits
    bitwise and x with y              bitwise or x with y              bitwise xor x with y                 bitwise and not x with y
    bitwise not x
    set bit 5 of x                    clear bit 5 of x                 flip bit 5 of x
    count the set bits of x           count the trailing zeros of x    count the leading zeros of x
    isolate the lowest bit of x       clear the lowest bit of x        reverse the bytes of x
```
The last two rows work in place too, or put the answer elsewhere with `count the set bits of x and store the result in y`.
Shift and bit numbers must be 0..63 (otherwise a runtime error).

### PEXT / PDEP (BMI2)
In integer mode:
```
    extract the bits of x using the mask m and store the result in y     (PEXT: the bits of x that the mask selects, packed into the low bits)
    deposit the bits of x using the mask m and store the result in y     (PDEP: the low bits of x spread out to where the mask has ones)
```
Natively these are the single x86-64 instructions `pext` / `pdep`, so they need a CPU with BMI2 (Intel Haswell 2013 or newer, AMD Zen or newer); the Python backend does the same thing in software.
APEX-Z uses it as an option (UCI `Features` bit 524288) to index its sliding-piece attack tables instead of the magic multiplication.

### Vectors (AVX2)
Integer mode only. Four 64-bit numbers at a time, on four consecutive slots of an array:
```
    vector add items 0 of a and items 4 of b into items 8 of c        (also: subtract, multiply, and, or, xor)
    vector sum items 4 of b into x                                    (adds the four lanes)
    vector dot 16 items i of w and items j of x into total            (the sum of 16 products)
```
The first slot of each group is a number or a variable. Each statement means exactly the four ordinary statements, one per lane (so it also runs in the Python backend, and on a program in float mode it is just those four statements), and the native backend turns it into AVX2 (`vmovdqu`, `vpaddq`, ...). The three groups must be the same slots or not overlap. This is groundwork for wide arithmetic such as a neural-network evaluation; there is no multiply yet because AVX2 has no 64-bit multiply.

`vector dot N` (N a number that is a multiple of 4) sums N products of two arrays in one AVX2 loop (`vpmuldq` and `vpaddq`, one horizontal add at the end), the same 32-bit rule applies; it means `set total to 0` followed by a loop that adds `a[i+k] * b[j+k]`. APEX-Z's network uses it for the dense layers (exact, but the engine did not get faster: the time is not in those multiplications).

`vector multiply` is the AVX2 `vpmuldq`: it reads the low 32 bits of each lane as a signed number and gives the 64-bit product, so it equals ordinary multiplication whenever both factors are between -2147483648 and 2147483647 (a dot product of small weights and activations, such as a neural network layer, is the intended use); outside that range the native result differs from the Python backend. `tests/test_vector.py` checks it (`tests/vec_mul.zmy`).

A `vector` statement inside a function used to read a first-slot variable under the name of a global with the same name (a function's own `p` was taken for the global `p`); the compiler now reads the slots from the four scalar statements it was built from. `tests/test_vector.py` has the case (`tests/vec_local.zmy`). APEX-Z uses the statements for its network accumulator updates (`nn_acc3`).

### Workers (multithreading)
`Create a shared array named res with 8 slots` makes memory every worker can see; `start 8 workers and store my worker number in id`
forks 8 copies of the program from that line on (worker 0 is the original, the others are 1..7; at most 1024). Ordinary variables stay private to each worker.
A worker ends with `finish`; the original calls `wait for the workers`. Native only; the Python backend runs everything as worker 0.

### Files, byte by byte
`open the file "name" for reading` makes `read` and `read the next character into` take their input from that file; `close the file` goes back to standard input.
`read the next byte into c` gives the next byte (0..255, spaces and newlines included; `input_ok` is 0 at the end of the file),
`read the file size into n` and `move to byte N of the file` let a program jump around in a big file, and `read the clock into t` gives milliseconds from a steady clock.

### System calls, files named at run time, the core count

```
read the core count into n                      (CPUs this process may use; both backends)
read the waiting input into n                   (1 when standard input can be read without waiting; WebAssembly: the same under Node.js; a web page's input box is always ready)
wait 0.05 seconds                               (native, Python and WebAssembly under Node.js: a clock poll; a web page spins instead of sleeping)
turn on key mode / turn off key mode            (native and Python: termios; WebAssembly under Node.js: stty; no line buffering or echo on a terminal; restored on every exit; a web page does nothing)
read a key into k without waiting               (native, Python and WebAssembly: the next byte or -1, never waits; WebAssembly needs a variable, not an array item)
open the file named by NAME for reading         (NAME is an array of character codes, 0 at the end)
call the system with the phone number 39 and store the answer in pid
call the system with the phone number 1 using 1 and buf and 5     (up to 6 arguments)
```

* `call the system with the phone number N [using A and B ...] [and store the answer in x]` is a raw Linux
  system call (integer mode). The answer is what the kernel returns; a negative number is minus the error code.
  The Python backend goes through libc `syscall`. It is the escape hatch for anything Zoomy has no statement for.
* `open the file named by ARR for reading` lets a program build a file name while it runs (the old form only took
  a text in quotes). It sets `input_ok` like the other file statements.
* There is no syscall 206 for the core count: `read the core count` uses `sched_getaffinity (204)`, so it honours
  taskset and container limits. The worker limit is 1024.

---

## Backends

| | Native | WebAssembly | Python |
|---|---|---|---|
| Number-only programs (float, integer, unsigned) | yes | yes | yes |
| Text, lists, tables | yes (float mode, with a garbage collector) | yes (float mode, 4,000,000 slot heap by default) | yes |
| Python libraries | no | no | yes |
| Workers and shared arrays | yes | no (`read the core count` gives 1) | runs as worker 0 |
| `call the system with the phone number` | yes | no | yes (through libc `syscall`) |
| `extern` C functions | yes | no | no |
| Big Numbers / Big Decimals | yes (numbers only) | yes (numbers only) | yes |

Output format, input parsing, comparisons and arithmetic are identical in all of them (the fuzzer checks that).

### Native subset
Programs made of numbers (and yes/no values) compile to a zero-dependency machine-code ELF. Native covers:

* formulas, pipelines, `Structurally`, `convert`, `^`, `mod`, `remainder`, `square root`/`absolute value`/`floor`/`ceiling`
* conditions with `and`/`or`/`not`, comparisons, `unless`/`until`, yes/no variables (`Let a flag be called done`, `set done to n is above 5`, `print done` shows yes/no)
* loops: `while`, `for i from A to B [by S]`, `repeat N times`, `repeat forever`, `for each x in ARRAY`, with `stop` and `skip`
* fixed-size arrays (`Create an array named xs with 10 slots`): `store`/`load`, `item I of xs`, `set item I of xs to V`,
  `add V to item I of xs`, `length of xs`, `the first of xs`, `the last of xs`
* functions with values: `define area with w and h:` ... `give back w * h`, called as `area(3, 4)` or `call area with 3 and 4 and store the result in r`,
  including recursion and mutual recursion (a function that never stops fails with "too many nested calls")
* routines, global variables (`make ... a global ...`), `read`, `print`/`write`, `finish with`, `extern` C functions

The loops and calls behave exactly like the Python backend: a `for` loop counts the same way (`for x from 0 to 1 by 0.1` runs 11 times),
a zero step or a negative `repeat` count is a runtime error, and a `print` works out everything it writes before writing any of it,
so an error (or a function that prints) inside a `print` never leaves half a line behind.
A `for each` over an array is native when nothing in its body stores into that array (the Python backend walks a copy).
Text, lists and tables are native too (see "Native text, lists and tables" below). `ask`, files, workers' text, Python libraries and the Big modes' text use the Python backend. The exit code is the low 8 bits of `finish with`.
`convert the number N to ASCII and store the result in c` works natively when `c` is only printed; use it any other way and the program is built with the Python backend.
`--native` refuses programs that need the Python backend; `--classic` uses the old text-based native compiler (kept for comparison).
Output format, input parsing, comparisons and arithmetic are identical in both backends (the fuzzer checks that).

### Native text, lists and tables

A program that uses text, lists or tables does not have to fall back to the Python backend: only Python libraries (and a few things listed below) do. The native compiler lowers them (`zoomy_heap.py`, with the runtime library `zoomy_heap.zmy`, written in Zoomy) onto one shared array: a text is `[length, characters]`, a list is `[length, capacity, pointer]`, a table is `[count, capacity, keys, values, index, index size]`, and a variable holds a handle into that array. Types are inferred over the whole program; if inference cannot settle them, or the program uses something unsupported, the compiler quietly uses the Python backend (`--native` refuses and says why). Float mode only.

Limits, stated plainly:
* The heap has 100,000,000 slots by default; `--heap-slots N` (or `ZOOMY_HEAP_SLOTS=N`, 1,000,000 to 268,000,000) changes it. Only the pages a program touches use real memory. A program that keeps more than that live, or that builds very many texts inside a loop that is not collected (see the next section), ends with a runtime "out of memory" error where the Python backend would carry on.
* `upper`, `lower` and `trim` only know ASCII natively; other characters pass through unchanged. Python gives the Unicode answer.
* Runtime error messages that contain computed values are not reproduced byte for byte on stderr; the exit code and stdout match.
* `--wasm` takes text, lists and tables too (see "WebAssembly" below); Big Numbers/Big Decimals natively do not.
* `ZOOMY_NO_HEAP=1` turns this off; `--python` forces the Python backend.

`tests/test_heap.py` compares hand-written programs (`tests/heap_cases/`) against the Python backend, and `tests/fuzz_heap.py` does the same for random programs (stdout and exit code must match).

### Garbage collection in the native heap

The native heap used to be a bump allocator that never gave anything back: a top level loop that built 20 million short texts died after about a second with "out of memory". It now has a **conservative mark and sweep collector** (`zoomy_heap.py` lowers the safe points, `zoomy_heap.zmy` holds the collector). Every object has a header number in a parallel array saying where it starts, how big it is and whether it was reached; texts are marked as holding no handles so their contents are never scanned.

How it works and where it applies, stated plainly:
* **Safe points.** A collection can run at the start of an iteration of a `for`, `while` or `repeat` loop, anywhere in the program, and, in recursive functions, on entry and after a recursive call returns. Variables are fixed memory slots, so the collector reads all of them (a number that merely looks like a handle can keep a dead object alive, which costs memory and never correctness). Values that would only be on the stack are made visible first: a statement that calls a function which may collect puts its computed parts into temporaries, in the order the program computes them, and a recursive function parks its variables on a list (the shadow stack) around such calls.
* **Not collected:** programs that use workers or shared arrays, and programs that store a text, list or table in a fixed number array. Such programs behave exactly as before.
* **When it runs.** Only after 24 million slots (192 MB) have been handed out since the last collection, so a program that allocates less than that never collects and pays only the cost of the bookkeeping (about 1.5 to 2 times slower per allocation, measured on a loop that only appends texts to a list).
* **Memory.** Ordinary arrays that outgrow the 4 MB stack frame move to the mmap'd region automatically (programs that start workers keep the 4 MB limit so private arrays stay private). Only the *start* of an array has to lie below 2 GB, so the last array you declare can be far bigger than that (a 600,000,000 slot array, 4.8 GB of address space, works; pages cost memory only when touched): declare the biggest array last. `first of` / `last of` on an array that reaches past 2 GB are not supported yet (use `item N of`). The collector's header array and the heap are each limited to 268,000,000 slots for the same reason.
* **Measured** (one thread, `tests/test_gc.py`): a loop building 14 million short texts finishes in 366 MB where the old heap ran out; a loop of 1,500,000 short texts takes 2.9 s and 366 MB against 0.9 s and 678 MB before; a growing list of 600,000 texts takes 0.6 s against 0.3 s. So the collector turns "crashes" into "works" for long running loops, saves memory, and costs speed in allocation heavy loops.
* `ZOOMY_NO_GC=1` builds without it; `ZOOMY_GC_STRESS=1` collects at every safe point (the tests run every heap case that way too).
* Tables of more than 8 entries keep a hash index beside their keys, so a lookup does not slow down as the table grows (150,000 entries fill and read back in well under a second). Removing an entry still takes time proportional to the size of the table.

### WebAssembly

The native compiler writes Linux x86-64 programs. A second compiler writes **WebAssembly**, so the same programs run on Windows, macOS, Linux, ARM machines, phones and inside a web page.
```
    python3 zoomy.py prog.zmy --wasm              # prog.wasm: a WASI module (runs in Node.js, wasmtime, wasmer, browsers)
    python3 zoomy.py prog.zmy --wasm --run        # build it and run it now (uses Node.js, else wasmtime, else wasmer)
    python3 zoomy.py prog.zmy --wasm-html         # prog.html: one web page with the program inside; open it in any browser
```
* **What it covers.** The same number-only programs the native compiler covers (see "Native subset"): float, integer and unsigned mode, flags, arrays, functions and recursion, routines, loops, `read`, `print`, bit operations, byte files, `finish with`. It prints, reads and fails exactly like the native build: the number format, the input parsing, the error messages, exit code 255 on a runtime error, and the low 8 bits of `finish with`. Text, lists and tables work as well (next bullet); a program that needs Python libraries is refused.
* **Text, lists and tables.** The program is rewritten exactly as for the native build (`zoomy_heap.lower`, the library `zoomy_heap.zmy`, one big array as the heap, the same garbage collector), then compiled. WebAssembly memory is declared up front, so `--wasm` defaults to a heap of **4,000,000 slots** (32 MB per array, two arrays: 64 MB) instead of 100,000,000; `--heap-slots N` (or `ZOOMY_HEAP_SLOTS=N`, 1,000,000 to 268,000,000) changes it. A WebAssembly module can have at most 4 GB of memory, so the largest heap that still compiles is about 268,000,000 slots (the compiler says "the arrays need more than 4 GB" beyond that). Memory is not grown at run time; the host reserves it lazily, so a big heap costs real memory only where it is touched. A program that outgrows its heap ends with the same "out of memory" runtime error as natively; raise `--heap-slots`. The same limits as natively apply (float mode, ASCII-only `upper`/`lower`/`trim`, runtime error text with computed values). `tests/test_wasm_heap.py` compares every `tests/heap_cases` program (also with a collection at every safe point) with the Python backend.
* **Files and the environment (low-level statements).** `open the file named by ARR for reading|writing|appending` (ARR holds character codes, 0 at the end, in float and in integer mode), `write the byte E to the written file`, `close the written file`, `delete the file named by ARR`, `read the environment variable named by NAME into DEST and store the length in n`, and `read the terminal size into columns and rows` behave like the native build. Names are resolved against the first preopened directory (the current folder under `node zoomy_wasm_host.js`, `--dir=.` for wasmtime/wasmer); an **absolute path or one that leaves that folder fails to open** (`input_ok` is 0 for reading, no output file for writing, delete does nothing). WASI has no ioctl, so the terminal size is read from the environment variables `COLUMNS` and `LINES` (plain digits), else 0 and 0; `zoomy_wasm_host.js` sets them from `process.stdout.columns/rows` when they are not already set. The environment (`NAME=value` strings) must fit in 256 KB, else every variable reads as unset. `wasmtime` and `wasmer` only pass the variables you give them (for example `wasmtime run --dir=. --env ZVAR --env COLUMNS ...`). A web page has no files: opens fail, and the environment is empty.
* **What it does not have.** WebAssembly has no threads and no system calls, so `start workers`, shared arrays, `call the system with the phone number` and `extern` functions are compile errors with `--wasm`. `read the core count into n` gives 1.
* **Reading input.** A command-line run reads the process's standard input. The web page has an input box; the program reads what is in it when you press Run. `open the file "name"` works under Node.js, wasmtime and wasmer in the current folder; in a web page it reports `input_ok = 0`.
* **Deep recursion.** `--wasm-depth N` lowers how many calls a recursive function may nest before the "too many nested calls" error (the default is the same limit as the native build). `zoomy_wasm_host.js`, which `--run` uses, gives the program a large stack; a browser's stack is smaller, so a program that nests tens of thousands of calls may stop earlier there, with the same error.
* **Running a module yourself.** `node zoomy_wasm_host.js prog.wasm`, or `wasmtime --dir=. prog.wasm`. The module imports only WASI `fd_write`, `fd_read`, `proc_exit`, `clock_time_get`, `path_open`, `fd_seek` and `fd_close`, plus `poll_oneoff` when it reads the waiting input or waits for a time (`wait N seconds`, or a key read without waiting), and the `zoomy` module's `key_mode` when it turns key mode on, `path_unlink_file` when it uses `delete the file named by` and `environ_sizes_get` and `environ_get` when it reads the environment or the terminal size; it exports `_start` and `memory`. `wasmtime` accepts only exit codes below 126: after a runtime error it prints the same message but then its own trace and exits with 1, not 255 (the same happens for `finish with` 126 or more). Writing to a file uses `fd_write` on the descriptor `path_open` returned (rights `fd_write`, `fd_seek`, `fd_filestat_set_size`; `O_CREAT`, `O_TRUNC` or the `APPEND` fd flag).
* **Speed.** Roughly 1 to 3 times the time of the native build on number crunching, after about 50 ms of start-up for Node.js.

### Optimization

**Faster native code.** In integer mode (`from now on, use integers ...`) the native backend works in CPU registers: constants and variables are used directly as instruction operands, `x / 8`, `x mod 8` and `x rem 8` turn into shifts and masks (other constant divisors skip the zero check), `for` loops with a constant step test at the bottom, `while` loops are rotated so each pass has one jump, comparisons jump straight from the flags, array indexes that are constants skip the bounds test, and a function that calls nothing keeps its busiest private variables in `rsi`, `rdi` and `r8`-`r11`. Float mode reads a variable on the right of `+ - * /` straight from memory. Typical integer programs run 1.5 to 3 times as fast as in 6.2 and the machine code is about a third smaller; the chess engine searches the same nodes in about half the time. Nothing a program prints changes (`tests/test_codegen.py` compares random programs against the Python backend, and `ZOOMY_NO_LEAFREGS=1` turns the register use for leaf functions off).

**Optimization flags** (native backend; they never change what a program prints):
```
    --unroll      write out loops whose bounds are plain numbers once per step, like clang's loop unrolling (--unroll=N: up to N steps, default 16)
    --regs        keep the most-used variables in the registers rbx, r12, r13 and r14 instead of on the stack
```
Both were checked by compiling every example and test program with and without the flag and comparing the output (`tests/test_opt.py`), and by 80 random integer/unsigned programs with `--regs`. The vector statements are checked by `tests/test_vector.py`.

**Optimizer: measured, and left alone.** Constant folding and function inlining were considered for the native compiler. Benchmarking first (`python3 tools/bench.py`) showed no gain to be had: a constant sub-expression such as `(2 * 3 + 4) * 7` in a hot loop costs the same as writing `70`, and 300 million calls of a small function plus `fib(38)` run in about a second, so those passes were not added. `--regs`, `--unroll` and the leaf-function registers stay as the optimizations, still checked by `tests/test_opt.py`.

**Update (Zoomy 8.2): profiling a real program changed that.** Those micro-benchmarks missed what a large program with many tiny helper functions pays. Sampling APEX-Z with `--map` showed about 12 % of its time in two one-line helpers called with constant arguments, and a push and pop of every local variable around each recursive call. Zoomy 8.2 therefore adds: tiny `define` functions expanded at the call (`ZOOMY_NO_INLINE=1` turns it off), leaf functions that also use rbx and r12-r14, array indexes checked once while their register is unchanged, `lea` for register additions, non-recursive functions without the extra call and return in their entry code, and recursive functions that save only the variables still live at the call (`ZOOMY_NO_LIVESAVE=1`). The node counts of APEX-Z are identical and its speed rose by about 11 to 15 %; `tests/test_recursion_live.py` checks the results against the Python backend with each change switched off. Constant folding is still not needed.

**Update (Zoomy 8.3): code size and layout.** A callgrind profile of APEX-Z showed that 99 % of the instructions it runs sit in 36 KB of a 188 KB binary (90 % in 20 KB), so the instruction cache matters more than another register trick. Zoomy 8.3 drops dead stores (every `Let a number be called x` is a store of 0 that the next `set` overwrites; `ZOOMY_NO_DSE=1` turns it off): the program is 3.6 % smaller, a simulated 32 KB L1 instruction cache misses 15 % less, and the node counts are identical. `--layout FILE` then places the functions listed in FILE (hottest first, made by `tools/hot_layout.py`) together at the start of the code: another 28 % fewer simulated misses. Measured speed on the test machine (a shared VM, ±8 % run to run, best of 21 interleaved runs): about +7 % for both changes together, with the layout alone below what that machine can resolve. Moving whole functions is safe because every jump and call is a rel32 to a label; `ZOOMY_LAYOUT=:reverse` puts every function in the opposite order and the whole suite passes with it. Not done: a 1-byte displacement for the busiest variables (the 4161 variable slots are accessed too evenly: the 32 busiest cover 12 % of the accesses, about 2 % of the code size) and splitting cold blocks out of `search`.

**Update (Zoomy 8.7): constant division and registers.** Looking at the machine code of a plain `for` loop with `(s + i) mod 1000003` showed a 64-bit `idiv` (25 to 90 cycles) every round and all the variables in memory. Division by a constant now multiplies by its reciprocal (`signed_magic` in `zoomy.py`, Hacker's Delight 10-1; the remainder is `n - q * c`, then the floor fix-up for `mod`), and a program without functions or routines puts its four hottest variables in rbx and r12-r14 automatically. Measured with interleaved best-of-7 runs, because the test machine drifts by 8 %: the `mod` loop runs 1.4x as fast from the first change, and a counting loop with no division 3.6x as fast from the second (the `mod` loop gains nothing from registers: it waits on the multiply chain, not on memory). Functions still use the leaf-function allocator, which the automatic mode leaves alone, so APEX-Z's code is unchanged. Switches: `ZOOMY_NO_MAGICDIV=1`, `ZOOMY_NO_AUTOREGS=1`.

**Update (Zoomy 8.8): array updates.** A profile of APEX-Z (callgrind, per-instruction) showed `a[k] = a[k] op v` compiling the key and its bounds check twice, and a computed key on the right of an operator going through push/pop. The update now uses one key and one check (`store_elem_r`), and `two_r` loads such an operand straight into `rcx`. Result: 3.5 % fewer executed instructions on APEX-Z with identical searches; the same profile found only 0.28 % of instructions reloading a value a register already held, so a store-to-load peephole is not worth building. Switches: `ZOOMY_NO_RMW=1`, `ZOOMY_NO_DIRECTLOAD=1`.

---
