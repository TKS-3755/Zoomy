# Graphics examples

## The race: `lap_race_3d.zmy`

The race track and its scenery come from Atomic Realm's modular road pack, which may not be redistributed, so it is not in this repository. To build the race:

1. Download the free pack, **[FREE] Base**, from https://atomicrealm.itch.io/modular-roads
2. Copy these files from its `PLUS` folder into this folder (`examples/graphics/`):
   - from `PLUS/obj/`: `Road1.obj`, `Road1_Curve3.obj`, `Road1_Curve4.obj`, `road_barier_2a.obj`, `road_barier_2b.obj`, `lamp_1.obj`, `Tree3.obj`, `Tree4.obj`, `bush_1.obj`, `hazzard_cone_1.obj`, `traffic_barell_1.obj`, `traffic_light_1.obj`
   - from `PLUS/`: `Road1_B.png`, `roads_UV.png`
3. From the repository's top folder, build the map and then the page (needs Pillow for the pictures):

       python3 examples/graphics/make_lap_race.py
       python3 zoomy.py --wasm-html -o race.html examples/graphics/lap_race_3d.zmy

Press 1 to 4 to choose a car, then drive with W, A, S, D or the arrow keys (or the buttons on a touchscreen). Brake for tight bends and steer against the push. The F1 is light and poor on grass, the Fenyr fastest on straights, the police car quick out of bends, and the jeep slow but grippy.

`make_lap_race.py` writes `lap_race_3d.zmy` and the two map meshes (`track_roads.obj`, `track_props.obj`); change the script and rerun it. The circuit is the list `TURNS` in it.

## Other assets here

- `car_*.obj`, `car_palette.png`: "Low Poly Cars" by Cosmo, CC0 (`cars_License.txt`).
- `F1.obj`: a low-poly Formula 1 model supplied by the project owner.
