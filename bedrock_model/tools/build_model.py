"""Generates bellhollow.geo.json (Bedrock entity geometry, box UV) + texture + preview.
Original tall skeletal horror creature with a rusted bell for a head.
Units: 16 px = 1 block. Front of the model = -Z (north), as in vanilla Bedrock."""
import json, math, random, sys, os
from PIL import Image, ImageDraw

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
TEX_W, TEX_H = 128, 128
ID = "geometry.bellhollow"

bones = []          # list of dicts in Bedrock format
cube_meta = []      # (bone_name, cube_dict, material)

def bone(name, parent, pivot, rotation=None):
    b = {"name": name, "pivot": pivot}
    if parent: b["parent"] = parent
    if rotation: b["rotation"] = rotation
    b["cubes"] = []
    bones.append(b); return name

def cube(bname, origin, size, mat, inflate=0, rotation=None, pivot=None, mirror=False):
    c = {"origin": origin, "size": size}
    if inflate: c["inflate"] = inflate
    if rotation: c["rotation"] = rotation; c["pivot"] = pivot
    if mirror: c["mirror"] = True
    b = next(b for b in bones if b["name"] == bname)
    b["cubes"].append(c); cube_meta.append((bname, c, mat))

# ---------------- skeleton ----------------
HIP_Y, KNEE_Y = 72, 37
bone("root", None, [0, 0, 0])
bone("waist", "root", [0, HIP_Y, 0])
# pelvis
cube("waist", [-4, 70, -2], [8, 6, 4], "flesh")
cube("waist", [-5, 70, -1], [2, 3, 3], "bone")
cube("waist", [3, 70, -1], [2, 3, 3], "bone")
# exposed lumbar spine + shrunken belly
bone("body", "waist", [0, 76, 0], [6, 0, 0])
for i in range(5):
    cube("body", [-1, 76 + i * 2, 0], [2, 2, 2], "bone", inflate=0.25)
cube("body", [-2, 78, -2], [4, 7, 2], "flesh_dark")
# ribcage
bone("chest", "body", [0, 86, 0], [12, 0, 0])
cube("chest", [-4, 86, -1], [8, 20, 4], "flesh_dark")   # core
cube("chest", [-1, 86, 2], [2, 20, 2], "bone")          # spine back
for i, w in enumerate([8, 10, 11, 12, 12, 11, 10]):       # rib rings
    y = 88 + i * 2.5
    cube("chest", [-w / 2, y, -3], [w, 1, 6], "bone", inflate=0.1)
cube("chest", [-1, 90, -3.5], [2, 12, 1], "bone")         # sternum
cube("chest", [-8, 103, -2], [16, 3, 4], "flesh")         # shoulder girdle
cube("chest", [-7, 101, -2.5], [3, 3, 5], "bone")         # clavicle knobs
cube("chest", [4, 101, -2.5], [3, 3, 5], "bone")
# neck: two segments, hunched forward
bone("neck", "chest", [0, 106, 0], [14, 0, 0])
for i in range(5):
    cube("neck", [-1, 106 + i * 2, -1], [2, 2, 2], "bone", inflate=0.3)
cube("neck", [-0.5, 106, -0.5], [1, 10, 1], "flesh", inflate=0.4)
bone("neck2", "neck", [0, 116, 0], [10, 0, 0])
for i in range(6):
    cube("neck2", [-1, 116 + i * 2, -1], [2, 2, 2], "bone", inflate=0.2)
cube("neck2", [-0.5, 116, -0.5], [1, 12, 1], "flesh", inflate=0.3)
# head: rusted bell hanging from a yoke
bone("head", "neck2", [0, 128, 0], [-34, 0, 6])
cube("head", [-4, 128, -1], [8, 2, 2], "iron")            # yoke beam
cube("head", [-1, 130, -1], [2, 2, 2], "iron")            # crown loop
cube("head", [-2, 124, -2], [4, 4, 4], "bell")            # shoulder of bell
cube("head", [-3, 119, -3], [6, 5, 6], "bell")            # waist
cube("head", [-4, 115, -4], [8, 4, 8], "bell")            # sound bow
cube("head", [-5, 114, -5], [10, 1, 10], "bell_rim")      # lip
bone("clapper", "head", [0, 124, 0], [4, 0, -6])
cube("clapper", [-0.5, 114, -0.5], [1, 10, 1], "iron")
cube("clapper", [-1.5, 111, -1.5], [3, 3, 3], "iron")     # clapper ball (hangs out)

# arms (reach below the knees)
def arm(side):
    s = 1 if side == "left" else -1
    sx = 8 * s
    up = bone(f"{side}Arm", "chest", [sx, 104, 0], [-4, 0, 11 * s])
    cube(up, [sx - 1.5 if s > 0 else sx - 1.5, 102, -1.5], [3, 4, 3], "bone")   # shoulder joint
    cube(up, [sx - 1, 74, -1], [2, 29, 2], "flesh")
    cube(up, [sx - 0.5, 76, 0.5], [1, 24, 1], "flesh_dark", inflate=0.2)      # tendon
    lo = bone(f"{side}Forearm", up, [sx, 74, 0], [-12, 0, 0])
    cube(lo, [sx - 1.5, 72, -1.5], [3, 3, 3], "bone")                          # elbow
    cube(lo, [sx - 1, 44, -1], [2, 29, 2], "flesh")
    cube(lo, [sx - 1.5, 42, -1], [3, 3, 2], "bone")                            # wrist
    h = bone(f"{side}Hand", lo, [sx, 43, 0], [-6, 0, 0])
    cube(h, [sx - 1.5, 37, -1.5], [3, 6, 2], "flesh")
    # 4 long fingers + thumb, slightly curled, with claws
    for j, fx in enumerate([-1.5, -0.5, 0.5, 1.5]):
        f = bone(f"{side}Finger{j}", h, [sx + fx, 37, -1], [-10 - j * 2, 0, (fx) * 4 * s])
        cube(f, [sx + fx - 0.5, 27, -1.5], [1, 10, 1], "flesh")
        cube(f, [sx + fx - 0.5, 23, -1.5], [1, 4, 1], "claw", inflate=-0.1)
    t = bone(f"{side}Thumb", h, [sx - 1.5 * s, 40, -1.5], [-25, 0, -15 * s])
    cube(t, [sx - 1.5 * s - 0.5, 32, -2], [1, 8, 1], "flesh")
    cube(t, [sx - 1.5 * s - 0.5, 29, -2], [1, 3, 1], "claw", inflate=-0.1)
arm("left"); arm("right")

def leg(side):
    s = 1 if side == "left" else -1
    lx = 3 * s
    th = bone(f"{side}Leg", "root", [lx, HIP_Y, 0], [-3, 0, 2 * s])
    cube(th, [lx - 1.5, 68, -1.5], [3, 4, 3], "bone")                          # hip joint
    cube(th, [lx - 1.5, 38, -1.5], [3, 31, 3], "flesh")
    cube(th, [lx - 1, 42, 1], [2, 24, 1], "flesh_dark")                        # hamstring
    sh = bone(f"{side}Shin", th, [lx, KNEE_Y + 1, 0], [6, 0, 0])
    cube(sh, [lx - 2, 35, -2], [4, 4, 4], "bone")                              # knee
    cube(sh, [lx - 1, 3, -1], [2, 33, 2], "flesh")
    cube(sh, [lx - 1.5, 2, -1.5], [3, 3, 3], "bone")                           # ankle
    ft = bone(f"{side}Foot", sh, [lx, 2, 0], [-3, 0, 0])
    cube(ft, [lx - 1.5, 0, -4], [3, 2, 6], "flesh")
    for j, tx in enumerate([-1, 0, 1]):
        cube(ft, [lx + tx - 0.5, 0, -7], [1, 1, 3], "claw")
leg("left"); leg("right")

# ---------------- box-UV packing ----------------
def uvsize(sz):
    w, h, d = [math.ceil(v - 1e-6) for v in sz]
    return 2 * d + 2 * w, d + h
items = sorted(range(len(cube_meta)), key=lambda i: -uvsize(cube_meta[i][1]["size"])[1])
x = y = shelf = 0
for i in items:
    c = cube_meta[i][1]; uw, uh = uvsize(c["size"])
    if x + uw > TEX_W: x, y, shelf = 0, y + shelf, 0
    c["uv"] = [x, y]; x += uw; shelf = max(shelf, uh)
assert y + shelf <= TEX_H, f"texture overflow {y+shelf}"

for b in bones:
    if not b["cubes"]: del b["cubes"]
geo = {"format_version": "1.12.0", "minecraft:geometry": [{
    "description": {"identifier": ID, "texture_width": TEX_W, "texture_height": TEX_H,
                    "visible_bounds_width": 6, "visible_bounds_height": 10,
                    "visible_bounds_offset": [0, 4, 0]},
    "bones": bones}]}
with open(os.path.join(OUT, "bellhollow.geo.json"), "w") as f:
    json.dump(geo, f, indent=1)

# ---------------- procedural texture ----------------
PAL = {"flesh": (150, 104, 80), "flesh_dark": (92, 58, 46), "bone": (196, 172, 140),
       "claw": (40, 30, 26), "bell": (110, 78, 46), "bell_rim": (70, 52, 36), "iron": (58, 50, 46)}
random.seed(7)
img = Image.new("RGBA", (TEX_W, TEX_H), (0, 0, 0, 0)); px = img.load()
for bname, c, mat in cube_meta:
    u, v = c["uv"]; uw, uh = uvsize(c["size"]); base = PAL[mat]
    w, h, d = [math.ceil(s - 1e-6) for s in c["size"]]
    for yy in range(uh):
        for xx in range(uw):
            if yy < d and not (d <= xx < d + 2 * w): continue  # unused corners
            n = random.randint(-14, 14)
            r, g, b = base
            if mat.startswith("flesh") and (xx + bname.__len__()) % 3 == 0: n -= 10   # sinew streaks
            if mat.startswith("bell") and random.random() < 0.18:                   # rust / verdigris
                r, g, b = random.choice([(140, 70, 30), (74, 96, 78), (60, 40, 28)])
            if mat == "bone" and random.random() < 0.1: n -= 30
            if yy >= d and yy - d > (uh - d) * 0.75 and mat.startswith("flesh"): n -= 12  # dirt at bottom
            px[u + xx, v + yy] = tuple(max(0, min(255, k + n)) for k in (r, g, b)) + (255,)
img.save(os.path.join(OUT, "bellhollow.png"))
print("cubes:", len(cube_meta), "bones:", len(bones), "uv used to y=", y + shelf)
