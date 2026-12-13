# Zoomy examples

* `learn/` has 25 numbered lessons (see [learn/README.md](learn/README.md)), from printing and arithmetic to sorting, recursion, mazes, ciphers and a bank built from tables. Read them in order; each one prints what it is doing.
* `games/` (see [games/README.md](games/README.md), which explains how every game was made) has turn-driven games that play in a terminal (one key per turn, then a new frame): Star Defender, Endless Corridor Runner, Orbit Duel, Paddle Rally, Snake Garden, and the homages Block Tumble, Maze Muncher, Hillside Hopper and Shadow Courier, the picture-based **ASCII RPG engine** (see [games/ASCII_RPG_ENGINE.md](games/ASCII_RPG_ENGINE.md)), and the full role-playing adventure **The Chronicles of Dorrit Nance** (a fen-country story with an overworld, five places, a five-step quest, shops, levelling, turn-based battles and a choice of two endings). Run one with `python3 zoomy.py examples/games/snake_garden.zmy --run`.

## House rules for examples

1. **No abbreviated names.** `hours`, never `h`; `time_manager`, never `tm`.
2. **Code reads like an English phrase**: `if the_well_overflowed:`, `add 1 to coins_collected`.
3. Games in the style of commercial titles are written from scratch, use original names, and begin with a **FOR EDUCATIONAL PURPOSES ONLY** disclaimer. Only public-domain ideas or generic mechanics are used.
4. Every example must build and run; `python3 tests/test_example_collection.py` checks this, the naming rule and the disclaimers.

## Things learned while writing them
* Arithmetic is strictly left to right: parenthesise (`(a * a) + (b * b)`) or start with `Structurally,`.
* A name ending in `s` is read as a collection; use `side_count`, not `sides`.
* Declare several names with `Let numbers be called a, b and c`; one name needs `Let a number be called x`.
