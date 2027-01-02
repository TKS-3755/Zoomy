"""Writes the race beside this file: lap_race_3d.zmy, and the map it draws (track_roads.obj, track_props.obj).
The map is built from Atomic Realm's modular road pack (see README.md). Change this script and rerun it:
    python3 make_lap_race.py"""
import math
import os
import random
CARS = [  # name, colour (paint), speed in radians a frame
    ("red", (220, 40, 40), "0.0205"),
    ("blue", (40, 80, 220), "0.0200"),
    ("yellow", (230, 200, 40), "0.0195"),
    ("green", (40, 180, 80), "0.0190"),
]
L = []

# ---- the map: a circuit of road tiles, then the scenery round it ----
HERE = os.path.dirname(os.path.abspath(__file__))
SCALE = 0.6                  # a 12 unit tile becomes 7.2
SURFACE = 0.2                # the road surface is this far above a tile's base, in the pack's units
SAMPLES = 720                # points of the centre line the program looks positions up in
PACK_NEEDED = ["Road1.obj", "Road1_Curve3.obj", "Road1_Curve4.obj", "road_barier_2a.obj", "road_barier_2b.obj",
               "lamp_1.obj", "Tree3.obj", "Tree4.obj", "bush_1.obj", "hazzard_cone_1.obj",
               "traffic_barell_1.obj", "traffic_light_1.obj", "Road1_B.png", "roads_UV.png"]

# the circuit, in order: ("S", tiles) straight, ("L" or "R", radius) a quarter turn; 18 and 42 are the pack's two curves
TURNS = [("L", 42), ("L", 18), ("R", 18), ("L", 18), ("L", 42), ("L", 18)]


def solve_straights():
    """the straight lengths (in tiles) that close the loop without the road crossing or touching itself"""
    best = None
    rng = random.Random(3)
    for _ in range(200000):
        lengths = [rng.randint(0, 9) for _ in TURNS]
        lengths[0] = rng.randint(6, 10)                      # the start straight
        plan = []
        for n, turn in zip(lengths, TURNS):
            plan += [("S", n), turn]
        x = z = 0.0
        hx, hz = 0.0, 1.0
        for kind, size in plan:
            if kind == "S":
                x, z = x + hx * 12 * size, z + hz * 12 * size
            else:
                nx, nz = (hz, -hx) if kind == "L" else (-hz, hx)
                x, z = x + hx * size + nx * size, z + hz * size + nz * size
                hx, hz = nx, nz
        if abs(x) > 1e-6 or abs(z) > 1e-6:
            continue
        pts = walk(plan)[1]
        total = sum(math.dist(pts[i - 1], pts[i]) for i in range(len(pts)))
        coarse = resample(pts, int(total / 6))
        n = len(coarse)
        clear = all(math.dist(coarse[i], coarse[j]) > 30
                    for i in range(n) for j in range(i + 8, n) if min(j - i, n - (j - i)) > 8)
        if not clear:
            continue
        score = -abs(total - 900)
        if best is None or score > best[0]:
            best = (score, plan)
    if best is None:
        raise SystemExit("no closed circuit found")
    return best[1]


def walk(plan):
    """-> (the tiles to place, the centre line), in the pack's units, starting at (0, 0) heading +z"""
    x = z = 0.0
    hx, hz = 0.0, 1.0
    tiles, line = [], []
    for kind, size in plan:
        if kind == "S":
            for _ in range(size):
                ax, az = hz, -hx                              # where the tile's own +x goes
                ox, oz = x + hx * 6, z + hz * 6
                tiles.append(("Road1", (ax, az), (hx, hz), (ox, oz)))
                for k in range(12):
                    line.append((x + hx * k, z + hz * k))
                x, z = x + hx * 12, z + hz * 12
            continue
        R = size
        mesh = "Road1_Curve3" if R == 18 else "Road1_Curve4"
        if kind == "L":                                       # entered at the tile's (0,-6), left at (R, R-6)
            ax, az, bx, bz = hz, -hx, hx, hz
            ox, oz = x + bx * 6, z + bz * 6
        else:                                                 # the same tile driven the other way round
            ax, az, bx, bz = -hx, -hz, hz, -hx
            ox, oz = x - ax * R - bx * (R - 6), z - az * R - bz * (R - 6)
        tiles.append((mesh, (ax, az), (bx, bz), (ox, oz)))
        steps = int(R * math.pi / 2)
        for k in range(steps):
            t = math.pi / 2 * (k / steps if kind == "L" else 1 - k / steps)
            lx, lz = R - R * math.cos(t), -6 + R * math.sin(t)
            line.append((ox + ax * lx + bx * lz, oz + az * lx + bz * lz))
        nx, nz = (hz, -hx) if kind == "L" else (-hz, hx)
        x, z = x + hx * R + nx * R, z + hz * R + nz * R
        hx, hz = nx, nz
    return tiles, line


def resample(line, count):
    """`count` points evenly spaced round the closed line"""
    closed = line + [line[0]]
    lengths = [math.dist(closed[i], closed[i + 1]) for i in range(len(line))]
    step = sum(lengths) / count
    out, i, done = [], 0, 0.0
    for k in range(count):
        want = k * step
        while done + lengths[i] < want:
            done += lengths[i]
            i += 1
        f = (want - done) / (lengths[i] or 1)
        a, b = closed[i], closed[i + 1]
        out.append((a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f))
    return out


def load_obj(name):
    v, vt, vn, faces = [], [], [], []
    with open(os.path.join(HERE, name), encoding="utf-8", errors="replace") as f:
        for raw in f:
            p = raw.split()
            if not p:
                continue
            if p[0] == "v":
                v.append(tuple(map(float, p[1:4])))
            elif p[0] == "vt":
                vt.append(tuple(map(float, p[1:3])))
            elif p[0] == "vn":
                vn.append(tuple(map(float, p[1:4])))
            elif p[0] == "f":
                faces.append([tuple(int(i) if i else 0 for i in (c.split("/") + ["", ""])[:3]) for c in p[1:]])
    return v, vt, vn, faces


class Merged:
    """many copies of pack models in one OBJ, so the whole lot is one draw"""
    def __init__(self):
        self.lines, self.v, self.vt, self.vn, self.cache = [], 0, 0, 0, {}

    def add(self, name, ax, bx, origin, scale=1.0, lift=0.0):
        """model x goes along ax and model z along bx (both (x, z) on the ground); origin is in race units"""
        v, vt, vn, faces = self.cache.setdefault(name, load_obj(name + ".obj"))
        s = SCALE * scale
        for x, y, z in v:
            self.lines.append("v %.3f %.3f %.3f" % (origin[0] + (ax[0] * x + bx[0] * z) * s, y * s + lift,
                                                   origin[1] + (ax[1] * x + bx[1] * z) * s))
        self.lines += ["vt %.5f %.5f" % t[:2] for t in vt]
        self.lines += ["vn %.4f %.4f %.4f" % (ax[0] * x + bx[0] * z, y, ax[1] * x + bx[1] * z) for x, y, z in vn]
        for face in faces:
            self.lines.append("f " + " ".join("%d/%s/%s" % (i + self.v, t + self.vt if t else "", n + self.vn if n else "")
                                              for i, t, n in face))
        self.v, self.vt, self.vn = self.v + len(v), self.vt + len(vt), self.vn + len(vn)

    def save(self, name):
        with open(os.path.join(HERE, name), "w") as f:
            f.write("\n".join(self.lines) + "\n")


def build_map():
    missing = [n for n in PACK_NEEDED if not os.path.isfile(os.path.join(HERE, n))]
    if missing:
        raise SystemExit("missing from " + HERE + ": " + ", ".join(missing) + "\nSee README.md: download the free road pack.")
    plan = solve_straights()
    tiles, line = walk(plan)
    roads, props = Merged(), Merged()
    for name, ax, bx, (ox, oz) in tiles:
        roads.add(name, ax, bx, (ox * SCALE, oz * SCALE), lift=-SURFACE * SCALE)
    path = resample([(x * SCALE, z * SCALE) for x, z in line], SAMPLES)
    lap = sum(math.dist(path[i - 1], path[i]) for i in range(SAMPLES))
    step = lap / SAMPLES

    def at(i):
        """point, forward direction and right direction of the centre line at sample i"""
        i %= SAMPLES
        a, b = path[i - 2], path[(i + 2) % SAMPLES]
        d = math.dist(a, b)
        f = ((b[0] - a[0]) / d, (b[1] - a[1]) / d)
        return path[i], f, (-f[1], f[0])

    def bend(i):
        """+1 where the road turns right, -1 where it turns left, 0 where it is straight"""
        f, g = at(i - 5)[1], at(i + 5)[1]
        c = f[0] * g[1] - f[1] * g[0]
        return 0 if abs(c) < 0.03 else (1 if c > 0 else -1)

    taken = []

    def free(x, z, clearance):
        return (all(math.dist((x, z), q) > clearance for q in path)
                and all(math.dist((x, z), q[:2]) > q[2] + 0.6 for q in taken))

    def place(name, x, z, fwd, scale=1.0, size=1.0):
        """the model's x axis along `fwd`"""
        props.add(name, fwd, (-fwd[1], fwd[0]), (x, z), scale, lift=-0.1)
        taken.append((x, z, size))

    def beside(i, off):
        p, f, r = at(i)
        return p[0] + r[0] * off, p[1] + r[1] * off, f, r

    every = lambda dist: max(1, round(dist / step))

    # the start: a light arm over the road from the left, barriers along the start straight
    x, z, f, r = beside(8, -4.3)
    place("traffic_light_1", x, z, r, 1.3)
    for i in range(-36, 56, every(9)):
        for side in (-4.3, 4.3):
            x, z, f, r = beside(i, side)
            if free(x, z, 4.0):
                place("road_barier_2a", x, z, f, 0.8, 0.5)
    # red and white barriers round the outside of every bend, cones inside it
    for n, i in enumerate(range(0, SAMPLES, every(3.5))):
        turn = bend(i)
        if turn:
            x, z, f, r = beside(i, -4.4 * turn)
            if free(x, z, 4.0):
                place("road_barier_2a" if n % 2 else "road_barier_2b", x, z, f, 1.0, 0.5)
    for i in range(0, SAMPLES, every(5)):
        turn = bend(i)
        if turn:
            x, z, f, r = beside(i, 3.9 * turn)
            if free(x, z, 3.6):
                place("hazzard_cone_1", x, z, f, 1.4, 0.3)
    # tyre-like barrels where a straight runs into a bend
    for i in range(SAMPLES):
        if bend(i) == 0 and bend(i + 1) != 0:
            turn = bend(i + 1)
            for k in range(3):
                x, z, f, r = beside(i + k * 2, -5.6 * turn)
                if free(x, z, 4.6):
                    place("traffic_barell_1", x, z, f, 0.8, 0.5)
    # lamps down the straights, their arms over the road
    for n, i in enumerate(range(70, SAMPLES, every(18))):
        if bend(i) == 0:
            side = 1 if n % 2 else -1
            x, z, f, r = beside(i, 4.8 * side)
            if free(x, z, 4.4):
                place("lamp_1", x, z, (-r[0] * side, -r[1] * side), 1.0, 0.5)
    # woods: groves beside the road, and loose trees and bushes further off
    rng = random.Random(9)
    xs, zs = [p[0] for p in path], [p[1] for p in path]
    for _ in range(16):
        gx, gz, _, _ = beside(rng.randrange(SAMPLES), rng.choice((-1, 1)) * rng.uniform(11, 22))
        for _ in range(5):
            x, z = gx + rng.uniform(-6, 6), gz + rng.uniform(-6, 6)
            if free(x, z, 7.5):
                place(rng.choice(("Tree3", "Tree3", "Tree4")), x, z, (1, 0), rng.uniform(0.8, 1.35), 1.0)
    for _ in range(30):
        x, z = rng.uniform(min(xs) - 45, max(xs) + 45), rng.uniform(min(zs) - 45, max(zs) + 45)
        if free(x, z, 10):
            place(rng.choice(("Tree3", "Tree4")), x, z, (1, 0), rng.uniform(0.9, 1.6), 1.5)
    bushes = 0
    while bushes < 3:                                           # the bush model is heavy: a few, near the road
        x, z, _, _ = beside(rng.randrange(SAMPLES), rng.choice((-1, 1)) * rng.uniform(6.5, 9))
        if free(x, z, 5.5):
            place("bush_1", x, z, (1, 0), rng.uniform(0.8, 1.2), 1.2)
            bushes += 1
    roads.save("track_roads.obj")
    props.save("track_props.obj")
    print("map: %d tiles, %d pieces of scenery, lap %.0f" % (len(tiles), len(taken), lap))
    return path, lap


def lateral(offset):
    """moves (cx, cz) sideways from the middle of the road: positive is to the right"""
    return [
        "    set tangent_x to track_x(car_angle + %.6f) - track_x(car_angle)" % AHEAD,
        "    set tangent_z to track_z(car_angle + %.6f) - track_z(car_angle)" % AHEAD,
        "    calculate the square root of ((tangent_x * tangent_x) + (tangent_z * tangent_z)) and store the result in tangent_len",
        "    set cx to cx + (((0 - tangent_z) / tangent_len) * " + offset + ")",
        "    set cz to cz + ((tangent_x / tangent_len) * " + offset + ")",
    ]


PATH, LAP = build_map()
# a car's progress is an angle, 2 pi a lap. Its speed is kept as before (km/h = speed * 5400), so this turns it into progress:
PACE = 21.6 * 2 * math.pi / LAP
AHEAD = 2 * math.pi / LAP                                        # the angle of one unit of road

# ---- how the cars drive (distances in race units, speeds in the program's own unit: km/h = speed * 5400) ----
CARS_STATS = [  # top speed, acceleration, torque, grip (how well it holds a bend), weight
    (0.0344, 1.05, 1.00, 1.12, 0.8),   # F1: quick everywhere, light, hopeless on grass
    (0.0365, 0.90, 0.98, 1.04, 1.0),   # Fenyr: fastest on the straights, wide in bends
    (0.0340, 1.20, 1.05, 1.16, 1.3),   # police: pulls hard out of bends
    (0.0326, 1.05, 1.20, 1.42, 1.7),   # jeep: slow, but grips, shrugs off knocks and likes grass
]
GRASS = [0.35, 0.40, 0.45, 0.75]     # the share of top speed each car keeps on the grass
DRIFT = 4.0                          # how hard a bend pushes a car outward
STEER = 0.11                         # sideways units a frame at speed
BRAKE = 0.0008
SKILL = [0.975, 0.955, 0.935]        # the three rivals' share of what their cars can do
LANES = [-2.4, 1.4, 2.8]


def bends():
    """signed curvature of the road at each sample: positive where it turns right"""
    n = len(PATH)
    heading = [math.atan2(PATH[(i + 1) % n][1] - PATH[i - 1][1], PATH[(i + 1) % n][0] - PATH[i - 1][0]) for i in range(n)]
    return [((heading[(i + 5) % n] - heading[i - 5] + math.pi) % (2 * math.pi) - math.pi) / (10 * LAP / n) for i in range(n)]


BENDS = bends()

def add(s=""):
    L.append(s)

add("(LAP RACE in 3D: four cars drive the lap_chase track, three laps. Drawn by a web page with WebGL2.)")
add("(Build it with:   zoomy --wasm-html lap_race_3d.zmy   and open the .html file. Play it: click Run, then W or up arrow faster, S or down arrow slower, A or left arrow steers left, D or right arrow steers right.)")
add("(You drive the red car. The other three are driven by the program.)")
add("")
add("make path_part a global number")
add("make path_whole a global number")
add("make path_spot a global number")
add(f"Create an array named path_x with {SAMPLES + 1} slots")
add(f"Create an array named path_z with {SAMPLES + 1} slots")
add("")
for axis in ("x", "z"):
    add(f"define track_{axis} with angle:")
    add(f"    set path_spot to angle / 6.28318531 * {SAMPLES}")
    add("    set path_whole to floor of path_spot")
    add("    set path_part to path_spot - path_whole")
    add(f"    set path_whole to path_whole mod {SAMPLES}")
    add(f"    give back (item path_whole of path_{axis}) + (((item (path_whole + 1) of path_{axis}) - (item path_whole of path_{axis})) * path_part)")
    add("")
add("define track_height with angle:")
add("    give back 0")
add("")
add("start the graphics with width 640 and height 400")
add("")
decls = ["car_at", "angle_a", "angle_b", "ax", "az", "ay", "bx", "bz", "by", "dx", "dz", "piece_length",
         "side_x", "side_z", "tx_a", "tz_a", "len_a", "tx_b", "tz_b", "len_b", "side_xa", "side_za", "side_xb", "side_zb", "ta", "tb", "vx", "vy", "vz", "vu", "vv", "vx_sign", "sign_u", "sign_v",
         "box_x", "box_y", "box_z", "half_x", "half_y", "half_z", "part_at", "face_x", "face_y", "face_z",
         "face_normal", "pixel_at", "row", "column", "red_v", "green_v", "blue_v", "frame", "hud_timer", "eye_x", "eye_y", "eye_z",
         "look_x", "look_y", "look_z", "dirx", "diry", "dirz", "dir_length", "f_x", "f_y", "f_z", "right_length",
         "s_x", "s_y", "s_z", "u_x", "u_z", "u_y", "dot_total", "forward_length", "fx", "fy", "fz", "cx", "cy", "cz",
         "car_angle", "ahead_angle", "dxx", "dzz", "hyp", "cos_yaw", "sin_yaw", "lap_now", "place_now", "row_index",
         "inner", "column_index", "k", "speed_kmh", "time_left", "chosen", "menu_count", "x_now", "y_now", "z_now", "key_now", "esc_state", "command", "key_count", "player_speed", "player_offset", "tangent_x", "tangent_z", "tangent_len", "player_top", "rival_1", "rival_2", "rival_3", "gas_hold", "brake_hold", "steer_hold", "steer_way", "bend_now", "push", "limit", "sharp", "along", "side", "gap", "lane_1", "lane_2", "lane_3", "finish_place"]
for n in decls:
    add(f"make {n} a global number")
add("")
add("Create an array named car_model with 16 slots")
add("Create an array named ground with 48 slots")
add("Create an array named grass_picture with 256 slots")
add("Create an array named road_model with 16 slots")
add("Create an array named view_matrix with 16 slots")
add("Create an array named proj_matrix with 16 slots")
add("Create an array named vp_matrix with 16 slots")
add("Create an array named car_advance with 4 slots")
add("Create an array named top_speed with 5 slots")
add("Create an array named car_accel with 5 slots")
add("Create an array named car_torque with 5 slots")
add("Create an array named car_grip with 5 slots")
add("Create an array named car_weight with 5 slots")
add("Create an array named car_grass with 5 slots")
add(f"Create an array named path_bend with {SAMPLES} slots")
add("Create an array named car_speed with 5 slots")
for i, _ in enumerate(CARS):
    add(f"Create an array named paint_{i} with 256 slots")
add("")
add("(Grass texture: green, for the ground.)")
add("for pixel from 0 to 63:")
add("    set item (pixel * 4) of grass_picture to 40")
add("    set item (pixel * 4 + 1) of grass_picture to 130")
add("    set item (pixel * 4 + 2) of grass_picture to 50")
add("    set item (pixel * 4 + 3) of grass_picture to 255")
add("")
add("(Car paint: the left half is the car's colour, the right half is black: the body uses the left, the wheels the right.)")
for i, (name, (r, g, b), _) in enumerate(CARS):
    add(f"for row from 0 to 7:")
    add(f"    for column from 0 to 7:")
    add(f"        set pixel_at to row * 8 + column")
    add(f"        if column is less than 4:")
    add(f"            set item (pixel_at * 4) of paint_{i} to {r}")
    add(f"            set item (pixel_at * 4 + 1) of paint_{i} to {g}")
    add(f"            set item (pixel_at * 4 + 2) of paint_{i} to {b}")
    add(f"        otherwise:")
    add(f"            set item (pixel_at * 4) of paint_{i} to 20")
    add(f"            set item (pixel_at * 4 + 1) of paint_{i} to 20")
    add(f"            set item (pixel_at * 4 + 2) of paint_{i} to 20")
    add(f"        set item (pixel_at * 4 + 3) of paint_{i} to 255")
add("")
add("(The middle of the road, from the start line round to it again.)")
for k in range(SAMPLES + 1):
    add(f"set item {k} of path_x to {PATH[k % SAMPLES][0]:.4f}")
    add(f"set item {k} of path_z to {PATH[k % SAMPLES][1]:.4f}")
for k in range(SAMPLES):
    add(f"set item {k} of path_bend to {BENDS[k]:.5f}")
add("")
add("(The ground: a big green square under the whole track, six vertices.)")
low_x, high_x = min(p[0] for p in PATH) - 300, max(p[0] for p in PATH) + 300
low_z, high_z = min(p[1] for p in PATH) - 300, max(p[1] for p in PATH) + 300
GROUND = [(low_x, low_z, 0, 0), (high_x, low_z, 1, 0), (high_x, high_z, 1, 1), (low_x, low_z, 0, 0), (high_x, high_z, 1, 1), (low_x, high_z, 0, 1)]
for vertex, (x, z, u, v) in enumerate(GROUND):
    base = vertex * 8
    add(f"set item {base} of ground to {x}")
    add(f"set item {base + 1} of ground to -0.14")
    add(f"set item {base + 2} of ground to {z}")
    add(f"set item {base + 3} of ground to 0")
    add(f"set item {base + 4} of ground to 1")
    add(f"set item {base + 5} of ground to 0")
    add(f"set item {base + 6} of ground to {u}")
    add(f"set item {base + 7} of ground to {v}")
add("")
add("(The car: the F1 model in F1.obj next to this program. Its nose points along X in the file, so it is turned to point along Z, and it is scaled to 0.6.)")
add('import the mesh "F1.obj" as mesh 2 scaled by 0.6 and nose along X')
add('import the mesh "car_fenyr.obj" as mesh 4 scaled by 0.72 and nose along Z')
add('import the mesh "car_police.obj" as mesh 5 scaled by 0.61 and nose along Z')
add('import the mesh "car_jeep.obj" as mesh 6 scaled by 0.78 and nose along Z')
add('import the picture "car_palette.png" as texture 7')
add('import the mesh "track_roads.obj" as mesh 1')
add('import the mesh "track_props.obj" as mesh 7')
add('import the picture "Road1_B.png" as texture 12')
add('import the picture "roads_UV.png" as texture 11')
for i in range(4):
    add(f"send the array paint_{i} to the graphics as texture {2 + i} with width 8 and height 8")
add("send the array grass_picture to the graphics as texture 6 with width 8 and height 8")
add("send the array ground to the graphics as mesh 3 with 6 vertices")
add("")
add("(The projection: 60 degrees, square, from 0.5 to 400 away.)")
add("set item 0 of proj_matrix to 1.732")
add("set item 5 of proj_matrix to 1.732")
add("set item 10 of proj_matrix to -1.0025")
add("set item 11 of proj_matrix to -1")
add("set item 14 of proj_matrix to -1.001")
add("")
add("(Each car starts at the start line.)")
for i, (name, _, speed) in enumerate(CARS):
    add(f"set item {i} of car_advance to 0")
add("")
add("(The menu: press 1 to 4 to choose the car you drive. The F1 racer is the default after fifty seconds.)")
add("set chosen to 0")
add('print "Choose your car for the race:"')
add('print "  1  F1 racer"')
add('print "  2  Fenyr sports car"')
add('print "  3  Police car"')
add('print "  4  Jeep"')
add("for menu_count from 0 to 1000:")
add("    wait 0.05 seconds")
add("    read a key into key_now without waiting")
for key, car in [(49, 1), (50, 2), (51, 3), (52, 4)]:
    add(f"    if key_now is {key}:")
    add(f"        set chosen to {car}")
add("    if chosen is greater than 0:")
add("        stop")
add("if chosen is 0:")
add("    set chosen to 1")
add("")
add("(The four cars: top speed, acceleration, torque, grip, weight, and the speed kept on grass.)")
for idx, (top, acc, tor, grip, weight) in enumerate(CARS_STATS, 1):
    add(f"set item {idx} of top_speed to {top}")
    add(f"set item {idx} of car_accel to {acc}")
    add(f"set item {idx} of car_torque to {tor}")
    add(f"set item {idx} of car_grip to {grip}")
    add(f"set item {idx} of car_weight to {weight}")
    add(f"set item {idx} of car_grass to {GRASS[idx - 1]}")
add("set player_top to item chosen of top_speed")
for car_pick, rivals in [(1, (2, 3, 4)), (2, (1, 3, 4)), (3, (1, 2, 4)), (4, (1, 2, 3))]:
    add(f"if chosen is {car_pick}:")
    for r, v in enumerate(rivals, 1):
        add(f"    set rival_{r} to {v}")
add("set player_speed to 0")
add("set player_offset to -0.6")
add("set esc_state to 0")
add('print "Keys: W or up arrow faster, S or down arrow slower, A or left arrow steers left, D or right arrow steers right."')
add("")
add("for frame from 0 to 14999:")
add("    (the keys pressed since the last frame: arrow keys come as ESC [ A to ESC [ D, letters as themselves)")
add("    for key_count from 0 to 9:")
add("        read a key into key_now without waiting")
add("        if key_now is greater than -1:")
add("            if key_now is 27:")
add("                set esc_state to 1")
add("            otherwise:")
add("                if esc_state is 1 and key_now is 91:")
add("                    set esc_state to 2")
add("                otherwise:")
add("                    set command to 0")
add("                    if esc_state is 2:")
add("                        if key_now is 65:")
add("                            set command to 1")
add("                        if key_now is 66:")
add("                            set command to 2")
add("                        if key_now is 67:")
add("                            set command to 4")
add("                        if key_now is 68:")
add("                            set command to 3")
add("                    otherwise:")
add("                        if key_now is 119 or key_now is 87:")
add("                            set command to 1")
add("                        if key_now is 115 or key_now is 83:")
add("                            set command to 2")
add("                        if key_now is 97 or key_now is 65:")
add("                            set command to 3")
add("                        if key_now is 100 or key_now is 68:")
add("                            set command to 4")
add("                    set esc_state to 0")
add("                    if command is 1:")
add("                        set gas_hold to 6")
add("                    if command is 2:")
add("                        set brake_hold to 6")
add("                    if command is 3:")
add("                        set steer_hold to 4")
add("                        set steer_way to -1")
add("                    if command is 4:")
add("                        set steer_hold to 4")
add("                        set steer_way to 1")
player = f'''    (the pedals: the pull fades as the car nears its top speed)
    if gas_hold is greater than 0:
        subtract 1 from gas_hold
        set player_speed to player_speed + (0.0006 * (item chosen of car_accel) * (item chosen of car_torque) * (1 - (player_speed / player_top)))
    if brake_hold is greater than 0:
        subtract 1 from brake_hold
        set player_speed to player_speed - {BRAKE}
    if player_speed is less than 0:
        set player_speed to 0
    (the wheel, and the bend pushing the car outward: too fast, and no amount of steering holds it)
    set path_whole to floor of (item 0 of car_advance / 6.28318531 * {SAMPLES})
    set bend_now to item (path_whole mod {SAMPLES}) of path_bend
    set push to bend_now * (player_speed * 21.6) * (player_speed * 21.6) * {DRIFT} / (item chosen of car_grip)
    set player_offset to player_offset - push
    if steer_hold is greater than 0:
        subtract 1 from steer_hold
        set limit to player_speed / 0.01
        if limit is greater than 1:
            set limit to 1
        set player_offset to player_offset + (steer_way * {STEER} * limit)
    (the grass slows the car)
    if player_offset is greater than 3.3 or player_offset is less than -3.3:
        if player_speed is greater than player_top * (item chosen of car_grass):
            set player_speed to player_speed * 0.96
    (barriers stand round the outside of the bends; elsewhere there is more grass before the wall)
    set limit to 6.5
    set side to 6.5
    if bend_now is greater than 0.01:
        set limit to 3.9
    if bend_now is less than -0.01:
        set side to 3.9
    if player_offset is less than 0 - limit:
        set player_offset to 0 - limit
        if player_speed is greater than player_top * 0.4:
            set player_speed to player_top * 0.4
    if player_offset is greater than side:
        set player_offset to side
        if player_speed is greater than player_top * 0.4:
            set player_speed to player_top * 0.4
    if item 0 of car_advance is greater than 18.8496:
        set player_speed to 0
    add player_speed * {PACE:.6f} to item 0 of car_advance'''
rivals = []
for i in (1, 2, 3):
    rivals.append(f'''    (rival {i} brakes for the sharpest bend just ahead, as a good driver would)
    set path_whole to floor of (item {i} of car_advance / 6.28318531 * {SAMPLES})
    set sharp to absolute value of (item (path_whole mod {SAMPLES}) of path_bend)
    set limit to absolute value of (item ((path_whole + 20) mod {SAMPLES}) of path_bend)
    if limit is greater than sharp:
        set sharp to limit
    set limit to item rival_{i} of top_speed
    if sharp is greater than 0.005:
        calculate the square root of (({STEER} * (item rival_{i} of car_grip)) / ({DRIFT} * sharp)) and store the result in push
        set push to push / 21.6
        if push is less than limit:
            set limit to push
    set limit to limit * {SKILL[i - 1]}
    if item {i} of car_speed is less than limit:
        set item {i} of car_speed to (item {i} of car_speed) + (0.0006 * (item rival_{i} of car_accel) * (item rival_{i} of car_torque) * (1 - ((item {i} of car_speed) / (item rival_{i} of top_speed))))
    otherwise:
        set item {i} of car_speed to (item {i} of car_speed) - {BRAKE}
    set item {i} of car_advance to (item {i} of car_advance) + ((item {i} of car_speed) * {PACE:.6f})
    set lane_{i} to {LANES[i - 1]} + (0.3 * (sine of (item {i} of car_advance * {3 + i})))
    (cars are solid: the one behind is held back, and both are pushed apart)
    set gap to ((item {i} of car_advance) - (item 0 of car_advance)) mod 6.28318531
    if gap is greater than 3.14159265:
        set gap to gap - 6.28318531
    set along to gap / {AHEAD:.6f}
    set side to player_offset - lane_{i}
    if along is less than 3 and along is greater than -3 and side is less than 1.4 and side is greater than -1.4:
        if along is greater than 1.2:
            set item 0 of car_advance to (item 0 of car_advance) - ((3 - along) * {AHEAD:.6f})
            if player_speed is greater than item {i} of car_speed:
                set player_speed to (item {i} of car_speed) * (1 - (0.12 / (item chosen of car_weight)))
        otherwise:
            if along is less than -1.2:
                set item {i} of car_advance to (item {i} of car_advance) - ((3 + along) * {AHEAD:.6f})
                set item {i} of car_speed to player_speed * 0.9
            otherwise:
                set player_speed to player_speed * (1 - (0.01 / (item chosen of car_weight)))
        if side is less than 0:
            set player_offset to player_offset - (0.12 / (item chosen of car_weight))
        otherwise:
            set player_offset to player_offset + (0.12 / (item chosen of car_weight))''')
for line in (player + "\n" + "\n".join(rivals)).split("\n"):
    add(line)
add("    (the road is matte; the cars are glossy)")
add("    set the material to shininess 0 and glow 0")
add("    clear the graphics to 150 and 200 and 255")
add("    for diagonal from 0 to 3:")
add("        set item (diagonal * 5) of road_model to 1")
add("    draw mesh 3 with texture 6 and model matrix array road_model")
add("    draw mesh 1 with texture 12 and model matrix array road_model")
add("    draw mesh 7 with texture 11 and model matrix array road_model")
add("    set the material to shininess 0.6 and glow 0")
for i, (name, _, _) in enumerate(CARS):
    add(f"    (the {name} car)")
    add(f"    set car_angle to item {i} of car_advance")
    add("    set cx to track_x(car_angle)")
    add("    set cy to track_height(car_angle)")
    add("    set cz to track_z(car_angle)")
    add(f"    set ahead_angle to car_angle + {AHEAD:.6f}")
    add("    set dxx to track_x(ahead_angle) - cx")
    add("    set dzz to track_z(ahead_angle) - cz")
    add("    calculate the square root of ((dxx * dxx) + (dzz * dzz)) and store the result in hyp")
    add("    set cos_yaw to dzz / hyp")
    add("    set sin_yaw to dxx / hyp")
    for line in lateral(["player_offset", "lane_1", "lane_2", "lane_3"][i]):
        add(line)
    add("    set item 0 of car_model to cos_yaw")
    add("    set item 1 of car_model to 0")
    add("    set item 2 of car_model to 0 - sin_yaw")
    add("    set item 3 of car_model to 0")
    add("    set item 4 of car_model to 0")
    add("    set item 5 of car_model to 1")
    add("    set item 6 of car_model to 0")
    add("    set item 7 of car_model to 0")
    add("    set item 8 of car_model to sin_yaw")
    add("    set item 9 of car_model to 0")
    add("    set item 10 of car_model to cos_yaw")
    add("    set item 11 of car_model to 0")
    add("    set item 12 of car_model to cx")
    add("    set item 13 of car_model to cy")
    add("    set item 14 of car_model to cz")
    add("    set item 15 of car_model to 1")
    if i == 0:                                           # the red car is the one you drive: its model is the one you chose
        add("    if chosen is 1:")
        add("        draw mesh 2 with texture 2 and model matrix array car_model")
        add("    if chosen is 2:")
        add("        draw mesh 4 with texture 7 and model matrix array car_model")
        add("    if chosen is 3:")
        add("        draw mesh 5 with texture 7 and model matrix array car_model")
        add("    if chosen is 4:")
        add("        draw mesh 6 with texture 7 and model matrix array car_model")
    else:
        add(f"    if rival_{i} is 1:")
        add(f"        draw mesh 2 with texture {2 + i} and model matrix array car_model")
        add(f"    if rival_{i} is 2:")
        add(f"        draw mesh 4 with texture 7 and model matrix array car_model")
        add(f"    if rival_{i} is 3:")
        add(f"        draw mesh 5 with texture 7 and model matrix array car_model")
        add(f"    if rival_{i} is 4:")
        add(f"        draw mesh 6 with texture 7 and model matrix array car_model")
add("")
add("    (the chase camera sits behind the red car and looks ahead of it)")
add("    set car_angle to item 0 of car_advance")
add("    set cx to track_x(car_angle)")
add("    set cy to track_height(car_angle)")
add("    set cz to track_z(car_angle)")
add(f"    set ahead_angle to car_angle + {4 * AHEAD:.6f}")
add("    set fx to track_x(ahead_angle) - cx")
add("    set fy to track_height(ahead_angle) - cy")
add("    set fz to track_z(ahead_angle) - cz")
add("    calculate the square root of ((fx * fx) + (fy * fy) + (fz * fz)) and store the result in forward_length")
add("    set fx to fx / forward_length")
add("    set fy to fy / forward_length")
add("    set fz to fz / forward_length")
for line in lateral("player_offset"):
    add(line)
add("    set eye_x to cx - (fx * 9)")
add("    set eye_y to (cy - (fy * 9)) + 4")
add("    set eye_z to cz - (fz * 9)")
add("    set look_x to cx + (fx * 6)")
add("    set look_y to cy + 1")
add("    set look_z to cz + (fz * 6)")
add("    set dirx to look_x - eye_x")
add("    set diry to look_y - eye_y")
add("    set dirz to look_z - eye_z")
add("    calculate the square root of ((dirx * dirx) + (diry * diry) + (dirz * dirz)) and store the result in dir_length")
add("    set f_x to dirx / dir_length")
add("    set f_y to diry / dir_length")
add("    set f_z to dirz / dir_length")
add("    calculate the square root of ((f_z * f_z) + (f_x * f_x)) and store the result in right_length")
add("    set s_x to (0 - f_z) / right_length")
add("    set s_y to 0")
add("    set s_z to f_x / right_length")
add("    set u_x to (s_y * f_z) - (s_z * f_y)")
add("    set u_y to (s_z * f_x) - (s_x * f_z)")
add("    set u_z to (s_x * f_y) - (s_y * f_x)")
add("    set item 0 of view_matrix to s_x")
add("    set item 1 of view_matrix to u_x")
add("    set item 2 of view_matrix to 0 - f_x")
add("    set item 3 of view_matrix to 0")
add("    set item 4 of view_matrix to s_y")
add("    set item 5 of view_matrix to u_y")
add("    set item 6 of view_matrix to 0 - f_y")
add("    set item 7 of view_matrix to 0")
add("    set item 8 of view_matrix to s_z")
add("    set item 9 of view_matrix to u_z")
add("    set item 10 of view_matrix to 0 - f_z")
add("    set item 11 of view_matrix to 0")
add("    set item 12 of view_matrix to 0 - ((s_x * eye_x) + (s_y * eye_y) + (s_z * eye_z))")
add("    set item 13 of view_matrix to 0 - ((u_x * eye_x) + (u_y * eye_y) + (u_z * eye_z))")
add("    set item 14 of view_matrix to (f_x * eye_x) + (f_y * eye_y) + (f_z * eye_z)")
add("    set item 15 of view_matrix to 1")
add("    (view and projection together: vp = proj * view)")
add("    for column_index from 0 to 3:")
add("        for row_index from 0 to 3:")
add("            set dot_total to 0")
add("            for inner from 0 to 3:")
add("                add (item (inner * 4 + row_index) of proj_matrix) * (item (column_index * 4 + inner) of view_matrix) to dot_total")
add("            set item (column_index * 4 + row_index) of vp_matrix to dot_total")
add("    set the light direction to 0.4 and -1 and 0.3")
add("    set the view and projection to the array vp_matrix")
add("")
add("    (the readout, every frame: the red car's lap, place and speed, and the time left, drawn over the picture)")
add("    set lap_now to 1")
add("    if item 0 of car_advance is greater than 6.2831853:")
add("        set lap_now to 2")
add("    if item 0 of car_advance is greater than 12.566371:")
add("        set lap_now to 3")
add("    set place_now to 1")
for i in range(1, 4):
    add(f"    if item {i} of car_advance is greater than item 0 of car_advance:")
    add(f"        add 1 to place_now")
add("    set speed_kmh to player_speed * 50 * 30 * 3.6")
add("    set time_left to (14999 - frame) / 50")
add("    show the number time_left in the top left corner")
add("    show the number place_now in the top right corner")
add("    show the number lap_now in the bottom left corner")
add("    show the number speed_kmh in the bottom right corner")
add("    add 1 to hud_timer")
add("    if hud_timer is greater than 49:")
add("        set hud_timer to 0")
add("        print \"frame \", frame, \"  red: lap \", lap_now, \" of 3, place \", place_now, \"  speed \", speed_kmh, \" km/h\"")
add("")
add("    (the race ends when the red car has three laps, or after five minutes: 15000 frames of 0.02 seconds)")
add("    if item 0 of car_advance is greater than 18.8496:")
add("        set finish_place to place_now")
add("        stop")
add("    if frame is greater than 14998:")
add("        stop")
add("    (the road and the cars are drawn in the same frame: the page shows it when the frame is ready)")
add("    update the graphics frame")
add("    wait 0.02 seconds")
add("")
add("if item 0 of car_advance is greater than 18.8496:")
add("    print \"race over: you finished three laps\"")
add("    print \"your place: \", finish_place")
add("otherwise:")
add("    print \"race over: five minutes are up\"")
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "lap_race_3d.zmy"), "w").write("\n".join(L) + "\n")
print("lines", len(L))
