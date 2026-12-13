"""ASCII art for the Zoomy ASCII RPG engine (examples/games/ascii_rpg_engine.zmy).
Each sprite: name -> (colour, rows).  A space is see-through.  Colours: 0 plain, 1 grey, 2 green, 3 brown, 4 blue,
5 bright white, 6 red, 7 cyan, 8 magenta, 9 bright yellow.  The hero faces right; everyone else faces left.
Style notes (after Stone Story RPG): thin line work for outlines, ▒ ▓ for cloth and stone, a few details that read at a glance."""

SPRITES = {}
def sprite(name, colour, art):
    SPRITES[name] = (colour, art.strip("\n").split("\n"))

# ---------------------------------------------------------------- characters
sprite("hero", 5, r'''
     _.-==-._
    /▒▒▒▒▒▒▒▒\
 ___\________/___
    | o    o |
    |   ..   |
     \  __  /      ,-.
   ,-'|▒▒▒▒|'-.   (  |
  / / |▒▒▒▒| \ \   `-|
 | |  |▓▓▓▓|  \ \__  |
(*)|  |▒▒▒▒|   '--.\ |
 '-'  |▒▒▒▒|      | |
      |_||_|      | |
      |  | |      | |
     _|  | |_     | |
    (__) (__)     |_|
''')
sprite("villager", 3, r'''
      .-""""-.
     /  ____  \
     |  (oo)  |
     |   \/   |
      \  ==  /
    .-'-.__.-'-.
   / ░░|    |░░ \
  | ░░ |▒▒▒▒| ░░ |
   \_░ |▒▒▒▒| ░_/
      |▒▒▒▒|
      |____|
      |    |
     _|    |_
    (__)  (__)
''')
sprite("rat", 1, r'''
          ,--.
     ,.--'o   \_
  .-'  ,--.   /  \
 /  ,-' ░░ '-'    ~~~~.
/_,'  ░░░░░░  \       '~
  \_/|_|--|_|\_)
   `-'      `-'
''')
sprite("hound", 3, r'''
     /\    /\         ,--.
    /  \__/  \_______/ o  \
   (   ░░░░░░░░░░░░░░     >
    \_/|░░░░░░░░░░░|\___,-'
       |  /|     |\ \
      _| / |    _| \ \
     (__)(_|   (__) (_|
''')
sprite("golem", 1, r'''
        _________
       /   ___   \
      |   (o_o)   |
       \____-____/
     ___|▒▒▒▒▒▒▒|___
    /▓▓▓|▒▒▒▒▒▒▒|▓▓▓\
   |▓▓▓/|▒▒▒▒▒▒▒|\▓▓▓|
   |▓▓/ |▒▒▒▒▒▒▒| \▓▓|
   |__/  |▒▒▒▒▒▒|  \__|
         |▒▒▒▒▒▒|
        /|▒▒▒▒▒▒|\
       /_|______|_\
      (___)    (___)
''')
sprite("cottage", 3, r'''
          __
      ___|__|____
    _/▒▒▒▒▒▒▒▒▒▒▒\_
  _/▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒\_
 /_____________________\
 |   ┌┐        ___    |
 |   └┘       |   |   |
 |____________|___|___|
''')
sprite("tower", 1, r'''
        _
       (_)
      /▓▓▓\
     /_____\
     |▒[ ]▒|
     |▒▒▒▒▒|
     |▒[ ]▒|
     |▒▒▒▒▒|
     |▒[ ]▒|
     |▒▒▒▒▒|
    /|▒▒▒▒▒|\
   /_|_____|_\
''')
sprite("reeds", 2, r'''
 ) | (  |  )
 | | |  |  |
 | ) |  ( |
''')
sprite("pillar", 1, r'''
 ▄▄▄▄▄▄▄
  ▒▒▒▒▒
  ▒▒▒▒▒
  ▒░▒▒▒
  ▒▒▒░▒
  ▒▒▒▒▒
  ▒▒▒▒▒
  ▒▒▒▒▒
 ▓▓▓▓▓▓▓
''')
sprite("gull", 5, r'''
 \_ _/
''')
sprite("tree", 2, r'''
      ,@@@,
   ,@@@@@@@@,
  @@@@@@@@@@@@
   '@@@@@@@@'
      ||||
      ||||
''')
sprite("tree_small", 2, r'''
  ,@@,
 @@@@@@
  '@@'
   ||
''')
sprite("hill", 3, r'''
        ,-"-.
     ,-'     '-.
   ,'   ░░░░    '.
 _/  ░░░░░░░░░░   \_
''')
sprite("house_icon", 3, r'''
  /\
 /__\
 |[]|
''')
sprite("beacon_icon", 9, r'''
  *
 /|\
 |_|
''')
sprite("mill_icon", 3, r'''
 \ /
 -X-
 / \
 |_|
''')
sprite("ruin_icon", 1, r'''
 |_ _|
 |   |_
''')
# ---------------------------------------------------------------- items
sprite("item_hook", 3, r'''
   .-"-.
  (  _  )
   `-| |
     | |
     | |
     | |
     |_|
''')
sprite("item_coat", 4, r'''
  _/\_/\_
 / |▒▒| \
/  |▒▒|  \
|▒▒|▒▒|▒▒|
|▒▒|▒▒|▒▒|
|__|__|__|
''')
sprite("item_cordial", 6, r'''
   _
  [_]
  /▒\
 |▒▒▒|
 |▒▒▒|
 |___|
''')
sprite("item_brandy", 3, r'''
   _
  [_]
  / \
 |:::|
 |:::|
 |___|
''')
# ---------------------------------------------------------------- portraits (small, up to 11 wide, 5 tall)
sprite("portrait_hero", 5, r'''
  _.-==-._
 /▒▒▒▒▒▒▒▒\
 | o    o |
 |   ..   |
  \ \__/ /
''')
sprite("portrait_villager", 3, r'''
  .-""""-.
 /  ____  \
 |  (oo)  |
 |   \/   |
  \  ==  /
''')
sprite("portrait_narrator", 9, r'''
   ,
  ,*,
 (_*_)
   |
''')
