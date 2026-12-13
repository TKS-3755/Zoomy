# The ASCII RPG engine

`ascii_rpg_engine.zmy` is a small role-playing engine: detailed multi-line ASCII scenes on top (the *look* of Stone Story RPG: shaded figures, layered scenery, no `#` walls or `@` heroes), and an Undertale-style dialogue box at the bottom (speaker tab, portrait, a page of text, a ▼ prompt). It is **turn-driven**, one key per turn, not side-scrolling. This file is the engine with a tiny placeholder demo on top; the real story comes later.

Run it: `python3 zoomy.py examples/games/ascii_rpg_engine.zmy --run`  (press `c` on the title screen for colour).

> The `.zmy` is **generated**. Edit `tools/ascii_rpg_art.py` (pictures), `tools/ascii_rpg_engine.template.zmy` (the engine and the story ladders) and `tools/make_ascii_rpg.py` (numbering, word-wrapping), then run `python3 tools/make_ascii_rpg.py`. Why: pictures and text live in arrays, an array slot needs a number, and the script does the counting. `tests/test_example_collection.py` fails if the generated file is stale.

## The one idea: everything draws into a canvas

The screen is a **76 by 24 canvas**: two arrays, `canvas_glyph` and `canvas_colour`, 1824 cells each. Rows 0 to 15 are the scene, rows 16 to 23 are the dialogue box. Every routine only *plots cells*; one routine, `show_the_canvas`, prints the whole thing at the end of each turn. Because everything (pictures, words, numbers, bars) is plotted the same way, layering, clipping and colour are solved once.

### Glyphs are numbers
Zoomy's native compiler can't change a character inside a string, so a cell holds a **glyph number**, an index into `glyph_list`: 0 is the space, 1 to 94 are the ASCII characters `!` to `~`, and 95 onwards are the block and box characters (`░ ▒ ▓ █ ╔ ═ ║ …`). The build script collects every non-ASCII character used in the art, so adding a character to a picture just works.

### Sprites
A picture is a few rows of text in `art_row_list`. A table says where each one starts (`sprite_first_row_list`), how tall it is, and its colour. `stamp sprite at column, row` copies it onto the canvas:
* a **space is see-through** outside a row's first and last mark, and **solid inside**, so a figure in front hides what is behind it;
* `~` and `*` have their own colours (waves and light), the rest take the sprite's colour;
* `stand` puts a figure's feet on the ground line (row 14); `stand_far_away` puts it on the horizon (row 11), which is how scenes get depth: far things first, near things last.

### Text
Every line of words is a **piece** in `piece_list`. `put_piece n` writes piece *n* at the text cursor (`text_at column, row, colour`); `put_number v` writes a number digit by digit. A battle line like "Hound hits you for 7." is four calls: the enemy's name piece, the "hits you for" piece, the number, the full stop. Boxes never need padding, since the frame is just cells around the text.

### Dialogue
`speak speaker, first_piece, line_count` draws the box, the speaker's name on the top edge, their portrait, up to 4 lines, and waits for a key. In the template you write dialogue as

```
@@SAY villager | Placeholder. The Beacon in the north has gone dark.@@
```

and the script word-wraps it to the box and turns it into `call speak with ...` lines (with the text left in a comment). Long speeches become several pages.

### Scenes
`paint_scene n` builds a background from `fill_rows`, `scatter` (stars, dust, using a fixed scenery seed so a scene never changes between turns) and sprites; then you `stand` the characters in it. Adding a place means adding a branch there and a routine that paints the scene, stands the people, and calls `ask_menu` for the options.

### Battles, map, shop, sheet
* `fight_with enemy` is one function with enemy stats in parallel arrays, a log of "what just happened" that the box shows after each key, and bars from `draw_bar`.
* The **map** is an illustrated picture with places on a graph (`road_from_list`, `road_to_list`, `road_length_list`); a journey rolls a one-in-four chance of a fight per unit of road length.
* The **shop** and **sheet** show item art (hook, coat, bottles) with labels and numbers on the canvas.

## Adding your own
1. Draw a sprite in `tools/ascii_rpg_art.py` (`sprite("name", colour, r'''...''')`). Name it `portrait_...` to use it as a speaker's face. Everyone except the hero faces left.
2. Use it in the template as `sprite_name`.
3. Run `python3 tools/make_ascii_rpg.py`.

## Limits and honest notes
* Output is plain text: no animation, so "frames" are redrawn screens.
* Colour uses ANSI codes written only when the colour changes; plain mode (no `c` at the title) prints none.
* Native Zoomy can't pass text to a function, so text goes through the piece list and numbers through `put_number`.
* The pictures are a first pass; the engine is built so you can redraw them without touching any code.
