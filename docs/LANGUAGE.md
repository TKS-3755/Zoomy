# The Zoomy language

The language reference: introduction, running programs, grammar, statements, voices, number modes and a complete example. Back to the [overview](../README.md) or the [documentation index](README.md).

_Pseudocode that compiles._

**A programming language that reads like English.**


```
(  Zoomy : Pseudocode that compiles to ELF  )
Now from now on, use floats instead of integers
Okay, go ahead and Let a number be called z and
                               set z to 69 and
                           add 42 to z then
                       bump z by 7 then
                   tack 9 on z then
                 double z then
              halve z then
          triple z then
    reduce z by 5 then
 scale z by 911 then
divide z by 420, and print "Have {z} Good Days"
Please, we must make sure that z is above zero.
I would like you to conclude the program with 0
```


---

## Introduction

For decades, computer science professors have explained algorithms on a whiteboard using pseudocode. They don't write C++ or Python; they write clean, informal English steps because actual programming syntax gets in the way of the logic. Students write theoretical pseudocode to prove they understand the concept, only to struggle translating it into cryptic syntax. 

Zoomy bridges the gap: Zoomy makes your pseudocode actually compile.

Zoomy has three ways to run a program:

* **Native** – a zero-dependency static x86-64 Linux ELF (no gcc, NASM or libc). Programs that only use numbers (formulas, pipelines, `Structurally` blocks, `convert`, `if`/`else if`/`while`, `stop`/`skip`, `and`/`or`/`not`, arrays made with `with N slots`, `print`/`read`, routines, `^`) compile this way, and so do programs with text, lists and tables (float mode).
* **Python backend** – anything the native compiler cannot do (Python libraries, `ask`, files, text in the Big modes, ...) becomes one standalone `.py` file (needs only Python 3.8+; the Zoomy runtime is copied into it).
* **WebAssembly** – number-only programs as a WASI module or a web page, so they run on Windows, macOS, Linux, ARM machines, phones and inside a browser.

Native or Python is chosen automatically; WebAssembly is asked for with `--wasm` or `--wasm-html`. See [Backends](BACKENDS.md#backends) for what each one covers.

---

## Running Zoomy

```
python3 zoomy.py prog.zmy --run                  build and run (picks the backend itself)
python3 zoomy.py prog.zmy                        native -> ./prog      Python -> ./prog.py
python3 zoomy.py prog.zmy -o app.py              a .py name forces the Python backend
python3 zoomy.py prog.zmy --python|--native|--py|--asm|--gcc     force a backend / print the code
python3 zoomy.py prog.zmy --run -- arg1 arg2     program arguments: `arguments`
python3 zoomy.py prog.zmy --wasm [--run]         WebAssembly module (prog.wasm)
python3 zoomy.py prog.zmy --wasm-html            one web page with the program inside (prog.html)
python3 zoomy.py prog.zmy --explain              how every line was read (no compile)
python3 zoomy.py prog.zmy --trace                run it and show every line as it runs
python3 zoomy.py fmt prog.zmy                    put a program in one consistent style
python3 zoomy.py --version
```

| Option | What it does |
|---|---|
| `-o NAME` | output file (default: the program name without `.zmy`; a `.py` name forces the Python backend) |
| `--run` | run the program after compiling and exit with its exit code (arguments after `--`) |
| `--native` | force the native backend (refuses programs that need Python) |
| `--python` / `--py` | force the Python backend / print the generated Python |
| `--asm` | print the generated assembly instead of building |
| `--gcc` | force gcc mode (needed only to call libc/libm via `extern`; selected automatically then) |
| `--floats`, `--ints`, `--unsigned`, `--big`, `--bigdec` | choose the number mode (see [Number modes](#number-modes)) |
| `--unroll[=N]`, `--regs` | native optimizations (see [Optimization](BACKENDS.md#optimization)) |
| `--strict` | grammar slips (a/an, is/are, ordinal nouns) stop the compile instead of warning |
| `--classic` | the old text-grammar compiler (old programs only) |
| `--wasm`, `--wasm-html`, `--wasm-depth N` | WebAssembly output (see [WebAssembly](BACKENDS.md#webassembly)) |
| `--explain`, `--trace[=N]`, `fmt` | see [Tools](TOOLS.md#tools) |

---

## The language
```
    Let a number be called total
    for number from 1 to 15:
        if number mod 15 is 0:
            print "FizzBuzz"
        else if number mod 3 is 0:
            print "Fizz"
        else:
            print number
            add number to total
    print "The total of the others is {total}"

    Create an array of numbers named scores
    set scores to 72, 88, 95
    print the first score of the scores, " ", the last score in the scores
    unless scores are empty:
        print "I have {length of scores} scores"

    use python's statistics
    print statistics's median(scores)
```
### Comments
A comment is a note in brackets. Put it after at least 4 spaces (or a tab) at the end of a line, or give it a line of its own:
```
    (Convert the temperature.)
    set celsius to 100 and multiply by 9 and divide by 5 and add 32    (that is 212)
```
Brackets inside a formula are still brackets (`set y to (1 + 2) * 3`): only a bracketed note after a 4-space or 1 tab gap, or a line that is
nothing but a bracketed note, is a comment.

### Values
numbers (64-bit doubles by default, IEEE rules: `1 / 0` is `inf`; other [number modes](#number-modes) exist), text `"..."` (with `{expression}` inside, `\{` for a literal brace), `yes`/`no`,
`nothing`, lists `[1, 2, 3]`, tables `table with "a" as 1 and "b" as 2`, `empty list`, `empty table`, and any Python object.
Numbers print with up to 6 decimals (`0.1 + 0.2` shows `0.3`); use `format x with 2 decimals` for fixed digits.

### English grammar is part of the language
Grammar words do real work. Everything here is checked when you compile, so a mistake is explained in plain words
(for example `'weights' is an array, so say 'are'`).

**Making a variable.** Every variable is made first, on its own line, with one of three equivalent sentences:
```
    Let a number be called total
    Create a string named greeting
    Define a flag as finished
```
**Arrays have their own sentences** (there is no `Let` for arrays, and no `Define ... as` for them):
```
    Create an array named scores
    Create an array for scores
    Define an array for scores         
    (add `of numbers`: an array of numbers)
    (add `with N slots`: a fixed-size array with N slots)
```
**Arrays of one, two or three dimensions.** `Create an array named X with N slots` is an array of one dimension (a vector). For a matrix or a cube, add `of dimension`:
```
    Create an array of dimension 2 named matrix with 2 by 3 slots     (2 rows, 3 columns: 6 slots)
    Create an array of dimension 3 named cube with 2 by 3 by 4 slots  (2 x 3 x 4 = 24 slots, exactly that shape)
    Create an array of dimension 3 named dice with 2 slots            (one size for every dimension: 2 x 2 x 2)
    Create an array of dimension 1 named vector with 4 slots          (the same as `Create an array named vector with 4 slots`)
    set item (1, 2) of matrix to 7        (row 1, column 2, counting from 0)
    print item (1, 2, 0) of cube
```
The indices are counted from 0 and laid out row by row, so `item (i, j, k) of C` with sizes `2 by 3 by 4` is the same slot as `item (i * 12 + j * 4 + k)` of a flat array of 24. Indices and sizes use the usual precedence (`*` before `+`), even in the default left-to-right mode. Each index is checked against its own size only where the array has one dimension; a two-dimensional index is checked as a whole, so an index past its row's end lands in the next row. Each dimension's size is a number or a variable (a variable must not change after the array is made). Giving the wrong number of indices, or the wrong number of sizes, is an error.

The article agrees with the next word (`a number`, `an array`, never `a array`), and it names ONE thing, so `a numbers` is an error.
Types: `number` (`index` is the same), `string`/`text`, `flag`, `array`/`list`, `table`, `value` (anything), and the fixed-size
groups `pair`, `triple`, `quad`. Each starts with a default (0, "", no, empty, zeros). A declaration sentence never carries a value
(`Let a number be called total to 5` is an error); make it, then `set` it. The two may share a line, joined with `and`,
but they remain two separate actions:
```
    Let a number be called total and set total to 0
    Let a number be called x and Create a number named y and set y to 4 and add 1
```

**Several names at once.** To make several things of one kind in one sentence, use the plural type (no `a`/`an`) and put `and` before the last name:

    Create numbers named xs and ys
    Let numbers be called a, b, c and d
    Let there be numbers called AB, BX, CD and EF
    Create arrays named xs and ys, with 3 slots
    Create shared arrays named s1 and s2 with 4 slots
    Create numbers called xs and ys, and set xs to ys + 1.

`with N slots` gives every array in the sentence that size. `a number` with a list of names, a single name after a plural, or a missing `and` is an error that says how to fix it. `tests/test_multidecl.py` checks it.
`set` only works on variables that exist, and says "Did you mean 'total'?" for typos.

**Global variables.** `make NAME a global TYPE` makes a variable that lives for the whole program, wherever the line is
(at the top, inside a function, inside an `if`). Every function and block can see it, even code written above the `make` line;
it starts with its default value when the program starts, and the `make` line itself does nothing more. Arrays work too:
```
    make total a global number
    make scores a global array of numbers
    make grid a global array with 9 slots        (a fixed-size array: this one can compile natively)
```
The article goes with `global` (`a global array`). A deeper block may still shadow a global with its own `Let`.
(`make` is for globals only; an ordinary variable is `Let a number be called total`. The old `global total` line is gone.)

**Scope.** A name lives from its `Let` to the end of its block (`if`, `while`, `for`, `repeat`, `try`, `define`, `action`...).
A deeper block may make a new variable with the same name (it shadows the outer one); making the same name twice in one block is an error.
Loop variables belong to their loop. `Structurally,` blocks don't create a scope. Functions change outer variables without any `global`.

**Types.** Numbers, text, flags, lists, tables and tuples are checked (`set total to "ten"` is an error, so is `text * 2`;
tuples and text can't be changed in place).

**Plurals.** A plural name is a collection: `for each score in scores`. `pair` / `triple` / `quad` are fixed tuples:
```
    Let a pair be called point
    set point to a pair 3, 4              (or just: 3, 4)
    print the second of the point         (4)
```
**Ordinals.** `the first score of the scores`, `the third item of the scores`, `the last score in the scores`, `the second of the point`
(`first` to `tenth` and `last`; the noun must fit the collection's name).

**Agreement.** `scores are empty` / `total is 5`, `xs contain 2` / `s contains "b"`, `does not contain` / `do not contain`.

**Possessives.** `'s` reaches inside things: `the player's score` (a table key), `math's sqrt(2)` (a Python module), `use python's math`.

**Articles.** `the` is optional in sentences (`add 1 to the total`). `a`/`an` only belong to `Let`/`Create`/`Define` and tuple makers (`a pair 3, 4`). Only `the` is still an article, and `a` and `an` are also ordinary names: `Let a number be called a`, `set a to 5`, `print a + an` and `define f with a and b:` all work; `a` or `an` followed by a kind of thing (`a number`, `an array`...) still means "make a new one".

**Negation and conjunctions.** `unless COND:` (= if not), `until COND:` (= while not), `neither A nor B`, `either A or B`,
`both A and B`, `but` (= and), `is between A and B`, `is bigger/larger/higher than`, `is smaller/lower than`, `is the same as`,
`is different from`, `is no more/less than`, `is above/below/over/under`.

**Names to avoid.** `it` is a pronoun in Zoomy ("set it to ..." means the last variable named), so a variable called `it` silently becomes another variable. Avoid it, and also `a`, `nps`, `ms`, `npm`, `pos`.

**`Simply,` for the old, simpler rules.** Indent a block under `Simply,` and variables appear when you first `set` them, with no types,
no agreement checks and no new grammar words. Handy for beginners and for old programs:
```
    Simply,
        set total to 0
        for i from 1 to 3:
            add i to total
        print total
```
**Grouped commands.** One sentence may act on several variables. Each of these is read as the plain statements it stands for:
```
    set a, b and c to 0              (one value for every name, worked out once)
    set a, b to 1, 2                 (one value for each name, in order)
    set a, b to b, a                 (all values are read before any name changes: this swaps them)
    set a, b to b, a + b             (a Fibonacci step)
    swap a and b                     swap item 0 of scores and item 1 of scores      swap items i and j of scores
    add 1 to a, b and c              increase a, b by 2         multiply a, b and c by 3
    append 1, 2, 3 to scores         read a, b and c
    Let numbers be called a, b and c and set them all to 0
```
Between names use a comma or `and`; between values, a comma (a boolean `and` stays a boolean `and`). Name each variable once per `set`;
give one value for all of the names or exactly one for each. A function the values call may still read a variable the same `set` changes,
because only the names written in the sentence are tracked. `swap` and the cyclic `set a, b to b, a` use a hidden variable
(`__g1`, ...) that can hold any kind of value. `tests/test_group.py` checks all of it on the Python, native and WebAssembly backends.

### Statements
```
    (every variable below was made with Let/Create/Define first)
    set x to 3 + 4 * 2              add 5 to x       subtract 2 from x     multiply x by 3     divide x by 2
    set x to 10 and add 5 and multiply by 2    (conversational pipeline, strictly left to right -> 30)
    divide x and y by 3             add 1 to x, y and z   (one action on several variables)
    set a, b and c to 0             set a, b to 1, 2      swap a and b      append 1, 2, 3 to list      read a, b and c   (grouped commands, below)
    set item 2 of list to 9         set table at "k" to 1      put 5 in table at "k"      store 5 in list at index 2
    calculate the square root of x and store the result in y              load from list at index 2 into v
    print "a", x, "b"               write "no newline"         print char 65
    read x   read the next character into c   read line into text   read file "f.txt" into text    (`input_ok` says whether it worked)
    write text to file "f.txt"      append text to file "f.txt"    delete file "f.txt"
    append 5 to list   insert 5 into list at 0   remove 5 from list   remove item at 0 from list   sort list [descending]   reverse list   clear list
    convert the character '7' to a number and store the result in n    (0-9, or nan with input_ok = 0)
    convert the number 101 to ASCII and store the result in s    ("e")
    if a is less than b:   else if ...:   else:                  while cond:     repeat 3 times:     repeat forever:
    for each item in list:          for i from 1 to 10 [by 2]:           stop        skip
    define name with a and b:       give back value                       call name with 1 and 2 [and store the result in r]      name(1, 2)
    routine name:  ...   run name    (no inputs, shares the program's variables)
    try:  ...  if it fails [as e]:  ... always:  ...    (the message is in `problem` (or `e`))
    fail with "message"             check that x is at least 0
    wait 2 seconds                  finish [with code]
    wait 0.05 seconds               (fractions in float mode; whole seconds in integer and Big Numbers modes)
    turn on key mode                turn off key mode        (keys arrive without Enter; turn it off before the program ends or it is restored automatically)
    read a key into k without waiting    (the next byte, or -1 when none is waiting; never waits)
    include nocalc's math    (Zoomy library files (case-insensitive, .zmy or .zmy.txt))
```
### Two ways of writing arithmetic
**Conversational mode (the default) reads like a recipe: strictly left to right.**
```
    set x to 10 and add 5 and multiply by 2    (30)
    set y to 10 + 5 * 2    (30 too: (10 + 5) * 2, one step after another)
```
**`Structurally,` (or `Structurally:`) blocks switch to textbook rules** (brackets, then powers, then × ÷ mod, then + −), so a
formula from a book can be typed as it is. `×`, `÷`, `^` and `**` all work.
```
    Structurally,
        set distance to (0.5 * accel * time ^ 2) + base_rate    (PEMDAS / BODMAS)
        set y to 10 + 5 * 2    (20)
```
The block (and every `if`/`while` inside it) is structural; when the indentation ends you are back to left to right.
In both modes brackets are always honoured, and `and`-pipelines stay left to right. In a pipeline every clause starts with its verb
(`set x to 6 and set y to 3 and divide x and y by 3`); the variable may be left out (`add 5`, `multiply by 2`) and then means "the variable
the clause before changed". After a `set`, the later `set` words may also be left out: `set row to item sq of rowof and fl to item sq of colof`
is two assignments (`set item 16 of letter to 71 and item 17 of letter to 87` too, any number of them).

### Expressions
`plus minus times divided by mod`, `to the power of` / `^` / `**` (whole exponents are exact; `2 ^ 0.5` works too; a negative base with a fractional exponent is `nan`), `remainder of A divided by B` (sign of A) vs `mod` (sign of the divisor);
comparisons `is`, `is not`, `is less than`, `is greater than`, `is at least`, `is at most`, `is in`, `contains`, `starts with`, `ends with`,
`is empty`, `is nothing`, `is a number`, `is text`; `and or not`.
Word operators take the next value only: `length of x + 1` is `(length of x) + 1`; use parentheses for more.
Functions: `length of`, `uppercase of`, `lowercase of`, `trim of`, `text of`, `number from`, `square root of`, `absolute value of`, `floor of`,
`ceiling of`, `round of`, `rounded x to 2 places`, `sine/cosine/tangent/arctangent of`, `natural log of`, `exp of` (`sine`, `cosine`, `tangent`, `arctangent`, `natural log` and `exp` also work in Big Decimals), `sum of`, `smallest of`, `largest of`,
`sorted of`, `reversed of`, `first of`, `last of`, `keys of`, `values of`, `item i of list` (= `list[i]` = `list at i`, counting from 0), `slice list from a to b`,
`split text by ","`, `join list with ", "`, `replace "a" with "b" in text`, `position of x in list`, `count of x in list`, `lines of text`,
`random number`, `random between 1 and 6`, `current time`, `ask "prompt"`, `arguments`, `file "x" exists`, `pi`, `character code of`, `character with code`.

### Built-in constants
These names can be used anywhere a number can, with no `Let`: `pi`, `e`, `tau`, `sqrt2`, `sqrt3`, `sqrt5`, `golden_ratio` (`phi`), `ln2`, `ln10`, `euler_gamma`, `catalan`, `speed_of_light` (`c`), `gravitational_constant` (`G`), `planck_constant` (`h`), `reduced_planck_constant` (`hbar`), `standard_gravity` (`g`), `boltzmann_constant`, `avogadro_constant`, `elementary_charge`, `gas_constant`, `stefan_boltzmann_constant`, `vacuum_permittivity`, `vacuum_permeability`, `fine_structure_constant`, `electron_mass`, `proton_mass`, `neutron_mass`, `atomic_mass_unit`, `earth_mass`, `earth_radius`, `solar_mass`, `astronomical_unit`, `light_year` and `parsec` (SI units; the values are in `zoomy_consts.py`). The mathematical ones are stored to 100 decimals; a Zoomy number is a 64-bit float, so a program sees the nearest float (about 16 digits). A constant cannot be changed (`set pi to 3` is an error), and a program that makes a variable of the same name (`Let a number be called c`) uses its own: your own `c`, `e`, `g` or `h` always wins. In integer mode a constant is cut to a whole number (`pi` is 3, `c` is 299792458); one that does not fit in 64 bits (`avogadro_constant`, `solar_mass`) is an error there.

### Looser, more human phrasings

Besides the plain statements, Zoomy accepts looser phrasings that read like a manual. It stays in the present tense. See `examples/manual.zmy`.

| You can write | It means |
|---|---|
| `print "hi" if x is 5` / `... unless ...` / `... while ...` / `... until ...` | trailing condition; add `, otherwise ...` for the else part |
| `if x is 5 then print "five" otherwise print "other"` | one-line if (a comma works instead of `then`) |
| `else if`, `otherwise if`, `else when` | one keyword for the chained check |
| `when` / `whenever` / `provided that` / `only if` | other words for `if` |
| `as long as C:` (also trailing) | a `while` loop |
| `a; b`, `a then b`, `a, and then b`, a line ending in `,` / `and` | several steps, one sentence |
| `please`, `first`, `next`, `finally`, `now`, `just`, capital letters, a final `.` or `!` | ignored |
| `Is x above 3?`, `How many scores are above 80?`, `Where is 88 in scores?` | answers printed |
| `scores that are above 80`, `where` / `which` / `who` / `whose` | filter |
| `there are no scores`, `all of / any of / none of L are R`, `every X in L is R` | existence and quantifiers |
| `it`, `them`, `its length` | the variable the line before used |
| `isn't`, `aren't`, `doesn't`, `don't`, `can't` | contractions |
| `put 5 at the end of L`, `insert 9 before item 1 of L`, `take 2 from x` | position phrases |
| `show`, `display`, `say`; `increase`, `decrease`, `double`, `halve`; `make sure`, `ensure`; `add up L`; `look up K in T`; `round up` / `down` / `off` | verb synonyms |
| `x must be at least 0` / `x should ...` / `x cannot be 5` | a check that stops / warns / refuses |
| `print "hi" twice`, `... 3 times`, `... three times` | repeat |
| `yet`, `not only ... but also`, `because "reason"` | conjunction extras |
| `twenty one`, `two thousand five` | number words |

Grammar slips (`an number`, `scores is empty`, a wrong article) are **warnings**. Pass `--strict` to make them errors.
Past or future tense (`added 5 to x`, `will add`) gets a friendly error that shows the present-tense form.
These phrasings use the Python backend unless the line rewrites into plain number-only statements (then the program stays native).
Variable names are case-sensitive, so start a sentence with a capital only when it begins with a Zoomy verb.

**Sentences can start with a link word.** `And`, `Also`, `Then` and `After that,` at the start of a sentence are ignored, in front of any statement and in front of block headers: `And if x is 1:`, `Also simply,`, `Then structurally,`, `After that, print x.` `after that` also joins two statements in one line, like `then`.

### Many voices

The same action can be asked for the way you would say it. A chatty, formal or old-fashioned sentence is read as the plain one, so all of these mean `add 3 to x`: `bump x by 3`, `increment x by 3`, `tack 3 onto x`. A few more:

| plain | chatty / slang | formal | old-fashioned |
|---|---|---|---|
| `print x` | `shout x`, `show me x`, `let me see x`, `spit out x` | `output x`, `emit x`, `announce x`, `report x`, `state x` | `behold x`, `lo and behold x`, `proclaim x`, `recite x` |
| `set x to 5` | `stash 5 in x`, `chuck 5 in x`, `y gets 7` | `initialise x to 5`, `assign x the value 5`, `let x equal 5` | `x shall be 5`, `x shall become 5`, `x doth become 5` |
| `subtract 2 from x` | `knock 2 off x`, `shave 2 off x`, `take 2 off x` | `deduct 2 from x`, `reduce x by 2`, `decrement x` | |
| `stop` / `skip` / `finish` | `bail out`, `carry on`, `call it a day` | `cease the loop`, `proceed to the next iteration`, `conclude` | |
| `give back x` | `throw back x` | `yield x`, `hand back x`, `answer with x` | |
| `if` | `anytime`, `every time` | `in case`, `supposing that`, `assuming`, `given that`, `in the event that`, `on condition that` | |
| `while` | `keep going while` | `so long as`, `for as long as`, `whilst` | |
| `otherwise` | `or else`, `alternatively` | `failing that`, `in any other case` | `contrariwise` |
| `repeat 5 times:` | `loop 5 times:`, `go around 5 times:` | `iterate 5 times:`, `do this 5 times:` | |
| `is above` / `is below` / `is` / `is not` | | `exceeds`, `falls short of`, `equals`, `differs from`, `is no greater than`, `has reached` | |

Polite or chatty openings are ignored: `Kindly`, `Please`, `Hereby`, `Prithee,`, `Verily,`, `Go ahead and`, `I would like you to`, `Let's`, `We shall`, `Alright,`, `Hey,`, `So`, `Time to` ... Numbers also come as `a dozen`, `two score`, `naught`, `zilch`, and yes/no as `yeah`, `yep`, `aye` / `nope`, `nah`, `nay`. A word that is a variable of yours stays a variable: `state is 5` or `set report to 6` still work; it is only read as a verb where a sentence starts with it and a value follows. A counting word can have several words too (`print "hi" twenty one times`).

### Python libraries
```
    use python's math    (then: math's sqrt(2)  /  call math's sqrt with 2)
    use python's numpy as np
    use sqrt and floor from python's math    (then: sqrt(2)  /  call sqrt with 2)
    call json's dumps with data and indent named 2    (keyword arguments with `named`)
Attributes and methods work on any value (`call text's upper`, `list's count`). Whole numbers are handed to Python as ints
(`range(5)`, `zeros(3)`), and lists passed to Python are converted that way in place. In `call f with a and b`, `and` separates arguments
(use parentheses for a logical `and`). C libraries (libm, libc) are still available to native programs through `extern`.
```
### Libraries of your own
`include` takes `nocalc's math` or `"path/file.zmy"`; Zoomy looks for a library next to the including file, next to your program, in a `zoomy_modules/` folder beside your program, in every folder listed in the `ZOOMY_PATH` environment variable (separated by `:`; `;` on Windows), and finally in Zoomy's own folder. A file is read once however many files include it (so files may include each other). If two files define the same routine or function, the error names both files, and a library that is not found lists the folders it looked in and offers the closest library name. **Namespaces:** `include nocalc's math as m` (or `include "lib/geo.zmy" as g`) puts every routine, function and top-level or global variable that file defines under the prefix, and you write `m's sqrt(x)` or `m.sqrt(x)` (also inside `{...}` in text); the real name is `m_sqrt`. So two libraries can both have a `twice`, and your own `area` never clashes with `g's area`. Only the names the file itself defines are prefixed (not the ones in files it includes), and the renaming is by whole words in the file's code, so give library routines names that are not also everyday words used in the same file's sentences. (`tests/test_modules.py`)

### Errors
Compile errors show `file:line`. Uncaught runtime errors print `zoomy: runtime error: message (file, line N)` and exit 255; `fail with` exits 1.
Using a name that was never made is a compile error that tells you the `Let` line to add. `ZOOMY_DEBUG=1` adds the Python traceback.

---

## Graphics (web pages only)

`--wasm-html` pages can draw with the GPU (WebGL2). The other backends refuse these statements. Arrays hold the data; a mesh vertex is 8 numbers (position, normal, texture coordinates) and a texture pixel is 4 (red, green, blue, alpha, 0 to 255).

* `start the graphics with width 640 and height 400`
* `send the array A to the graphics as mesh 1 with 36 vertices`
* `send the array A to the graphics as texture 1 with width 8 and height 8`
* `import the mesh "car.obj" as mesh 2 scaled by 0.5 and nose along X` reads an OBJ file beside the program when the page is built. Both options can be left out.
* `import the picture "paint.png" as texture 3` (needs Pillow at build time)
* `set the view and projection to the array M` (16 numbers, column by column)
* `set the light direction to X and Y and Z`
* `set the material to shininess 0.6 and glow 0`
* `clear the graphics to 150 and 200 and 255`
* `draw mesh 1 with texture 1 and model matrix array M`
* `update the graphics frame`
* `show the number V in the top left corner` (or top right, bottom left, bottom right). The captions are fixed: time left (V in seconds), place, lap and km/h.

Keys pressed in the page reach `read a key into k without waiting` in browsers with JavaScript Promise Integration. Examples: `examples/graphics/`.

## Number modes

Every number is a 64-bit float unless the program says otherwise. Put the line on its own at the top of a file, or pass the flag on the command line (a command-line choice beats the file).

| Mode | Line at the top of the file | Flag | A number is |
|---|---|---|---|
| floats (default) | `from now on, use floats instead of integers` | `--floats` | a 64-bit IEEE double |
| integers | `from now on, use integers instead of floats` | `--ints` | a 64-bit signed integer |
| unsigned integers | `from now on, use unsigned integers instead of floats` | `--unsigned` | an unsigned 64-bit integer (0..2^64-1) |
| Big Numbers | `from now on, use Big Numbers instead of floats` | `--big` | a whole number of 1024 bits |
| Big Decimals | `from now on, use Big Decimals instead of floats` | `--bigdec` | a binary floating-point number with a 1024-bit mantissa |

**Integers.** Put `from now on, use integers instead of floats` on a line of its own at the top of a file (or pass `--ints` on the command line;
`--floats` forces the default, and a command-line choice beats the file). Every number is then a 64-bit signed integer, in the native ELF and in the
Python backend alike. Arithmetic wraps around on overflow, `/` truncates towards zero, `mod` follows the divisor's sign, `remainder` follows the dividend's,
dividing by zero is a runtime error, and a number with a fraction (`2.5`) is a compile error. Hex and binary literals work: `0xFF`, `0b1010`.
`from now on, use floats instead of integers` is the default and may also be written at the top.

**Unsigned integers.** `from now on, use unsigned integers instead of floats/integers` (or `--unsigned`) makes every number an unsigned 64-bit value (0..2^64-1),
which is what bitboards need (square 63 is just the top bit). Only in this mode do comparisons, `/`, `mod`, loops, printing, `square root` and `abs` use their unsigned
forms (unsigned jumps `ja/jb/...`, `div`, `print_u64`); signed and float programs compile exactly as before. Negative literals wrap (`-1` is 2^64-1). Works in both backends.

**Big Numbers.** `from now on, use Big Numbers instead of floats` (also `... instead of integers`, or build with `--big`) makes every number a whole number of 1024 bits: from -2^1023 to 2^1023 - 1, about 308 digits. It works like integer mode (see "integers" above) with a wider word: `+`, `-` and `*` wrap around at 1024 bits, `/` truncates, `mod` floors, `remainder of` truncates, `to the power of` works with whole exponents, `square root of` is exact, a division by zero is a runtime error, and all the bit operations work on 1024 bits (shift and bit numbers go from 0 to 1023, `0x...` literals can be up to 1024 bits). Numbers are printed and read in full (`read x` accepts a 300-digit number); fractions are not allowed. The names `Big Numbers`, `bignum`, `bigint` and `big integers` all mean the same. Big Numbers work on **every backend**. The Python backend uses real integers. The native (machine-code) and WebAssembly compilers only know 64-bit numbers, so for a Big Numbers program they first rewrite it (`zoomy_big.py`): each Big Number becomes 32 limbs of 32 bits in one large array, every operation becomes a call of the arithmetic library `zoomy_bignum.zmy`, and that library is written in Zoomy itself (add, subtract, multiply, divide, power, square root, shifts, rotates, all bit operations, decimal printing and reading), compiled by the same compiler. Function arguments, locals and temporaries live in frames on a stack inside that array, so recursion works; very deep recursion ends with a "too many nested calls" error (a few thousand levels natively, more in WebAssembly). Results, errors and exit codes match the Python backend. The same limits as for any native or WebAssembly program apply (numbers, yes/no values, fixed-size arrays, functions and routines, `read`/`print`; no text values, lists, files or workers). `tests/test_big.py` checks random programs against Python's own integers, and `tests/test_big_backends.py` checks that the Python, native and WebAssembly backends agree, and tests the library itself.

**Big Decimals.** `from now on, use Big Decimals instead of floats` (or `Big Decimal`, `bigdecimal`, `bigdec`, or build with `--bigdec`) makes every number a binary floating-point number with a **1024-bit mantissa** (about 308 significant digits) and a power-of-two exponent, so the same kind of number is a whole number *and* a fraction: `1 / 3`, `2 ^ 1000`, `0.000000000000000000000000000000000662607015` and `10 ^ 300` all live in the same variable. That is what lets the physical constants load in full on the small side of zero (`planck_constant`, `gravitational_constant`, `electron_mass` are the tiny ones) as well as the huge side. The range is about 1e-926 to 1e616; going over is a runtime error ("a Big Decimal got too large"), going under gives 0. Every operation (`+ - * /`, `mod`, `remainder of`, `square root of`, `floor of`, `ceiling of`, `round of`, whole-number powers, comparisons) is computed exactly and then **cut (truncated) to 1024 bits**, so results are reproducible bit for bit; `1 / 3 * 3` is exactly 1 and `0.1 + 0.2` is exactly `0.3` when printed, but a fraction such as 0.1 is not stored exactly (no binary format can). Numbers are printed in plain notation, never with an exponent, with at most 110 significant digits (rounded on the 111th, trailing zeros trimmed; a whole number above 110 digits is padded with zeros); literals (`0.1`, `1e-30`) are read exactly and cut to 1024 bits, and `read x` takes a sign, digits and a decimal point (up to 300 digits). An array index, a `repeat` count or a character code is the whole part (cut towards zero). A `for` loop takes `floor((end - start) / step + 1e-100) + 1` rounds and sets the variable to `start + k * step`, so `for x from 0 to 1 by 0.1` really runs 11 times. There is no infinity and no NaN: a division by zero and the square root of a negative number are runtime errors. **Big Decimals have `sine of`, `cosine of`, `tangent of`, `arctangent of`, `natural log of` and `exp of`**, good to about 290 significant digits (relative error below 1e-270, checked against a 420-digit reference in `tests/test_bdmath.py`). They are written in Zoomy (`zoomy_bdmath.zmy`: argument reduction, then Taylor or atanh series, all on the Big Decimal operations) and added to a Big Decimals program that uses one of them, so every backend runs the same steps and gives the same digits. Limits: `sine`/`cosine`/`tangent` keep their full accuracy for arguments up to about 1e50 (the reduction by 2 pi uses a 340-digit pi, so 1e100 still gives about 200 digits); `exp of` above 1500 is a "got too large" error and below -2200 gives 0; `natural log of` zero or a negative number is an error. The constants `pi` and `ln2` carry 340 digits. **What Big Decimals still do not have:** `rounded ... to N places` and `format` are refused with a clear message (they only exist for floats); `to the power of` takes whole exponents only (a fractional one is an error); no bit operations. Big Decimals work on **every backend**: Python (reference, `_bd_*` in `zoomy_runtime.py`), native and WebAssembly (they rewrite the program like Big Numbers do, `zoomy_big.py`: each value is 34 slots, and every operation is a call of the library `zoomy_bigdec.zmy`, written in Zoomy; results, errors and exit codes match the Python backend, recursion works to a couple of thousand levels natively and more in WebAssembly, then ends with a "too many nested calls" error). The same limits as for any native or WebAssembly program apply (numbers, yes/no values, fixed-size arrays, functions and routines, `read`/`print`; no text values, lists, files or workers). Big Numbers stay whole-number-only; the two modes are separate. `tests/test_bigdec.py` checks the reference against exact fractions, the library bit for bit against the reference, and the three backends against each other on hand-written and random programs.

`fail with "text"` with a fixed text compiles natively and to WebAssembly in the Big modes too (the arithmetic libraries need it).

---

## Example program (Guess.zmy)
The classic number guessing game.

```Guess.zmy
(Guess the number: the computer picks any number from a defined upper and lower bound, and you'll have to guess it, you have a predefined number of tries.)
(Hints say higher or lower. Type "quit" to give up.)
Let a number be called minimum_number
set minimum_number to 1
Let a number be called maximum_number
set maximum_number to 100
Let a number be called maximum_tries
set maximum_tries to 10

Let a value be called secret
set secret to random between minimum_number and maximum_number
Let a number be called tries
set tries to 0
Let a flag be called won
set won to no
Let a flag be called quit_early
set quit_early to no

print "I am thinking of a number from {minimum_number} to {maximum_number}."
print "You have {maximum_tries} tries."

while tries is less than maximum_tries and not won and not quit_early:
    Let a string be called line
    set line to ask "Guess {tries + 1}: "
    if input_ok is 0 or trim of lowercase of line is "quit":
        set quit_early to yes
    else:
        try:
            Let a number be called guess
            set guess to number from trim of line
            check that guess is at least minimum_number
            check that guess is at most maximum_number
            add 1 to tries
            if guess is secret:
                set won to yes
            else if guess is less than secret:
                print "Higher!"
            else:
                print "Lower!"
        if it fails:
            print "Please type a whole number from {minimum_number} to {maximum_number} (or quit)."

if won:
    print "Correct! You got it in {tries} tries."
else if quit_early:
    print "Giving up? The number was {secret}."
else:
    print "Out of tries. The number was {secret}."
```
