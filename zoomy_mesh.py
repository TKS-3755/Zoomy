"""Mesh files for the graphics. `import the mesh "car.obj" as mesh 2` reads car.obj from the folder of the program
and puts it in the web page as mesh 2. A Wavefront OBJ file becomes triangles of 8 numbers a vertex (position,
normal, texture coordinates), stored as 32-bit floats. Faces with more than three corners are fanned into triangles;
a corner without a normal gets its face's normal; a corner without texture coordinates gets 0, 0."""
import base64, os, re, struct

IMPORT = re.compile(r'^\s*import\s+the\s+mesh\s+"([^"]+)"\s+as\s+mesh\s+(\d+)(.*)$')
PICTURE = re.compile(r'^\s*import\s+the\s+picture\s+"([^"]+)"\s+as\s+texture\s+(\d+)\s*$')
TURNS = ("Z", "-Z", "X", "-X")


def turn(v, nose):
    """turns a point (or a normal) so that the nose of the model, which points along `nose` in the file, points along +Z"""
    x, y, z = v
    if nose == "Z":
        return (x, y, z)
    if nose == "-Z":
        return (-x, y, -z)
    if nose == "X":
        return (-z, y, x)
    return (z, y, -x)                                   # nose along -X


def read_obj(path, scale=1.0, nose="Z"):
    """-> (number of vertices, the bytes of the float32 vertices). Raises ValueError with the line that is wrong.
    The model is scaled by `scale`, then turned so its nose points along +Z (see turn)."""
    pos, nrm, uvs, tris = [], [], [], []
    with open(path, encoding="utf-8", errors="replace") as f:
        for n, raw in enumerate(f, 1):
            parts = raw.split("#")[0].split()
            if not parts:
                continue
            try:
                if parts[0] == "v":
                    pos.append(tuple(float(x) for x in parts[1:4]))
                elif parts[0] == "vn":
                    nrm.append(tuple(float(x) for x in parts[1:4]))
                elif parts[0] == "vt":
                    uvs.append(tuple(float(x) for x in parts[1:3]))
                elif parts[0] == "f":
                    corners = []
                    for ref in parts[1:]:
                        bits = ref.split("/")
                        vi = int(bits[0])
                        vi = vi - 1 if vi > 0 else len(pos) + vi
                        ti = int(bits[1]) if len(bits) > 1 and bits[1] else None
                        ni = int(bits[2]) if len(bits) > 2 and bits[2] else None
                        corners.append((vi, ti, ni))
                    for k in range(1, len(corners) - 1):
                        tris.append([corners[0], corners[k], corners[k + 1]])
            except (ValueError, IndexError):
                raise ValueError(f"{os.path.basename(path)} line {n}: cannot read '{raw.strip()}'")
    pos = [tuple(c * scale for c in turn(p, nose)) for p in pos]
    nrm = [turn(q, nose) for q in nrm]
    floats = []
    for tri in tris:
        try:
            a, b, c = (pos[v[0]] for v in tri)
        except IndexError:
            raise ValueError(f"{os.path.basename(path)}: a face uses a vertex that is not in the file")
        u = [b[i] - a[i] for i in range(3)]
        w = [c[i] - a[i] for i in range(3)]
        face = [u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0]]
        length = sum(x * x for x in face) ** 0.5 or 1.0
        face = [x / length for x in face]
        for vi, ti, ni in tri:
            p = pos[vi]
            q = nrm[ni - 1] if ni is not None and 0 < ni <= len(nrm) else tuple(face)
            t = uvs[ti - 1] if ti is not None and 0 < ti <= len(uvs) else (0.0, 0.0)
            floats.extend([p[0], p[1], p[2], q[0], q[1], q[2], t[0], 1.0 - t[1]])   # OBJ counts v from the bottom of the picture
    return len(floats) // 8, struct.pack("<%df" % len(floats), *floats)


def options(tail, name):
    """the options after 'as mesh N': 'scaled by S' and 'nose along X' (or -X, Z, -Z), in any order, 'and' optional"""
    scale, nose = 1.0, "Z"
    words = re.findall(r"[A-Za-z]+|-?[0-9.]+|-", tail)
    i = 0
    while i < len(words):
        w = words[i]
        if w in ("and", ","):
            i += 1
        elif w == "scaled" and words[i + 1:i + 3] and words[i + 1] == "by":
            try:
                scale = float(words[i + 2])
            except (IndexError, ValueError):
                raise ValueError(f"{name}: 'scaled by' needs a number")
            i += 3
        elif w == "nose" and words[i + 1:i + 3] in (["along", "X"], ["along", "Z"]):
            nose = words[i + 2]
            i += 3
        elif w == "nose" and words[i + 1:i + 2] == ["along"] and words[i + 2:i + 4] in (["-", "X"], ["-", "Z"]):
            nose = "-" + words[i + 3]
            i += 4
        else:
            raise ValueError(f"{name}: I did not understand '{' '.join(words[i:i + 3])}' (options are: scaled by S, nose along X)")
    return scale, nose


def assets_in(src_text, directory):
    """the meshes a program imports: [(mesh number, base64 of the float32 vertices, vertex count)]"""
    out = []
    for line in src_text.split("\n"):
        m = IMPORT.match(line)
        if not m:
            continue
        path = os.path.join(directory, m.group(1))
        if not os.path.isfile(path):
            raise ValueError(f"no mesh file '{m.group(1)}' next to the program (looked in {directory})")
        scale, nose = options(m.group(3), m.group(1))
        count, data = read_obj(path, scale, nose)
        out.append((int(m.group(2)), base64.b64encode(data).decode(), count))
    return out


def pictures_in(src_text, directory):
    """the pictures a program imports: [(texture number, width, height, base64 of the RGBA bytes)]"""
    out = []
    for line in src_text.split("\n"):
        m = PICTURE.match(line)
        if not m:
            continue
        path = os.path.join(directory, m.group(1))
        if not os.path.isfile(path):
            raise ValueError(f"no picture file '{m.group(1)}' next to the program (looked in {directory})")
        try:
            from PIL import Image
            im = Image.open(path).convert("RGBA")
        except ImportError:
            raise ValueError("importing a picture needs the Pillow package (pip install pillow)")
        except OSError:
            raise ValueError(f"{m.group(1)} is not a picture this can read")
        out.append((int(m.group(2)), im.width, im.height, base64.b64encode(im.tobytes()).decode()))
    return out
