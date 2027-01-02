# Graphics examples

## The race: `lap_race_3d.zmy`

The race scenery comes from Atomic Realm's modular road pack, which may not be redistributed, so it is not in this repository. To build the race:

1. Download the free pack, **[FREE] Base**, from https://atomicrealm.itch.io/modular-roads
2. Copy these files from its `PLUS` folder into this folder (`examples/graphics/`):
   - from `PLUS/obj/`: `road_barier_2a.obj`, `lamp_1.obj`, `Tree3.obj`, `bush_1.obj`
   - from `PLUS/`: `roads_UV.png`
3. From the repository's top folder, build and open the page (needs Pillow for the pictures):

       python3 zoomy.py --wasm-html -o race.html examples/graphics/lap_race_3d.zmy

Press 1 to 4 to choose a car, then drive with W, A, S, D or the arrow keys.

`lap_race_3d.zmy` is written by `make_lap_race.py`; change the script and rerun it.

## Other assets here

- `car_*.obj`, `car_palette.png`: "Low Poly Cars" by Cosmo, CC0 (`cars_License.txt`).
- `F1.obj`: a low-poly Formula 1 model supplied by the project owner.
