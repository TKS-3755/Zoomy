# Learning Zoomy: 25 lessons

Each lesson is a short program that prints what it is doing. Run one with `python3 zoomy.py examples/learn/01_variables_and_printing.zmy --run`, then change a number and run it again. Lessons build on each other, so go in order. (Lessons 08 and 09 use tables and `try:`, which run on the Python backend; the rest also build natively.)

The rule for every lesson: **no abbreviated names, and the code reads like English.** If you copy a lesson, keep that rule and your programs will be readable by you in six months.

| # | Lesson | You learn |
|---|---|---|
| 01 | variables and printing | `Let a number be called x`, `set`, `print "{x}"` |
| 02 | arithmetic two ways | words versus symbols; left-to-right evaluation and `Structurally,` |
| 03 | making decisions | `if` / `else if` / `else` / `unless`, comparisons such as `is at least`, `and`, `or`, `not` |
| 04 | loops in four flavours | `while`, `for x from a to b`, `repeat N times` and `for each`, plus `stop` and `skip` |
| 05 | arrays and sorting | `Create an array named xs with N slots`, `item i of xs` |
| 06 | functions and recursion | `define f with a and b:`, `give back`, a function calling itself |
| 07 | working with text | making text bigger, splitting, joining and searching it |
| 08 | tables for lookups | `table with ... as ...`, `put ... in ... at`, `keys of`, `contains` |
| 09 | when things go wrong | `try:` / `if it fails:` |
| 10 | reading until the end | reading numbers until the input runs out, then reporting |
| 11 | global variables | `make x a global number` |
| 12 | several things in one sentence | each form of doing several things in one sentence, side by side (`set a to 1 and b to 2` and more) |
| 13 | three ways to sort | three classic sorting methods on the same data, and how many steps each needs |
| 14 | binary search | halving a range |
| 15 | fibonacci the fast way | the same number computed three ways, and why remembering answers matters |
| 16 | matrix multiplication | a flat array standing in for a grid |
| 17 | towers of hanoi | recursion with three pegs |
| 18 | collatz stopping times | a loop with a stopping rule |
| 19 | roman numerals | a table of values and symbols turning 1 to 3999 into Roman numerals |
| 20 | making your own random numbers | the linear congruential generator the games use |
| 21 | game of life | Conway's rules on a grid, starting from a glider |
| 22 | finding a way through a maze | breadth-first search with a queue in an array |
| 23 | secret messages with a caesar cipher | character codes and `mod` |
| 24 | printing a calendar | Zeller's formula for the weekday a month starts on, printing it in columns |
| 25 | a bank with tables | each account name looking up a balance in a table, with every action checked first |

## Five things that trip everyone up

1. **Arithmetic is strictly left to right.** `1 + 2 * 3` is 9. Use parentheses or begin the sentence with `Structurally,`.
2. **Declaring names:** one name is `Let a number be called x`; two or more are `Let numbers be called a, b and c` (put `and` before the last one; `a and b and c` also works).
3. **Names ending in `s` are read as collections.** Use `side_count`, not `sides`.
4. **A routine has no inputs** (`routine name:` and `run name`). If you need inputs, use `define name with a and b:` and `give back`.
5. **A list literal stays on one line:** `set xs to 5, 6, 7` or `["a", "b"]`.

When the compiler complains, read its message: it usually says what it expected and suggests a fix ("Did you mean this sentence: ...").

After the lessons, read the games in [`../games/`](../games/README.md): the guide there explains how each one is put together.
