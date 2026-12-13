#!/usr/bin/env python3
"""Builds examples/games/ascii_rpg_engine.zmy from the art in ascii_rpg_art.py and the engine template below.

Why a build script?  The engine keeps its pictures and its text in arrays, and an array item has to be set one
row at a time with a numeric index.  The script numbers the rows for you, word-wraps dialogue into the box,
and writes the names (sprite_hero, piece_swings, ...) that the engine uses, so the .zmy stays readable.
Run:  python3 tools/make_ascii_rpg.py            (writes the .zmy)
"""
import os, re, sys, textwrap
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from ascii_rpg_art import SPRITES

OUT = os.path.join(os.path.dirname(HERE), "examples", "games", "ascii_rpg_engine.zmy")
TEXT_WIDTH = 56          # characters per dialogue line inside the box (the portrait takes the left side)

def esc(text):
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("{", "\\{").replace("}", "\\}")

# ------------------------------------------------------------------ glyphs
NAMED_GLYPHS = {"light_shade": "░", "medium_shade": "▒", "dark_shade": "▓", "full_block": "█",
                "box_top_left": "╔", "box_across": "═", "box_top_right": "╗", "box_down": "║",
                "box_bottom_left": "╚", "box_bottom_right": "╝", "down_triangle": "▼", "dot": "·",
                "heart": "♥", "diamond": "◆", "tilde": "~", "equals": "=", "period": ".", "star": "*", "apostrophe": "'"}
ascii_glyphs = [chr(c) for c in range(33, 127)]                      # ids 1..94
extras = []
for ch in list(NAMED_GLYPHS.values()) + [c for _, rows in SPRITES.values() for r in rows for c in r]:
    if ord(ch) > 126 and ch not in extras: extras.append(ch)
glyph_chars = [" "] + ascii_glyphs + extras
def gid(ch): return glyph_chars.index(ch)
EXTRA_FIRST, EXTRA_LAST = 95, len(glyph_chars) - 1

# ------------------------------------------------------------------ sprites
sprite_names = list(SPRITES)
art_rows, first_row = [], {}
for name in sprite_names:
    first_row[name] = len(art_rows); art_rows.extend(SPRITES[name][1])

# ------------------------------------------------------------------ pieces (lines of text the engine puts on the canvas)
pieces, piece_names = [], {}
def piece(text, name=None):
    pieces.append(text)
    if name: piece_names[name] = len(pieces) - 1
    return len(pieces) - 1

SPEAKERS = ["hero", "villager", "narrator"]
HERO_NAME = "TRAVELLER"
PLACES = ["Village", "Mill", "Ruin", "Beacon"]
ENEMIES = ["Rat", "Hound", "Golem"]
speaker_title = {"hero": HERO_NAME, "villager": "VILLAGER", "narrator": "..."}
for s in SPEAKERS: piece("[ %s ]" % speaker_title[s], "speaker_name_" + s)
for p in PLACES: piece(p, "place_name_" + p.lower())
for e in ENEMIES: piece(e, "enemy_name_" + e.lower())
FIXED = {
 "star": "* ", "swings": "* You swing for ", "tolls": "* Your toll rattles it for ", "drinks": "* You drink cordial. Health is now ",
 "no_breath": "* You are too winded to toll.", "no_cordial": "* No cordial left.", "cannot_run": "* There is no running from this one.",
 "run_failed": "* You cannot get away!", "ran_away": "* You limp away.", "hits": " hits you for ", "is_beaten": " is beaten.",
 "blocks": " blocks the way.", "period": ".", "invalid": "* (Pick one of the choices below.)",
 "battle_menu": "[A] Swing    [E] Toll (4 breath)    [H] Cordial x", "what_now": "* What will you do?",
 "hero_name": HERO_NAME, "level_label": "  L", "hp_label": "HP ", "breath_label": "BR ", "slash": "/",
 "you_earn": "* You earn ", "experience_label": " experience and ", "coin_label": " coin.", "level_up": "* LEVEL UP! You are now level ",
 "fall_down": "* You collapse... and wake in the village, half your coin gone.",
 "village_menu": "[T] Talk    [B] Shop    [I] Inn (8 coin)    [L] Leave", "mill_menu": "[T] Talk    [I] Inn (8 coin)    [L] Leave",
 "ruin_menu": "[S] Search    [L] Leave", "beacon_menu": "[C] Climb the Beacon    [L] Leave",
 "map_prompt": "* Where to? Press a place's number.    [I] Sheet    [Q] Quit",
 "no_road": "* There is no road that way.", "here_marker": "YOU ARE HERE",
 "shop_menu": "[P] Cordial  [T] Brandy  [W] Hook  [C] Coat  [L] Leave", "shop_coin": "COIN ",
 "shop_ok": "* Sold. Take care out there.", "shop_poor": "* Not enough coin.", "shop_have": "* You already have one.", "shop_hello": "* Take a look around.",
 "label_cordial": "Cordial 10", "label_brandy": "Brandy 12", "label_hook": "Hook 45", "label_coat": "Coat 35", "owned": "(owned)",
 "inn_ok": "* You sleep well. Health and breath are full.", "inn_poor": "* A bed costs 8 coin.",
 "sheet_title": "THE TRAVELLER", "health_label": "Health   ", "breath_long": "Breath   ", "attack_label": "Attack   ", "defense_label": "Defense  ",
 "coin_long": "Coin     ", "exp_label": "Exp      ", "key_prompt": "(any key)", "title_line_1": "A S C I I   R P G   E N G I N E",
 "title_line_2": "Stone-Story-style art, Undertale-style words, written in Zoomy", "title_line_3": "Press C for colour, any other key for plain text.",
 "title_line_4": "(This is a demo: the story is placeholder text.)", "found_coin": "* You find a few coin in the rubble.", "found_nothing": "* Nothing else here.",
 "beacon_dark": "* The Beacon is dark. Somebody should do something about that.", "rest_piece": "* You rest.", "end_line": "* THE END. Thanks for playing.",
 "steps_label": "Steps ", "cordial_x": "Cordial x", "hook_label": "Hook", "gaff_none": "Plain hook", "coat_none": "no coat", "coat_have": "Oilskin coat",
 "level_long": "Level    ", "travel_line": "* You travel to ", "walk_on": " ... and arrive.",
}
for k, v in FIXED.items(): piece(v, "piece_" + k)

dialogue_calls = []
def say(speaker, text):
    """Word-wrap `text` into boxes of up to 4 lines. Returns a list of (first_piece, line_count)."""
    lines = textwrap.wrap(text, TEXT_WIDTH); pages = []
    for i in range(0, len(lines), 4):
        chunk = lines[i:i + 4]; first = len(pieces)
        for l in chunk: pieces.append(l)
        pages.append((first, len(chunk)))
    return pages

# ------------------------------------------------------------------ the engine template (Zoomy)
TEMPLATE = open(os.path.join(HERE, "ascii_rpg_engine.template.zmy")).read()

def expand_say(m):
    indent, speaker, text = m.group(1), m.group(2).strip(), m.group(3).strip()
    out = []
    for first, count in say(speaker, text):
        shown = re.sub(r'[(){}"\\]', "", text)[:44]
        out.append('%scall speak with speaker_%s and %d and %d    (%s)' % (indent, speaker, first, count, shown))
    return "\n".join(out)

body = re.sub(r"^([ ]*)@@SAY ([a-z]+) \| (.*?)@@[ ]*$", expand_say, TEMPLATE, flags=re.M)

# ------------------------------------------------------------------ assemble the generated sections
def constants(prefix, names, values):
    decl = ["make %s%s a global number" % (prefix, n) for n in names]
    sets = ["set %s%s to %d" % (prefix, n, v) for n, v in zip(names, values)]
    return decl, sets
decl, sets = [], []
d, s = constants("sprite_", sprite_names, range(len(sprite_names))); decl += d; sets += s
d, s = constants("glyph_", list(NAMED_GLYPHS), [gid(c) for c in NAMED_GLYPHS.values()]); decl += d; sets += s
for name, idx in piece_names.items():
    cname = name if name.startswith("piece_") else name
    decl.append("make %s a global number" % cname); sets.append("set %s to %d" % (cname, idx))
for i, s_ in enumerate(SPEAKERS):
    decl.append("make speaker_%s a global number" % s_); sets.append("set speaker_%s to %d" % (s_, i))
for nm, key in (("speaker_name_piece_first", "speaker_name_hero"), ("place_name_piece_first", "place_name_village"), ("enemy_name_piece_first", "enemy_name_rat")):
    decl.append("make %s a global number" % nm); sets.append("set %s to %d" % (nm, piece_names[key]))
decl.append("make extra_glyph_first a global number"); decl.append("make extra_glyph_last a global number")
sets.append("set extra_glyph_first to %d" % EXTRA_FIRST); sets.append("set extra_glyph_last to %d" % EXTRA_LAST)
decl.append("make sprite_portrait_first a global number"); sets.append("set sprite_portrait_first to %d" % sprite_names.index("portrait_hero"))
decl.append("make sprite_enemy_first a global number"); sets.append("set sprite_enemy_first to %d" % sprite_names.index("rat"))

def one_line_list(items): return "[" + ", ".join('"%s"' % esc(i) for i in items) + "]"
overrides = [0] * len(glyph_chars); overrides[gid("~")] = 7; overrides[gid("*")] = 9; overrides[gid("♥")] = 6
sprite_section = ["(The sprite table: where each picture starts in art_row_list, how tall it is, and its colour.)",
  "set sprite_first_row_list to " + ", ".join(str(first_row[n]) for n in sprite_names),
  "set sprite_height_list to " + ", ".join(str(len(SPRITES[n][1])) for n in sprite_names),
  "set sprite_colour_list to " + ", ".join(str(SPRITES[n][0]) for n in sprite_names)]
art_section = ["set art_row_list to " + one_line_list([""] * len(art_rows))]; index = 0
for name in sprite_names:
    art_section.append("(sprite: %s)" % name)
    for r in SPRITES[name][1]:
        art_section.append('set item %d of art_row_list to "%s"' % (index, esc(r))); index += 1
piece_section = ["set piece_list to " + one_line_list([""] * len(pieces))]
for i, p in enumerate(pieces): piece_section.append('set item %d of piece_list to "%s"' % (i, esc(p)))

glyph_section = ["set glyph_list to " + one_line_list(glyph_chars),
                 "set glyph_override_list to " + ", ".join(map(str, overrides))]

result = body
result = result.replace("@@GLOBALS@@", "\n".join(decl))
result = result.replace("@@COUNTS@@", "SPRITES=%d GLYPHS=%d ROWS=%d PIECES=%d" % (len(sprite_names), len(glyph_chars), len(art_rows), len(pieces)))
result = result.replace("@@SPRITE_COUNT@@", str(len(sprite_names))).replace("@@GLYPH_COUNT@@", str(len(glyph_chars)))
result = result.replace("@@PLACE_ICONS@@", "set place_icon_list to " + ", ".join(str(sprite_names.index(n)) for n in ("house_icon", "mill_icon", "ruin_icon", "beacon_icon")))
result = result.replace("@@NAME_THE_THINGS@@", "\n".join(sets))
result = result.replace("@@SPRITE_TABLE@@", "\n".join(sprite_section))
result = result.replace("@@GLYPH_TABLE@@", "\n".join(glyph_section))
result = result.replace("@@ART_ROWS@@", "\n".join(art_section))
result = result.replace("@@PIECES@@", "\n".join(piece_section))
if "--check" in sys.argv:
    same = os.path.exists(OUT) and open(OUT).read() == result
    print("up to date" if same else "OUT OF DATE: run python3 tools/make_ascii_rpg.py"); sys.exit(0 if same else 1)
open(OUT, "w").write(result)
print("wrote", OUT, "(%d sprites, %d glyphs, %d art rows, %d pieces)" % (len(sprite_names), len(glyph_chars), len(art_rows), len(pieces)))
