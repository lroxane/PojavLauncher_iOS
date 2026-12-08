"""Bellhollow v2 — original tall mummified horror creature with a cracked bell head
whose clapper is a hanging skull. Bedrock entity geometry (format 1.12.0, box UV).
Units: 16 px = 1 block. Front of the model = -Z (north).
Usage: python3 build_model.py <outdir>  -> bellhollow.geo.json, bellhollow.png"""
import json, math, random, sys, os
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
TEX_W, TEX_H = 256, 256
ID = "geometry.bellhollow"
bones, cube_meta = [], []

def bone(name, parent, pivot, rotation=None):
    b = {"name": name, "pivot": [round(v, 3) for v in pivot]}
    if parent: b["parent"] = parent
    if rotation: b["rotation"] = rotation
    b["cubes"] = []; bones.append(b); return name

def cube(bn, origin, size, mat, inflate=0, rot=None, piv=None):
    c = {"origin": [round(v, 3) for v in origin], "size": size}
    if inflate: c["inflate"] = inflate
    if rot: c["rotation"] = rot; c["pivot"] = [round(v, 3) for v in piv]
    next(b for b in bones if b["name"] == bn)["cubes"].append(c)
    cube_meta.append((bn, c, mat))

HIP, KNEE = 86, 46
bone("root", None, [0, 0, 0])

# ---------------- pelvis ----------------
bone("waist", "root", [0, HIP, 0])
cube("waist", [-1.5, 84, 0], [3, 6, 3], "bone")                       # sacrum
for s in (1, -1):                                                     # iliac wings
    cube("waist", [-3.5 + s * 3.5 - 1, 85, -2], [4, 5, 1], "bone", 0, [0, -25 * s, 10 * s], [s * 3, 87, 0])
    cube("waist", [s * 2.5 - 1, 82, -1.5], [2, 3, 2], "bone")         # hip socket
cube("waist", [-3, 82, -2], [6, 2, 1], "bone")                        # pubic arch
cube("waist", [-3, 83, -1.5], [6, 5, 3], "skin_dark", -0.3)           # shrunken flesh

# ---------------- spine / abdomen (sunken, almost see-through) ----------------
bone("body", "waist", [0, 90, 1], [8, 0, 0])
for i in range(5):
    y = 90 + i * 2
    cube("body", [-1, y, 0.5], [2, 2, 2], "bone", 0.15)               # lumbar vertebra
    cube("body", [-0.5, y + 0.5, 2.3], [1, 1, 2], "bone")             # spinous process
for s in (1, -1):                                                     # emaciated obliques
    cube("body", [s * 2.2 - 0.5, 89, -0.5], [1, 12, 2], "skin", -0.15, [0, 0, -4 * s], [s * 2, 95, 0])
cube("body", [-2, 92, -1], [4, 6, 1], "skin_dark", -0.2)              # navel membrane
cube("body", [-1.5, 95, -1.6], [3, 1, 1], "skin_dark", -0.3)

# ---------------- ribcage ----------------
bone("chest", "body", [0, 100, 1], [10, 0, 0])
cube("chest", [-4, 101, -1.5], [8, 22, 4], "cavity")                  # dark inner cavity
for i in range(11):
    cube("chest", [-1, 100 + i * 2, 2.2], [2, 2, 2], "bone", 0.1)     # thoracic vertebrae
cube("chest", [-1, 106, -3.6], [2, 13, 1], "bone", -0.1)              # sternum
cube("chest", [-1.5, 118, -3.8], [3, 2, 1], "bone")                   # manubrium
widths = [4.5, 5.5, 6.2, 6.6, 6.8, 6.8, 6.5, 6.0]                    # half-width per rib
for i, hw in enumerate(widths):
    y = 119 - i * 2.4
    for s in (1, -1):
        x0 = s * hw - 0.5
        cube("chest", [x0, y, -3], [1, 1, 6], "bone", 0, [0, 0, -12 * s], [s * hw, y, 0])     # lateral arc
        fl = hw - 1.2                                                                       # costal cartilage
        cube("chest", [min(0.6 * s, s * hw), y - 1.6, -3.4] if s > 0 else [-hw, y - 1.6, -3.4],
             [round(fl, 2), 1, 1], "bone_old", -0.1, [0, 0, 18 * s], [s * hw, y - 1.1, -3])
for s in (1, -1):                                                     # skin flaps stuck to ribs
    cube("chest", [s * 5 - 1.5, 104, -2.5], [3, 7, 5], "skin", -0.6)
cube("chest", [-9, 121, -1.5], [18, 3, 3], "skin")                    # shoulder girdle
for s in (1, -1):
    cube("chest", [s * 4.5 - 2.5, 122.5, -3.2], [5, 1, 1], "bone", 0, [0, 0, -10 * s], [s * 4.5, 123, -3])  # clavicle
    cube("chest", [s * 4 - 2, 112, 2], [4, 9, 1], "bone_old", 0, [0, 15 * s, 0], [s * 4, 116, 2.5])      # scapula
    cube("chest", [s * 8 - 1.5, 119.5, -2], [3, 4, 4], "bone")       # shoulder knob

# ---------------- neck: long, segmented, wrapped in rope ----------------
def neck_seg(name, parent, y0, n, rot):
    bone(name, parent, [0, y0, 0.5], rot)
    for i in range(n):
        cube(name, [-1, y0 + i * 2.2, -0.5], [2, 2, 2], "bone", 0.2)
    cube(name, [-0.5, y0, 0], [1, n * 2.2, 1], "skin_dark", 0.35)
    return y0 + n * 2.2
y = neck_seg("neck", "chest", 124, 6, [5, 0, 0])
y2 = neck_seg("neck2", "neck", y, 6, [5, 0, -3])
for i in range(6):                                                    # rope coil around upper neck
    cube("neck2", [-1.6, y + 1 + i * 1.6, -1.1], [3, 1, 3], "rope", -0.1, [0, i * 35, 8], [0, y + 1.5 + i * 1.6, 0.5])
y3 = y2

# ---------------- head: cracked hanging bell ----------------
bone("head", "neck2", [0, y3, 0.5], [-24, 15, 2])
T = y3
cube("head", [-3, T + 0.5, -0.5], [6, 2, 2], "iron")                  # yoke
cube("head", [-1, T + 2, -0.5], [2, 3, 2], "iron", -0.2)              # crown loop
cube("head", [-2.5, T - 4, -2], [5, 4, 5], "bell")                    # crown
cube("head", [-3.5, T - 9, -3], [7, 5, 7], "bell")                    # waist
cube("head", [-4.5, T - 14, -4], [9, 5, 9], "bell")                   # flare
cube("head", [-5.5, T - 15.5, -5], [11, 2, 11], "bell_rim")           # sound bow / lip
cube("head", [-5.3, T - 11, -4.3], [1, 1, 9.6], "bell_rim", 0.1)      # cast ring
cube("head", [4.3, T - 11, -4.3], [1, 1, 9.6], "bell_rim", 0.1)
cube("head", [-4.5, T - 13.3, -4.2], [9, 4, 1], "crack", 0.05)        # front crack plate
cube("head", [1.5, T - 17.5, -5.2], [3, 3, 1], "bell_rim", 0, [0, 0, 20], [3, T - 15.5, -5])  # broken shard
for i, (dx, dz, L) in enumerate([(-3, -3, 9), (3.5, -2, 7), (-4, 3, 11), (2, 4, 8)]):  # rotted rag strips
    cube("head", [dx - 0.5, T - 15 - L, dz], [1, L, 0], "rag", 0, [6 * (i - 1.5), 0, 4 * (i - 2)], [dx, T - 15, dz])
# skull clapper hanging inside the bell
bone("clapper", "head", [0, T - 4, 0.5], [6, 0, -5])
cube("clapper", [-0.5, T - 14, 0], [1, 10, 1], "rope", 0.05)          # rope it hangs from
cube("clapper", [-2, T - 18.5, -1.5], [4, 4, 4], "skull")             # cranium
cube("clapper", [-1.5, T - 19.5, -1.8], [3, 2, 3], "skull", -0.1)     # face
cube("clapper", [-1.4, T - 18, -1.9], [1, 1, 1], "socket", 0.05)      # eye sockets
cube("clapper", [0.4, T - 18, -1.9], [1, 1, 1], "socket", 0.05)
bone("jaw", "clapper", [0, T - 19.2, 0.8], [25, 0, 0])                # hanging open jaw
cube("jaw", [-1.5, T - 20.6, -1.6], [3, 1, 3], "skull", -0.05)
for i in range(3):
    cube("jaw", [-1.1 + i, T - 19.9, -1.7], [1, 1, 1], "tooth", -0.3)

# ---------------- arms: as long as the body ----------------
def finger(par, sx, s, fx, idx, base_y, segs, spread, curl):
    name = f"{par}_f{idx}"
    y = base_y
    parent = par
    for k, L in enumerate(segs):
        bn = bone(f"{name}_{k}", parent, [sx + fx, y, -1], [curl * (k + 1), 0, spread if k == 0 else 0])
        cube(bn, [sx + fx - 0.5, y - L, -1.5], [1, L, 1], "skin" if k < len(segs) - 1 else "skin_dark", -0.1 if k else 0)
        cube(bn, [sx + fx - 0.5, y - 0.6, -1.5], [1, 1, 1], "bone_old", 0.08)     # knuckle
        parent, y = bn, y - L
    cube(parent, [sx + fx - 0.5, y - 3, -1.6], [1, 3, 1], "claw", -0.15, [-10, 0, 0], [sx + fx, y, -1])

def arm(side):
    s = 1 if side == "left" else -1
    sx = 9 * s
    up = bone(f"{side}Arm", "chest", [sx, 121, 0], [-6, 0, 9 * s])
    cube(up, [sx - 1.5, 81, -1.5], [3, 41, 3], "skin", -0.4)                 # humerus + dried muscle
    cube(up, [sx - 1, 102, -2], [2, 14, 1], "skin_dark", -0.1)               # biceps strand
    cube(up, [sx - 0.5 + 0.8 * s, 88, 0.6], [1, 28, 1], "tendon", 0.05)     # triceps tendon
    cube(up, [sx - 2, 80, -2], [4, 4, 4], "bone", -0.3)                      # elbow knob
    cube(up, [sx + 1.1 * s - 0.5, 92, -1.6], [1, 8, 3], "skin", -0.2, [0, 0, 10 * s], [sx + s, 100, 0])  # torn skin flap
    lo = bone(f"{side}Forearm", up, [sx, 82, 0], [-14, 0, -3 * s])
    cube(lo, [sx - 1.6, 46, -1], [1, 36, 2], "bone_old", -0.1)               # radius
    cube(lo, [sx + 0.6, 46, -1], [1, 36, 2], "bone_old", -0.1)               # ulna
    cube(lo, [sx - 1.5, 52, -1.5], [3, 28, 3], "skin_dark", -0.7)            # shrivelled skin between
    cube(lo, [sx - 1.5, 44, -1.5], [3, 3, 3], "bone", -0.1)                  # wrist
    h = bone(f"{side}Hand", lo, [sx, 45, 0], [-8, 0, 0])
    cube(h, [sx - 2, 39, -1.5], [4, 6, 2], "skin", -0.2)                     # palm (bony)
    for j, fx in enumerate([-1.6, -0.55, 0.55, 1.6]):
        finger(h, sx, s, fx, j, 39.5, [6, 5, 4] if j in (1, 2) else [5, 4, 3.5], (fx * 3) * s, -9 - j)
    th = bone(f"{side}Thumb", h, [sx - 2 * s, 42, -1.5], [-30, 0, -20 * s])
    cube(th, [sx - 2 * s - 0.5, 36, -2], [1, 6, 1], "skin", -0.1)
    cube(th, [sx - 2 * s - 0.5, 33, -2], [1, 3, 1], "claw", -0.15)
arm("left"); arm("right")

# ---------------- legs ----------------
def leg(side):
    s = 1 if side == "left" else -1
    lx = 2.7 * s
    th = bone(f"{side}Leg", "root", [lx, HIP - 3, 0], [-4, 0, 2 * s])
    cube(th, [lx - 1.5, KNEE, -1.5], [3, 38, 3], "skin", -0.3)               # femur + mummified muscle
    cube(th, [lx - 1, KNEE + 6, 0.9], [2, 26, 1], "skin_dark", -0.1)         # hamstring
    cube(th, [lx - 0.5 - 0.9 * s, KNEE + 4, -1.8], [1, 28, 1], "tendon")     # sartorius strand
    sh = bone(f"{side}Shin", th, [lx, KNEE + 1, 0], [9, 0, 0])
    cube(sh, [lx - 2, KNEE - 2, -2.2], [4, 4, 4], "bone", -0.2)              # knee
    cube(sh, [lx - 1.5, KNEE - 1.5, -2.6], [3, 2, 1], "bone_old")            # kneecap
    cube(sh, [lx - 1, 5, -1.2], [2, 40, 2], "bone_old", -0.15)               # tibia
    cube(sh, [lx + 0.7 * s - 0.5, 8, 0.2], [1, 34, 1], "bone_old")           # fibula
    cube(sh, [lx - 1.5, 14, -0.8], [3, 22, 3], "skin_dark", -0.75)           # calf remnants
    cube(sh, [lx - 1.5, 3, -1.5], [3, 3, 3], "bone", -0.1)                   # ankle
    ft = bone(f"{side}Foot", sh, [lx, 3, 0], [-5, 0, 0])
    cube(ft, [lx - 1.5, 0, -4], [3, 2, 6], "skin")
    cube(ft, [lx - 0.5, 0, 1.6], [1, 2, 2], "bone")                          # heel bone
    for j, tx in enumerate([-1.2, 0, 1.2]):
        tb = bone(f"{side}Toe{j}", ft, [lx + tx, 1, -4], [-6, (tx * 8) * s, 0])
        cube(tb, [lx + tx - 0.5, 0, -8], [1, 1, 4], "skin_dark", -0.05)
        cube(tb, [lx + tx - 0.5, -0.2, -10], [1, 1, 2], "claw", -0.15, [20, 0, 0], [lx + tx, 0.5, -8])
leg("left"); leg("right")

# ---------------- box-UV packing ----------------
def dims(sz): return [math.ceil(v - 1e-6) for v in sz]
def uvsize(sz):
    w, h, d = dims(sz); return 2 * d + 2 * w, d + h
order = sorted(range(len(cube_meta)), key=lambda i: -uvsize(cube_meta[i][1]["size"])[1])
x = y = shelf = 0
for i in order:
    c = cube_meta[i][1]; uw, uh = uvsize(c["size"])
    if x + uw > TEX_W: x, y, shelf = 0, y + shelf, 0
    c["uv"] = [x, y]; x += uw; shelf = max(shelf, uh)
assert y + shelf <= TEX_H, f"texture overflow {y + shelf}"
for b in bones:
    if not b["cubes"]: del b["cubes"]
geo = {"format_version": "1.12.0", "minecraft:geometry": [{
    "description": {"identifier": ID, "texture_width": TEX_W, "texture_height": TEX_H,
                    "visible_bounds_width": 7, "visible_bounds_height": 12,
                    "visible_bounds_offset": [0, 5, 0]},
    "bones": bones}]}
json.dump(geo, open(os.path.join(OUT, "bellhollow.geo.json"), "w"), indent=1)

# ---------------- procedural texture ----------------
PAL = {"skin": (122, 84, 66), "skin_dark": (78, 50, 42), "tendon": (140, 96, 80), "cavity": (22, 14, 12),
       "bone": (178, 158, 128), "bone_old": (146, 124, 98), "claw": (30, 22, 20), "bell": (96, 68, 42),
       "bell_rim": (62, 46, 32), "crack": (34, 24, 18), "iron": (52, 44, 40), "rope": (96, 82, 58),
       "rag": (58, 50, 44), "skull": (190, 176, 150), "socket": (10, 6, 6), "tooth": (200, 190, 160)}
rnd = random.Random(13)
img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0)); px = img.load()
def put(x, y, c, a=255): px[x, y] = tuple(max(0, min(255, int(k))) for k in c) + (a,)
for bn, c, mat in cube_meta:
    u, v = c["uv"]; w, h, d = dims(c["size"]); base = PAL[mat]
    faces = [(u + d, v, w, d, "top"), (u + d + w, v, w, d, "bot"), (u, v + d, d, h, "side"),
             (u + d, v + d, w, h, "front"), (u + d + w, v + d, d, h, "side"), (u + 2 * d + w, v + d, w, h, "back")]
    for fx, fy, fw, fh, kind in faces:
        streak = [rnd.uniform(-1, 1) for _ in range(max(fw, 1))]
        for yy in range(fh):
            for xx in range(fw):
                t = yy / max(fh - 1, 1)
                r, g, b = base; n = rnd.gauss(0, 9)
                edge = min(xx, fw - 1 - xx, yy, fh - 1 - yy)
                if edge == 0 and min(fw, fh) > 2: n -= 18                       # fake AO at seams
                if mat.startswith("skin") or mat == "tendon":
                    n += streak[xx] * 14 - t * 18                               # dried vertical fibres, darker below
                    if rnd.random() < 0.05: r, g, b = (58, 30, 28)              # rot spots
                    if rnd.random() < 0.025: r, g, b = (150, 70, 52)            # raw flesh showing
                    if kind == "back": n -= 10
                elif mat in ("bell", "bell_rim"):
                    q = rnd.random()
                    if q < 0.16: r, g, b = (132, 62, 26)                        # rust
                    elif q < 0.24: r, g, b = (66, 92, 76)                       # verdigris
                    elif q < 0.28: r, g, b = (150, 120, 70)                     # worn bronze highlight
                    n -= t * 20                                                 # rust runs darker downwards
                elif mat in ("bone", "bone_old", "skull", "tooth"):
                    if rnd.random() < 0.12: n -= 35                             # pits
                    n -= t * 15
                    if rnd.random() < 0.04: r, g, b = (110, 60, 40)            # dried blood
                elif mat == "rag":
                    if rnd.random() < 0.25: put(fx + xx, fy + yy, base, 0); continue   # holes (alpha)
                put(fx + xx, fy + yy, (r + n, g + n, b + n))
        if mat == "crack" and kind == "front":                                  # jagged crack line
            cx = fx + fw // 2
            for yy in range(fh):
                cx = max(fx, min(fx + fw - 1, cx + rnd.choice((-1, 0, 1))))
                put(cx, fy + yy, (8, 4, 4))
img.save(os.path.join(OUT, "bellhollow.png"))
print("cubes:", len(cube_meta), "bones:", len(bones), "uv rows used:", y + shelf)
