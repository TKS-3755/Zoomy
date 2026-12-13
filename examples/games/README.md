# How the games were made

Eleven games, all written in Zoomy, all playable in a terminal. This guide explains how they are built, so you can read one, learn the pattern, and write your own. If you have never seen Zoomy, do the lessons in [`../learn/`](../learn/README.md) first (lessons 1 to 6 are enough).

Run any game with:

```
python3 zoomy.py examples/games/snake_garden.zmy --run
```

(Add `--native` to insist on a machine-code binary. All the games build natively.)

| Game | What it teaches |
|---|---|
| `star_defender` | formations of enemies, bullets as arrays, a screen buffer |
| `endless_corridor_runner` | pseudo-3D perspective with one multiplication |
| `orbit_duel` | two players, gravity, wrap-around, `define` with many inputs |
| `paddle_rally` | ball physics and a simple computer opponent |
| `snake_garden` | a body that grows, collision against yourself |
| `block_tumble` | shapes stored as data, rotation with arithmetic, clearing rows |
| `maze_muncher` | mazes from text, chasing, a timed power-up |
| `hillside_hopper` | a scrolling level, jumping and gravity, stomping |
| `shadow_courier` | stealth: vision lines, patrols, distraction |
| `ascii_rpg_engine` | a picture canvas, sprites with depth, an Undertale-style dialogue box; see [ASCII_RPG_ENGINE.md](ASCII_RPG_ENGINE.md) |
| `the_chronicles_of_dorrit_nance` | a full RPG: quests, shops, levelling, battles, two endings |

## The house rules

1. **No abbreviated names.** `coins_collected`, never `cc`. Read each line aloud: `add 1 to coins_collected`, `if the_game_is_over:`, `set hero_health to hero_health_maximum`. If it does not sound like English, rename it.
2. **Games in the style of commercial titles** (Block Tumble, Maze Muncher, Hillside Hopper, Shadow Courier) are written from scratch, carry a "FOR EDUCATIONAL PURPOSES ONLY" comment at the top, and use original names. Only the general idea of the genre is used.
3. **Every game must survive random button mashing.** `tests/test_example_collection.py` builds each game natively and feeds it random keys; a runtime error fails the test.

## Why the games are turn-driven

A Zoomy program in a terminal reads whole characters from standard input. It cannot read a key press while a clock ticks. So every game is **one key per turn**: the program draws the screen, reads one key, updates the world one step, and draws again. Pressing any unlisted key means "wait", so the world moves on. Real-time games become "tick" games, and that is fine: it is how the first computer games worked too, and it makes the code easy to test with a script.

## The skeleton every game shares

```
(Comments live in parentheses. The first lines of each game explain the controls.)

make player_column a global number          ← state lives in globals, so every routine can reach it
make the_game_is_over a global flag
Create an array named screen with 336 slots  ← the world lives in arrays

define next_random_number:                  ← a small random-number maker (see below)
    set random_state to (random_state * 48271) mod 2147483647
    give back random_state

routine draw_the_screen:                    ← drawing is its own routine
    ...

routine move_things:                        ← so is each rule of the world
    ...

(main program)
set random_state to 20261213
run draw_the_screen
Let a number be called key_code
while not the_game_is_over:
    read the next character into key_code    ← one key per turn
    if input_ok is 0 or key_code is 113:     ← end of input, or the letter q
        set the_game_is_over to yes
    else:
        if key_code is 97:                   ← 97 is the letter a
            subtract 1 from player_column
        run move_things
        run draw_the_screen
```

Things to notice:

* `routine name:` has no inputs and is called with `run name`. `define name with a and b:` takes inputs, gives something back with `give back`, and is called as `name(a, b)` or `call name with a and b`. A `define` that only does work ends with `give back 0` (the games do this for helper steps that take inputs).
* A **flag** (`Let a flag be called the_game_is_over`, set with `yes` / `no`) is for true/false state. Do not store a flag in a number.
* `read the next character into key_code` gives the character's code (`a` is 97, `q` is 113) and skips whitespace. `input_ok` is 0 once the input has ended; checking it means a game also stops cleanly when a test script runs out of keys.
* A frame is drawn with `write` (no newline) and `print ""` (newline), one row at a time.

## Techniques, each shown in a real game

### 1. Random numbers without a library (every game)

```
define next_random_number:
    set random_state to (random_state * 48271) mod 2147483647
    give back random_state
```

This is a linear congruential generator. Start with any `random_state`, and each call gives the next number. Use `next_random_number() mod 4` for "0, 1, 2 or 3". A fixed starting seed makes the game repeatable, which is what lets the tests replay it.

### 2. A grid in one flat array (`maze_muncher`, `hillside_hopper`, `shadow_courier`, the RPG)

Zoomy arrays are one-dimensional. A grid of 19 columns becomes one array, and one tiny function turns (column, row) into a slot:

```
define cell_of with column and row:
    give back (row * 19) + column

set item cell_of(column, row) of wall_here to 1
if item cell_of(column, row) of wall_here is 1:
```

You get a different array for each kind of thing (`wall_here`, `food_here`), instead of one array of objects.

### 3. Levels as pictures (`maze_muncher`, `hillside_hopper`, the RPG)

Draw the level as text, store it in a text array, and let a routine read it once:

```
set maze_picture to ["###################", "#o.......#.......o#", ...]

for each letter in item row of maze_picture:
    if letter is "#":
        set item cell_of(column, row) of wall_here to 1
    add 1 to column
```

A list literal has to stay on **one line** (multi-line lists are not allowed), so long levels are one long line. If you need to look something up by column later, convert letters to character codes once (`character code of letter`) and store them in a number array. The RPG does this for its 56-by-22 map.

### 4. Arithmetic goes left to right

`2 + 3 * 4` is `(2 + 3) * 4 = 20` in Zoomy, not 14. So write parentheses whenever you mix operators:

```
set distance_squared to (across * across) + (down * down)
```

(Or start the sentence with `Structurally,` to get school-maths precedence.) Two of the games had real bugs from this, fixed by adding parentheses: slimes biting from the other side of the map, and a wrong calendar.

### 5. Names ending in `s` look like collections

Zoomy reads `sides` or `turns` as a list. Use singular names for single values: `side_count`, `rotation_count`. The error message now explains this.

### 6. A screen buffer (`star_defender`, `endless_corridor_runner`)

Rather than deciding what to print for each character while looping, first fill an array with spaces (code 32), stamp things into it with a guarded helper, and print it at the end:

```
define plot with column and row and character_code:
    if column is at least 0 and column is below 24 and row is at least 0 and row is below 14:
        set item (row * 24 + column) of screen to character_code
    give back 0
```

The bounds check inside `plot` means no caller can write off the edge. (Zoomy stops with "array index out of range" if one does. That is useful: the fuzz test finds such bugs.)

### 7. Perspective in one line (`endless_corridor_runner`)

The "3D" corridor is drawn row by row. Rows nearer the bottom of the screen are nearer the player and are drawn wider:

```
define lane_centre_column with lane and row_number:
    give back 20 + (lane * (1 + (row_number * 2)))
```

Row 0 is far away (lanes bunched at the middle), row 9 is close (lanes far apart). An obstacle that is `depth` metres ahead is drawn on row `9 - depth`, and its width grows with the row. Moving the world toward the player (increasing `distance_travelled`) gives the feeling of running forward. That is the whole trick behind early "3D" runners.

### 8. Many things, one array each (`star_defender`)

Eighteen aliens are not eighteen variables. They are one `alien_is_alive` array, and their positions are **computed**, not stored:

```
define alien_column_of with alien_number:
    give back formation_column_offset + ((alien_number mod 6) * 3)
```

Move the whole formation by changing two offsets. Bullets and bombs use the same idea: arrays `bullet_row`, `bullet_column`, with `-1` in a row slot meaning "not in flight".

### 9. Gravity and wrap-around (`orbit_duel`)

Each ship has a speed in two directions. Every second turn, the speed is nudged one step toward the star; thrust adds speed in the facing direction; speed is clamped to ±2; and positions wrap around the arena edges with a helper. A `define` with five inputs (`fly_ship with ship_number and key_code and left_key and ...`) means one function flies both ships, called once per player, instead of two near-identical copies.

### 10. Shapes as data, rotation as arithmetic (`block_tumble`)

Seven pieces, four squares each, are stored as two arrays of offsets from a centre square (`shape_across`, `shape_down`). Turning a piece clockwise is the swap `(across, down) → (0 - down, across)`, done `rotation_count` times:

```
for turn_number from 1 to rotation_count:
    set held_value to across
    set across to 0 - down
    set down to held_value
```

So there is no table of 28 rotated shapes. To move or turn, the game first asks `piece_fits_at(column, row, rotation_count)` and only commits when the answer is `yes`. The "ask first, then do" pattern appears in every game, and it is why pieces never overlap walls.

### 11. Chasing (`maze_muncher`)

A wisp looks at the four neighbouring squares, throws away walls, and picks the one that makes the straight-line distance to the muncher smallest (`distance_between` is a small `define`). When a power berry is eaten, a countdown starts, and during it the wisp picks the neighbour that makes the distance **largest**. That is a whole new behaviour from changing "smallest" to "largest".

### 12. Jumping and standing (`hillside_hopper`)

No physics engine, just three rules each turn:

1. If the square under you is not solid, you fall one row.
2. A jump starts only when the square under you *is* solid, and sets `rising_turns_left` to 4.
3. While `rising_turns_left` is above 0, you rise one row (unless a block is overhead) and the counter drops.

A crawler is stomped when the player lands on it in a turn that started with a fall (`player_fell_this_turn`). The level scrolls by drawing a 40-column window whose left edge follows the player and is clamped between 0 and 40.

### 13. Seeing and being seen (`shadow_courier`)

A guard sees a square if, measured in the guard's own facing direction, the square is 1 to 6 tiles ahead, at most 1 tile to the side (and only when 3 or more tiles ahead, which makes the cone widen), and no wall lies on the straight line between them. The same function, `guard_sees`, both **draws** the `:` cones and **catches** the player, so what you see is exactly what can see you. The pebble (`f`) sets a `guard_curious_turns` counter and a target square: while the counter runs, a guard walks toward the target instead of patrolling.

## The RPG: how a story is structured

`the_chronicles_of_dorrit_nance.zmy` is the largest example. A real story needs very little machinery if you pick the right one:

* **One number carries the whole plot:** `quest_stage` goes 0, 1, 2 ... 6. Every character looks at it to decide what to say (`if quest_stage is 2: ...`), and every plot event sets it to the next value. Adding a character means adding one `if` ladder.
* **Characters are routines**, one `talk_to_...` per person, each a ladder over the stages. That gives them memory without any memory: Reeve Tarn says something different at each stage, and what he finally admits at stage 5 recasts everything he said at stage 0.
* **Places are letters on the map.** Stepping on `V`, `C`, `M`, `S` or `K` calls that place's routine, which runs a small menu loop (`while key_code is not 108:` where 108 is `l` for leave).
* **Combat is one function**, `fight_with enemy_number`. The enemies are parallel arrays (`enemy_health_list`, `enemy_attack_list`, ...) indexed by `enemy_number`, so adding a monster means adding one value to each array. Bosses can't be run from (`enemy_number is at least 5`). The function gives back 1 (won), 2 (fell) or 0 (ran away).
* **Levelling** is a loop, `while hero_experience is at least hero_level * 20:`, so a big reward can give two levels at once.
* **Randomness** (one step in nine on open ground starts a fight) uses the same LCG as every game, so a scripted session always plays the same way.
* **Dying is not game over.** Dorrit wakes at the inn minus half her coin. A story game that throws the player out for dying wastes the story.
* **The ending is a choice, not a boss.** The boss fight comes first, then a key (`r` or `b`) picks one of two epilogues. The game's themes (promises, guilt, who pays for a debt to the sea) are in the dialogue; the mechanics only hold it up.

To write your own story game: decide the stages on paper, write one `talk_to_` routine per character as a ladder over those stages, and give the player one reason to visit each place.

## Testing a game

Because input is just a character stream, a game can be tested by piping keys in:

```
printf 'dddwdd' | ./hillside_hopper
```

`tests/test_example_collection.py` does this with 200 random keys, five times per game. To freeze one frame and inspect it, run the game with a short key string and look at the end of the output. Bugs found this way while writing these games: the snake losing a segment when it ate; array reads below the bottom of the level; slime and guard distances going wrong by arithmetic order; a flag stored in a number. Each of these was a one-line fix once the output showed it.

## Your own game, in five steps

1. Write the **controls** and the **one rule that makes it fun** in a comment at the top.
2. Decide the **state**: globals for single values, one array per kind of thing.
3. Write `draw_the_...` first and run it with no moves. If you can see it, you can debug it.
4. Add **one rule per routine**, each with a `piece_fits_at`-style question before the change.
5. Add the main loop, then mash random keys at it (see the test). Whatever breaks is your next fix.
