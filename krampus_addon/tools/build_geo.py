"""KRAMPUS — original Christmas horror creature for Minecraft Bedrock.
Builds geometry (format 1.12.0, box UV, UV space 256x256) and a procedurally painted
HD texture (4x = 1024x1024).   usage: python3 tools/build_geo.py <outdir>"""
import json, math, random, sys, os
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
UV_W, UV_H = 512, 256
SCALE = 4
ID = "geometry.krampus"
bones, cubes = [], []
rnd = random.Random(1225)

# ---------------------------------------------------------------- helpers
XF = {"c": None, "k": 1.0}          # optional uniform scale about a point (used for the big head)
def _x(p):
    if XF["c"] is None: return list(p)
    return [XF["c"][i] + (p[i] - XF["c"][i]) * XF["k"] for i in range(3)]
def bone(name, parent, pivot, rotation=None):
    assert not any(b["name"] == name for b in bones), name
    pivot = _x(pivot)
    b = {"name": name, "pivot": [round(float(v), 3) for v in pivot]}
    if parent: b["parent"] = parent
    if rotation and any(rotation): b["rotation"] = [round(v, 2) for v in rotation]
    b["cubes"] = []; bones.append(b); return name

def box(bn, origin, size, mat, inflate=0.0, rot=None, piv=None):
    """fractional sizes are rounded up and compensated with negative inflate (box UV stays on whole texels)"""
    if XF["c"] is not None:
        origin = _x(origin); size = [v * XF["k"] for v in size]; inflate *= XF["k"]
        if piv is not None: piv = _x(piv)
    isz = [max(0, math.ceil(s - 1e-6)) for s in size]
    pos = [i for i, s in zip(isz, size) if i > 0]
    shrink = min((i - s) / 2 for i, s in zip(isz, size) if i > 0)
    org = [o - (i - s) / 2 + shrink if i > 0 else o for o, i, s in zip(origin, isz, size)]
    c = {"origin": [round(float(v), 3) for v in org], "size": [int(v) for v in isz]}
    inf = round(inflate - shrink, 3)
    if inf: c["inflate"] = inf
    if rot and any(rot): c["rotation"] = [round(v, 2) for v in rot]; c["pivot"] = [round(float(v), 3) for v in piv]
    next(b for b in bones if b["name"] == bn)["cubes"].append(c)
    cubes.append((bn, c, mat)); return c

def cbox(bn, cx, cy, cz, w, h, d, mat, inflate=0.0, rot=None, piv=None):
    """box by centre"""
    return box(bn, [cx - w / 2, cy - h / 2, cz - d / 2], [w, h, d], mat, inflate, rot, piv)

def vbox(bn, cx, cz, y0, y1, w, d, mat, inflate=0.0, rot=None, piv=None):
    return box(bn, [cx - w / 2, y0, cz - d / 2], [w, y1 - y0, d], mat, inflate, rot, piv)

def limb(bn, cx, cz, ytop, ybot, wtop, wmid, wbot, mat, n=4, dz=1.0):
    L = (ytop - ybot) / n
    for i in range(n):
        t = (i + 0.5) / n
        w = (1 - t) ** 2 * wtop + 2 * t * (1 - t) * wmid + t * t * wbot
        vbox(bn, cx, cz, ytop - (i + 1) * L - 0.25, ytop - i * L + 0.25, w, w * dz, mat)

def look_rot(yaw, elev):
    """bone rotation that turns local -Z (front) toward the direction (yaw, elev) in degrees"""
    return [-elev, yaw, 0]

def dir_vec(yaw, elev):
    y, e = math.radians(yaw), math.radians(elev)
    return np.array([math.sin(y) * math.cos(e), math.sin(e), -math.cos(y) * math.cos(e)])

# ================================================================ skeleton
HIP = 84
bone("root", None, [0, 0, 0])

# ---------------- pelvis + coat skirt ----------------
bone("waist", "root", [0, HIP + 4, 0], [5, 0, 0])
vbox("waist", 0, 0.5, HIP, HIP + 8, 9, 6, "fur_dark")                          # hips, furred
vbox("waist", 0, 0, HIP + 7, HIP + 11, 15, 9, "belt")                         # belt
cbox("waist", 0, HIP + 9, -4.6, 4, 3.4, 0.8, "brass")                          # buckle
cbox("waist", 0, HIP + 9, -5.0, 2, 1.6, 0.4, "belt")
bone("beltBells", "waist", [0, HIP + 8, 0])
for k, (bx, bz) in enumerate([(-6.5, -2.5), (6.8, -1.5), (-7.2, 2.0), (4.5, 4.2)]):
    vbox("beltBells", bx, bz, HIP + 4.2, HIP + 8, 0.5, 0.5, "chain")
    cbox("beltBells", bx, HIP + 3.2, bz, 2.4, 2.4, 2.4, "brass")             # sleigh bell
    cbox("beltBells", bx, HIP + 2.4, bz, 2.6, 0.5, 0.6, "chain")              # slot
# skirt panels hang from the belt, tattered hems, fur trim
def skirt(name, cx, cz, w, d, length, ry, hem_off):
    bone(name, "waist", [cx, HIP + 8, cz], [0, ry, 0])
    half = w / 2
    for k, (ox, L) in enumerate([(-half / 2, length + hem_off), (half / 2, length - hem_off)]):
        vbox(name, cx + ox, cz, HIP + 8 - L, HIP + 8.2, half, d, "coat")
        vbox(name, cx + ox, cz, HIP + 8 - L - 2.2, HIP + 8 - L + 0.6, half + 0.4, d + 0.6, "fur_white")
skirt("coatFrontL", 4.4, -3.8, 6.4, 1.2, 26, -12, 2)
skirt("coatFrontR", -4.4, -3.8, 6.4, 1.2, 24, 12, -3)
skirt("coatBack", 0, 4.3, 15, 1.2, 30, 0, 2)
skirt("coatSideL", 7.4, 0.4, 7, 1.2, 28, 90, -2)
skirt("coatSideR", -7.4, 0.4, 7, 1.2, 27, 90, 3)

# ---------------- abdomen ----------------
bone("body", "waist", [0, HIP + 11, 0.5], [8, 0, 0])
for i in range(5):
    vbox("body", 0, 1.0, HIP + 10.5 + i * 2.2, HIP + 12.4 + i * 2.2, 2.6, 2.4, "bone")
vbox("body", 0, -0.2, HIP + 11, HIP + 22, 9, 3, "skin", -0.4)                  # sunken belly
for s in (1, -1):
    vbox("body", s * 6.6, 0.5, HIP + 10, HIP + 23, 3, 8, "coat")                  # coat sides
vbox("body", 0, 3.9, HIP + 10, HIP + 23, 12, 1.4, "coat")                        # coat back

# ---------------- thorax: open coat showing ribs ----------------
CH0, CH1 = HIP + 22, HIP + 46          # 106 .. 130
bone("chest", "body", [0, CH0, 0.5], [8, 0, 0])
vbox("chest", 0, -0.2, CH0, CH1 - 1, 8, 4, "cavity")
for i in range(10):
    vbox("chest", 0, 2.1, CH0 + i * 2.3, CH0 + 2 + i * 2.3, 2.4, 2.2, "bone")
vbox("chest", 0, -3.4, CH0 + 6, CH1 - 4, 1.8, 0.9, "bone")                       # sternum
for i, hw in enumerate([4.6, 5.8, 6.5, 6.9, 7.0, 6.8, 6.3]):
    y = CH1 - 5 - i * 2.5
    for s in (1, -1):
        box("chest", [s * hw - 0.45, y, -3.2], [0.9, 0.9, 6], "bone", 0, [0, 0, -14 * s], [s * hw, y, 0])
        fl = max(hw - 1.6, 1.2); x0 = 0.9 if s > 0 else -0.9 - fl
        box("chest", [x0, y - 1.6, -3.5], [fl, 0.8, 0.8], "bone_old", 0, [0, 0, 20 * s], [s * hw, y - 1.1, -3.1])
for s in (1, -1):
    vbox("chest", s * 7.3, -3.9, CH0, CH1, 4.4, 1.4, "coat", 0, [0, 0, -4 * s], [s * 7.3, CH1, -3.9])   # open lapel
    vbox("chest", s * 5.0, -4.7, CH0 - 1, CH1 - 1, 1.2, 0.6, "fur_white", 0, [0, 0, -6 * s], [s * 5, CH1, -4.7])  # fur edge
    vbox("chest", s * 9.2, 0.3, CH0, CH1, 2, 9, "coat")                          # coat sides
vbox("chest", 0, 4.1, CH0, CH1, 18, 1.6, "coat")                                  # coat back
vbox("chest", 0, 0.2, CH1 - 4, CH1 + 1, 24, 10, "coat")                           # shoulder yoke
vbox("chest", 0, 0.4, CH1, CH1 + 4.5, 15, 11, "fur_white")                        # fur collar
for k in range(7):                                                               # shaggy dark mane over collar
    a = -1.2 + k * 0.4
    cbox("chest", math.sin(a) * 6.4, CH1 + 4 + rnd.uniform(-.6, .8), 3.6 + math.cos(a) * 1.5, 3, 3.5, 3, "fur_dark",
         0, [rnd.uniform(-20, 20), 0, rnd.uniform(-25, 25)], [math.sin(a) * 6.4, CH1 + 4, 3.6])
# chain with sleigh bells across the chest (shoulder -> hip)
bone("chestChain", "chest", [6, CH1, -4.5])
for k in range(9):
    t = k / 8
    x, y = 6.5 - 13 * t, CH1 - 1 - 21 * t
    cbox("chestChain", x, y, -4.9 - 0.3 * math.sin(t * 3.14), 1.4, 2.0, 0.7, "chain", 0, [0, 0, 32 + (k % 2) * 90 * 0], [x, y, -4.9])
    if k in (2, 5, 8):
        cbox("chestChain", x, y - 2.0, -5.4, 2.2, 2.2, 2.2, "brass")

# ---------------- neck ----------------
bone("neck", "chest", [0, CH1 + 1, 0.6], [6, 0, 0])
for i in range(6):
    vbox("neck", 0, 0.6, CH1 + 1 + i * 2.4, CH1 + 3 + i * 2.4, 3, 3, "bone_old")
vbox("neck", 0, 0.3, CH1 + 1, CH1 + 16, 4.6, 4.6, "skin", -0.2)
for s in (1, -1):
    vbox("neck", s * 1.6, -1.2, CH1 + 2, CH1 + 15, 0.8, 0.8, "tendon", 0, [0, 0, -4 * s], [s * 1.6, CH1 + 2, -1.2])
NT = CH1 + 15                                                                     # 145

# ================================================================ HEAD
R = 10.0
bone("head", "neck", [0, NT, 0.6], [-12, 0, 0])
XF["c"], XF["k"] = [0, NT, 0.6], 1.25
HC = NT + 8.5                                                                     # sphere centre
CZ = 0.0
for i in range(10):                                                               # octagonal stacked sphere
    yl = -R + 1 + 2 * i
    h = math.sqrt(max(R * R - yl * yl, 4.0))
    sy = HC + yl * 1.05
    cbox("head", 0, sy, CZ + 0.4, 2 * h, 2.3, 2 * h * 0.74, "skin_head")
    cbox("head", 0, sy, CZ + 0.4, 2 * h * 0.74, 2.3, 2 * h, "skin_head")
# brow ridge + cheek bones
cbox("head", 0, HC + 2.6, -8.6, 13, 2.2, 2.4, "skin_head", 0, [8, 0, 0], [0, HC + 2.6, -8.6])
for s in (1, -1):
    cbox("head", s * 6.0, HC - 3.0, -7.6, 4, 3, 3, "skin_head", 0, [0, -25 * s, 0], [s * 6, HC - 3, -7.6])
# mouth: dark gaping maw, upper fangs
cbox("head", 0, HC - 4.8, -6.9, 12.5, 4.2, 4, "maw")
for k in range(9):
    x = -5.4 + k * 1.35
    L = 3.8 if k in (1, 7) else (2.2 + rnd.uniform(0, 1.0))
    cbox("head", x, HC - 3.0 - L / 2, -9.0 + abs(x) * 0.12, 0.9, L, 0.9, "tooth", 0, [rnd.uniform(-8, 8), 0, rnd.uniform(-8, 8)], [x, HC - 3, -9.4])
# jaw (opens on roar), lower fangs, chin beard
bone("jaw", "head", [0, HC - 5.5, -1], [12, 0, 0])
vbox("jaw", 0, -5.4, HC - 9.6, HC - 6.4, 12, 8.6, "skin_head")
cbox("jaw", 0, HC - 6.6, -6.2, 10.4, 0.6, 6.6, "maw")
for k in range(8):
    x = -4.6 + k * 1.32
    L = 3.2 if k in (0, 7) else 1.8 + rnd.uniform(0, .8)
    cbox("jaw", x, HC - 6.4 + L / 2, -9.2 + abs(x) * 0.1, 0.9, L, 0.9, "tooth", 0, [rnd.uniform(-6, 6), 0, rnd.uniform(-10, 10)], [x, HC - 6.4, -9.2])
for k, (bx, L) in enumerate([(-3.5, 5), (-1.2, 8), (1.2, 7), (3.4, 4.5)]):
    vbox("jaw", bx, -6.5, HC - 9.6 - L, HC - 9.0, 2, 2, "fur_dark", 0, [6, 0, (k - 1.5) * 6], [bx, HC - 9.4, -6.5])
# long tongue hanging over the jaw
TY, TZ = HC - 6.0, -9.0
bone("tongue0", "jaw", [0, TY, TZ], [-60, 0, 0])
vbox("tongue0", 0, TZ, TY - 5, TY + 0.2, 2.8, 1.2, "tongue")
bone("tongue1", "tongue0", [0, TY - 5, TZ], [55, 0, 6])
vbox("tongue1", 0, TZ, TY - 10, TY - 4.8, 2.4, 1.1, "tongue")
bone("tongue2", "tongue1", [0, TY - 10, TZ], [15, 0, 8])
vbox("tongue2", 0, TZ, TY - 15, TY - 9.8, 2.0, 1.0, "tongue")
bone("tongue3", "tongue2", [0, TY - 15, TZ], [10, 0, -10])
vbox("tongue3", 0, TZ, TY - 19, TY - 14.8, 1.4, 0.8, "tongue")

# ---------------- ten eyes ----------------
# (yaw: 0 front, +90 creature's left; elev: + up; size; kind)
EYES = [(-17, 17, 5.4, "normal"), (22, 27, 4.4, "bloodshot"), (2, 50, 3.6, "dark"),
        (-62, 12, 4.8, "bloodshot"), (66, 4, 5.8, "normal"), (-112, 32, 3.6, "dark"),
        (126, 20, 4.4, "bloodshot"), (178, 10, 5.0, "normal"), (-150, -14, 3.2, "bloodshot"), (44, -18, 3.2, "dark")]
IRIS = {"normal": "iris_amber", "bloodshot": "iris_red", "dark": "iris_black"}
EYE_INFO = []
for i, (yaw, elev, s, kind) in enumerate(EYES):
    d = dir_vec(yaw, elev); d[1] *= 1.05
    p = np.array([0, HC, CZ + 0.4]) + d * (R - 0.25 * s)
    sock = bone(f"eyeSocket{i}", "head", p.tolist(), look_rot(yaw, elev))
    px_, py_, pz_ = p
    sclera = "sclera_red" if kind == "bloodshot" else ("sclera_dark" if kind == "dark" else "sclera")
    cbox(sock, px_, py_, pz_ - s * 0.1, s + 0.9, s + 0.9, 1.0, "lid", 0)            # sunken socket rim
    cbox(sock, px_, py_ + s * 0.42, pz_ - s * 0.42, s + 1.0, s * 0.34 + 0.6, s * 0.55, "lid")   # heavy upper lid
    cbox(sock, px_, py_ - s * 0.48, pz_ - s * 0.38, s + 0.6, s * 0.22 + 0.5, s * 0.45, "lid")  # lower lid
    eb = bone(f"eye{i}", sock, p.tolist())
    cbox(eb, px_, py_, pz_, s, s, s, sclera)
    cbox(eb, px_, py_, pz_ - s / 2 - 0.12, s * 0.58, s * 0.58, 0.3, IRIS[kind])
    if i % 3 == 1:   # horizontal goat pupil
        cbox(eb, px_, py_, pz_ - s / 2 - 0.3, s * 0.42, s * 0.14 + 0.25, 0.2, "pupil")
    else:
        cbox(eb, px_, py_, pz_ - s / 2 - 0.3, s * 0.26, s * 0.26, 0.2, "pupil")
    cbox(eb, px_ + s * 0.12, py_ + s * 0.12, pz_ - s / 2 - 0.42, 0.45, 0.45, 0.1, "glint")
    EYE_INFO.append({"bone": eb, "yaw": yaw, "elev": elev, "size": s, "kind": kind})
    if kind == "bloodshot" or i == 2:                                             # stylised blood tear stain
        L = 3 + s * 0.9
        q = p + d * (s * 0.2)
        box("head", [q[0] - 0.45, q[1] - s * 0.5 - L, q[2] - 0.2], [0.9, L, 0.4], "blood", 0.02,
            [0, float(yaw if abs(yaw) < 90 else yaw - 180 * math.copysign(1, yaw)), 0], q.tolist())

# ---------------- goat horns (curl back and outward, through the hat) ----------------
for s, side in ((1, "L"), (-1, "R")):
    d = dir_vec(78 * s, 38)
    p = np.array([0, HC, CZ]) + d * (R - 1.5)
    parent = bone(f"horn{side}0", "head", p.tolist(), [-18, 0, -48 * s])
    segs = [(5.5, 3.4), (5, 2.8), (4.5, 2.2), (4, 1.6), (3.5, 1.1)]
    y = p[1]
    for k, (L, w) in enumerate(segs):
        if k:
            parent = bone(f"horn{side}{k}", parent, [p[0], y, p[2]], [-24, 0, 12 * s])
        vbox(parent, p[0], p[2], y - 0.2, y + L + 0.2, w, w, "horn")
        cbox(parent, p[0], y + L * 0.5, p[2], w + 0.3, 0.6, w + 0.3, "horn_ring")
        y += L

# ---------------- Santa hat (droops to one side) ----------------
HT = HC + R * 1.05 - 3.4
bone("hat", "head", [0, HT, 0.4], [-14, 0, 10])
for sh in ((19.4, 13.6), (13.6, 19.4)):
    vbox("hat", 0, 0.4, HT - 0.6, HT + 3.0, sh[0], sh[1], "fur_white")           # fur brim
vbox("hat", 0, 0.4, HT + 2.6, HT + 7, 14.4, 14.4, "hat")
bone("hat1", "hat", [0, HT + 7, 0.4], [-8, 0, 18])
vbox("hat1", 0, 0.4, HT + 6.8, HT + 12, 11, 11, "hat")
bone("hat2", "hat1", [0, HT + 12, 0.4], [-6, 0, 30])
vbox("hat2", 0, 0.4, HT + 11.8, HT + 16.5, 8, 8, "hat")
box("hat2", [2.0, HT + 9.5, -3.6], [2.2, 4, 0.4], "hat", 0, [0, 0, 20], [3, HT + 12, -3.6])   # torn flap
bone("hat3", "hat2", [0, HT + 16.5, 0.4], [0, 0, 38])
vbox("hat3", 0, 0.4, HT + 16.3, HT + 20.5, 5.4, 5.4, "hat")
bone("hat4", "hat3", [0, HT + 20.5, 0.4], [6, 0, 34])
vbox("hat4", 0, 0.4, HT + 20.3, HT + 24, 3.4, 3.4, "hat")
bone("pompom", "hat4", [0, HT + 24, 0.4], [0, 0, 10])
cbox("pompom", 0, HT + 25.8, 0.4, 4.4, 4.0, 4.4, "fur_white")
cbox("pompom", 0, HT + 25.8, 0.4, 3.2, 5.2, 3.2, "fur_white", 0.2)

XF["c"], XF["k"] = None, 1.0

# ================================================================ ARMS (large hands)
SH = CH1 - 2
def finger(parent, x, z, ytop, segs, curl, spread, tag, w0=1.5):
    p, y = parent, ytop
    for k, L in enumerate(segs):
        bn = bone(f"{tag}_{k}", p, [x, y, z], [curl * (1 + 0.35 * k), 0, spread if k == 0 else 0])
        ww = w0 - 0.25 * k
        vbox(bn, x, z, y - L - 0.2, y + 0.2, ww, ww, "skin_hand")
        cbox(bn, x, y - 0.1, z, ww + 0.35, 1.1, ww + 0.35, "skin_hand_dark")       # knuckle
        p, y = bn, y - L
    box(p, [x - 0.5, y - 3.6, z - 0.45], [1.0, 3.6, 0.9], "claw", 0, [-16, 0, 0], [x, y, z])

def arm(side, rot_up, rot_lo, rot_hand, curl, holds_sack):
    s = 1 if side == "left" else -1
    sx = 11.5 * s
    up = bone(f"{side}Arm", "chest", [sx, SH, 0.3], rot_up)
    limb(up, sx, 0.3, SH + 2, 92, 6.4, 4.6, 5.0, "coat", n=4)                     # sleeve over the upper arm
    cbox(up, sx, SH + 1, 0.3, 7, 4, 7, "coat_dark")                                # shoulder
    vbox(up, sx + s * 0.5, 0.3, 90, 94, 4.4, 4.4, "bone")                          # elbow knob
    lo = bone(f"{side}Forearm", up, [sx, 92, 0.3], rot_lo)
    limb(lo, sx, 0.3, 92, 64, 4.8, 3.8, 4.4, "coat", n=3)                          # sleeve
    vbox(lo, sx, 0.3, 61, 65.5, 6.2, 6.2, "fur_white")                             # fur cuff
    vbox(lo, sx, 0.3, 58, 62, 3.0, 2.6, "skin_hand")                               # wrist
    h = bone(f"{side}Hand", lo, [sx, 59, 0.3], rot_hand)
    vbox(h, sx, 0.0, 49, 59.5, 6.6, 2.8, "skin_hand")                              # big palm
    for j, fx in enumerate([-2.3, -0.8, 0.8, 2.3]):
        vbox(h, sx + fx, -1.4, 51, 58, 0.6, 0.5, "tendon")
        L = [6.5, 5.5, 4.5] if j in (1, 2) else [5.5, 5, 4]
        finger(h, sx + fx, 0.0, 49.2, L, curl - j * 2, fx * 2.5 * s, f"{side}Finger{j}")
    th = bone(f"{side}Thumb", h, [sx - 3.2 * s, 55, -1], [-34, 0, -30 * s])
    vbox(th, sx - 3.2 * s, -1, 49, 55.2, 1.6, 1.6, "skin_hand")
    box(th, [sx - 3.2 * s - 0.5, 45.6, -1.45], [1.0, 3.4, 0.9], "claw")
    return h

arm("right", [-10, 4, -8], [-16, 0, 2], [-10, 0, 0], -16, False)               # free clawed hand, reaching
lh = arm("left", [2, 0, 12], [-4, 0, -6], [0, 0, 4], -34, True)                # fingers clenched round the sack

# ---------------- red Christmas sack held in the left hand ----------------
gx, gy, gz = 11.5, 46.5, 0.0
bone("sack", "leftHand", [gx, gy, gz], [0, 0, -8])
vbox("sack", gx, gz, gy - 4.5, gy + 2.5, 3.6, 3.6, "sack")                      # gathered neck in the fist
vbox("sack", gx, gz, gy - 1.2, gy - 0.2, 4.4, 4.4, "rope")                      # tie
cbox("sack", gx + 1.8, gy - 2.5, gz - 1.6, 0.8, 4, 0.8, "rope", 0, [20, 0, -30], [gx + 1.8, gy - 0.8, gz - 1.6])  # rope end
vbox("sack", gx, gz, gy + 2.2, gy + 3.6, 5.4, 5.4, "sack", 0, [0, 30, 0], [gx, gy, gz])   # frilled top
bone("sackBody", "sack", [gx, gy - 4.3, gz], [4, 0, 6])
widths = [7, 11, 14, 16.5, 17.5, 17.5, 16.5, 14.5, 11]
y = gy - 4.3
for k, wv in enumerate(widths):
    off = rnd.uniform(-0.7, 0.7)
    vbox("sackBody", gx + off, gz + rnd.uniform(-0.4, 0.4), y - 3.2, y + 0.2, wv, wv * 0.8, "sack")
    y -= 3
cbox("sackBody", gx, y - 0.6, gz, 8, 2, 6.4, "sack")
cbox("sackBody", gx - 4, y + 11, gz - 6.4, 4.6, 4.6, 0.4, "sack_patch", 0, [0, 0, 12], [gx - 4, y + 11, gz - 6.4])
bone("sackLump", "sackBody", [gx + 6.5, y + 15, gz - 3])                      # something inside pushes out
cbox("sackLump", gx + 7.2, y + 15, gz - 3.4, 5, 6, 5.4, "sack")
cbox("sackLump", gx + 8.6, y + 17, gz - 4.6, 2.2, 3.4, 2.2, "sack", 0.2)

# ================================================================ GOAT LEGS (digitigrade, hooves)
def leg(side, rt, rs, rc, rh):
    s = 1 if side == "left" else -1
    lx = 5.6 * s
    th = bone(f"{side}Leg", "root", [lx, HIP + 2, 0.5], rt)
    limb(th, lx, 0.5, HIP + 4, 54, 7.6, 6.2, 5.4, "fur_dark", n=4)
    for k in range(4):                                                            # shaggy tufts
        cbox(th, lx + s * rnd.uniform(1.5, 3), 76 - k * 6.5, rnd.uniform(-1, 2.5), 2.6, 5, 2.6, "fur_dark", 0,
             [rnd.uniform(-15, 15), 0, 20 * s], [lx + s * 2, 78 - k * 6.5, 0.5])
    sh = bone(f"{side}Shin", th, [lx, 54, 0.5], rs)
    cbox(sh, lx, 54, 0.5, 5.6, 5.4, 5.6, "fur_dark")                              # knee
    limb(sh, lx, 0.5, 54, 20, 5.8, 4.4, 3.6, "fur_dark", n=3)
    cbox(sh, lx, 33, 2.8, 2.6, 8, 2, "fur_dark", 0, [20, 0, 0], [lx, 37, 2.2])      # back tuft
    cn = bone(f"{side}Cannon", sh, [lx, 20, 0.5], rc)
    cbox(cn, lx, 20, 0.5, 3.8, 3.8, 3.8, "fur_dark")                              # hock
    vbox(cn, lx, 0.5, -3.6, 20, 2.6, 2.6, "skin_leg")
    vbox(cn, lx, 0.5, -6, -1.6, 4.0, 4.0, "fur_dark", -0.2)                       # fetlock tuft
    hf = bone(f"{side}Hoof", cn, [lx, -4.2, 0.5], rh)
    for t in (-1, 1):                                                             # split hoof
        vbox(hf, lx + t * 1.15, -0.6, -8.2, -4.4, 2.1, 4.6, "hoof")
    vbox(hf, lx, 1.8, -7.4, -5.2, 1.4, 1.2, "hoof")                               # dew claw
leg("left", [-27, 0, 2], [58, 0, 0], [-34, 0, 0], [6, 0, 0])
leg("right", [-20, 0, -3], [50, 0, 0], [-36, 0, 0], [8, 0, 0])

# ================================================================ export + UV pack
def uvsize(sz):
    w, h, d = sz; return 2 * d + 2 * w, d + h
order = sorted(range(len(cubes)), key=lambda i: (-uvsize(cubes[i][1]["size"])[1], -uvsize(cubes[i][1]["size"])[0]))
x = y = shelf = 0
for i in order:
    c = cubes[i][1]; uw, uh = uvsize(c["size"])
    if x + uw > UV_W: x, y, shelf = 0, y + shelf, 0
    c["uv"] = [x, y]; x += uw; shelf = max(shelf, uh)
assert y + shelf <= UV_H, f"UV overflow {y + shelf}"
for b in bones:
    if not b["cubes"]: del b["cubes"]
geo = {"format_version": "1.12.0", "minecraft:geometry": [{
    "description": {"identifier": ID, "texture_width": UV_W, "texture_height": UV_H,
                    "visible_bounds_width": 9, "visible_bounds_height": 14, "visible_bounds_offset": [0, 6, 0]},
    "bones": bones}]}
os.makedirs(OUT, exist_ok=True)
json.dump(geo, open(os.path.join(OUT, "krampus.geo.json"), "w"), indent=1)
json.dump(EYE_INFO, open(os.path.join(OUT, "eyes.json"), "w"), indent=1)

# ================================================================ HD procedural texture
NW, NH = UV_W * SCALE, UV_H * SCALE
N = NW
rng = np.random.default_rng(25)
def fbm(sizes, weights):
    acc = np.zeros((NH, NW), np.float32)
    for sz, wt in zip(sizes, weights):
        acc += wt * np.asarray(Image.fromarray(rng.random((sz // 2, sz)).astype(np.float32)).resize((NW, NH), Image.BICUBIC))
    return acc / sum(weights)
n_big, n_mid, n_fine = fbm([16, 32, 64], [1, .6, .3]), fbm([64, 128, 256], [1, .7, .5]), fbm([256, 512, 1024], [1, .8, .6])
ridge = 1 - np.abs(fbm([48, 96, 192], [1, .6, .4]) * 2 - 1)
yy, xx = np.mgrid[0:NH, 0:NW].astype(np.float32)
MATS = sorted({m for _, _, m in cubes})
MID = {m: i for i, m in enumerate(MATS)}
mid = np.full((NH, NW), -1, np.int16); tv = np.zeros((NH, NW), np.float32); edge = np.full((NH, NW), 99, np.float32)
fu = np.zeros((NH, NW), np.float32); fv = np.zeros((NH, NW), np.float32); front = np.zeros((NH, NW), bool)
for bn, c, mat in cubes:
    w, h, d = c["size"]; u, v = c["uv"]
    faces = [(u + d, v, w, d, 0), (u + d + w, v, w, d, 0), (u, v + d, d, h, 0),
             (u + d, v + d, w, h, 1), (u + d + w, v + d, d, h, 0), (u + 2 * d + w, v + d, w, h, 0)]
    for fx, fy, fw, fh, isfront in faces:
        if fw == 0 or fh == 0: continue
        X0, Y0, X1, Y1 = fx * SCALE, fy * SCALE, (fx + fw) * SCALE, (fy + fh) * SCALE
        mid[Y0:Y1, X0:X1] = MID[mat]; front[Y0:Y1, X0:X1] = bool(isfront)
        ly, lx = np.mgrid[0:Y1 - Y0, 0:X1 - X0]
        tv[Y0:Y1, X0:X1] = ly / max(Y1 - Y0 - 1, 1)
        fu[Y0:Y1, X0:X1] = (lx + .5) / (X1 - X0); fv[Y0:Y1, X0:X1] = (ly + .5) / (Y1 - Y0)
        edge[Y0:Y1, X0:X1] = np.minimum(np.minimum(lx, X1 - X0 - 1 - lx), np.minimum(ly, Y1 - Y0 - 1 - ly))
col = np.zeros((NH, NW, 3), np.float32)
C = lambda *v: np.array(v, np.float32)
def lerp(a, b, t): return a + (b - a) * np.asarray(t)[..., None]
def paint(name, rgb):
    if name not in MID: return
    m = mid == MID[name]; col[m] = np.broadcast_to(rgb, (NH, NW, 3))[m]
rcen = np.sqrt((fu - .5) ** 2 + (fv - .5) ** 2)               # distance from face centre (eyes)
ang = np.arctan2(fv - .5, fu - .5)

fibre = (np.sin(xx * 2.3 + n_mid * 16) * .5 + .5) ** 3
strands = (np.sin(xx * 1.3 + n_big * 22 + yy * 0.05) * .5 + .5) ** 2
# dark shaggy fur: long vertical strands, tips lighter
fur = lerp(C(18, 13, 11), C(72, 56, 46), strands * .7 + n_fine * .4)
fur *= (0.75 + 0.4 * tv)[..., None] ** .5
paint("fur_dark", fur)
# dirty off-white fur trim, matted, soot and old blood
fw_ = lerp(C(150, 142, 128), C(222, 214, 196), n_fine * .6 + strands * .5)
fw_ = lerp(fw_, C(70, 62, 54), np.clip((n_big - .55) * 3, 0, 1))
fw_ = lerp(fw_, C(96, 26, 22), np.clip((n_mid - .72) * 5, 0, 1))
paint("fur_white", fw_)
# worn dark red coat: wool texture, grime, scorch, stitched tears
wool = (np.sin(xx * 3.1) * np.sin(yy * 3.1) * .5 + .5) * .25
coat = lerp(C(58, 10, 12), C(124, 22, 22), n_mid * .7 + n_fine * .3 - wool)
coat = lerp(coat, C(24, 14, 12), np.clip((n_big - .5) * 2.2, 0, 1) * (.4 + tv * .6))
coat = np.where((ridge > .94)[..., None], coat * .35, coat)
coat = np.where(((n_fine > .82) & (n_big < .4))[..., None], C(30, 20, 18), coat)  # moth holes
paint("coat", coat); paint("coat_dark", coat * .6)
hat = lerp(C(110, 12, 14), C(178, 30, 28), n_mid * .8 + n_fine * .2 - wool)
hat = lerp(hat, C(40, 16, 14), np.clip((n_big - .58) * 3, 0, 1))
hat = np.where((ridge > .955)[..., None], hat * .3, hat)
paint("hat", hat)
belt = lerp(C(16, 12, 10), C(58, 42, 32), n_fine * .6 + ridge * .3)
paint("belt", belt)
brass = lerp(C(96, 70, 26), C(200, 160, 70), n_fine * .7 + (1 - tv) * .4)
brass = lerp(brass, C(60, 82, 64), np.clip((n_mid - .62) * 3, 0, 1))
paint("brass", brass)
paint("chain", lerp(C(26, 24, 24), C(98, 90, 84), n_fine * .5 + (1 - edge.clip(0, 6) / 6) * .5))
paint("rope", lerp(C(70, 54, 34), C(150, 122, 82), (np.sin((xx + yy) * 1.7) * .5 + .5) * .6 + n_fine * .4))
# ashen grey head skin with dark veins and soot
skin_h = lerp(C(70, 66, 62), C(150, 140, 128), n_big * .8 + n_fine * .3)
veins = (np.abs(np.sin(n_mid * 40)) < .06) & (n_big > .35)
skin_h = np.where(veins[..., None], lerp(skin_h, C(60, 20, 34), .7), skin_h)
skin_h = np.where((ridge > .95)[..., None], skin_h * .45, skin_h)
skin_h = lerp(skin_h, C(40, 34, 32), np.clip((n_mid - .66) * 4, 0, 1))
paint("skin_head", skin_h)
skin = lerp(C(80, 64, 58), C(146, 116, 100), n_big * .8 + n_fine * .3) * (1 - .25 * fibre)[..., None]
skin = np.where((ridge > .93)[..., None], skin * .4, skin)
paint("skin", skin); paint("tendon", lerp(C(120, 70, 60), C(176, 128, 104), fibre))
hand = lerp(C(64, 58, 56), C(132, 122, 112), n_big * .7 + n_fine * .4)
hand = np.where((ridge > .94)[..., None], hand * .45, hand)
paint("skin_hand", hand); paint("skin_hand_dark", hand * .7)
paint("skin_leg", lerp(C(46, 40, 38), C(96, 86, 78), n_fine))
paint("cavity", lerp(C(10, 4, 4), C(48, 14, 14), n_mid))
paint("maw", lerp(C(22, 4, 6), C(110, 24, 28), n_mid ** 2) + (n_fine > .78)[..., None] * C(50, 30, 30))
paint("tongue", lerp(C(110, 30, 40), C(190, 70, 80), n_fine * .6 + (1 - tv) * .3) * (1 - .3 * (np.abs(fu - .5) < .06))[..., None])
bone_c = lerp(C(120, 104, 82), C(206, 190, 160), n_mid * .7 + n_fine * .3)
bone_c = np.where((n_fine < .22)[..., None], bone_c * .55, bone_c)
paint("bone", bone_c); paint("bone_old", bone_c * C(.8, .76, .7))
paint("tooth", lerp(C(140, 120, 80), C(220, 206, 168), 1 - tv) * (1 - .3 * (n_fine < .28))[..., None])
paint("claw", lerp(C(12, 10, 10), C(64, 50, 40), n_fine * (1 - tv)))
paint("hoof", lerp(C(10, 8, 8), C(52, 44, 38), n_fine * .5 + (np.sin(yy * 2.2) * .5 + .5) * .3))
horn = lerp(C(70, 58, 44), C(170, 150, 118), n_fine * .4 + (np.sin(yy * 1.5 + n_mid * 6) * .5 + .5) * .5)
paint("horn", horn); paint("horn_ring", horn * .55)
# sack: red burlap weave, patches, stitching, damp dark stains
weave = ((np.sin(xx * 2.4) > 0) ^ (np.sin(yy * 2.4) > 0)).astype(np.float32)
sack = lerp(C(120, 18, 18), C(176, 36, 30), n_mid * .6 + weave * .25 + n_fine * .2)
sack = lerp(sack, C(50, 12, 12), np.clip((n_big - .52) * 2.5, 0, 1) * (.3 + tv * .7))
sack = np.where((ridge > .955)[..., None], C(220, 200, 170) * .6, sack)                      # stitches
paint("sack", sack)
paint("sack_patch", lerp(C(70, 64, 40), C(120, 108, 70), weave * .5 + n_fine * .5))
paint("blood", lerp(C(60, 4, 6), C(120, 12, 14), n_fine) * (1 - .4 * tv)[..., None])
paint("lid", skin_h * .55)
# eyes: sclera with veins, front face gets painted iris rings / shading
vein = (np.abs(np.sin(ang * 7 + n_mid * 10)) < .12) & (rcen > .2)
sc = lerp(C(226, 214, 190), C(150, 136, 118), np.clip(rcen * 1.6, 0, 1))
paint("sclera", np.where(vein[..., None], lerp(sc, C(170, 40, 40), .55), sc))
scr = lerp(C(220, 120, 110), C(150, 30, 30), np.clip(rcen * 1.5, 0, 1))
paint("sclera_red", np.where(vein[..., None], C(110, 10, 14), scr))
scd = lerp(C(130, 118, 100), C(36, 30, 26), np.clip(rcen * 1.6, 0, 1))
paint("sclera_dark", np.where(vein[..., None], C(70, 20, 20), scd))
ring = np.clip(1 - rcen * 2, 0, 1)
paint("iris_amber", lerp(C(120, 60, 8), C(250, 196, 60), ring) * (1 - .25 * (np.abs(np.sin(ang * 9)) > .9))[..., None])
paint("iris_red", lerp(C(90, 4, 4), C(240, 40, 30), ring))
paint("iris_black", lerp(C(10, 10, 12), C(70, 80, 60), ring * .7))
paint("pupil", C(4, 2, 2)); paint("glint", C(240, 236, 226))
nonshade = np.isin(mid, [MID[m] for m in ("pupil", "glint", "iris_amber", "iris_red", "iris_black", "skin_head") if m in MID])
occl = np.where(edge < 2, .72, np.where(edge < 4, .86, 1.0))
col *= np.where(nonshade, 1.0, occl)[..., None]
col *= np.where(nonshade, 1.0, .92 + .16 * n_fine)[..., None]
alpha = np.where(mid >= 0, 255, 0).astype(np.uint8)
Image.fromarray(np.dstack([np.clip(col, 0, 255).astype(np.uint8), alpha]), "RGBA").save(os.path.join(OUT, "krampus.png"))
print("cubes:", len(cubes), "bones:", len(bones), "uv rows:", y + shelf, "materials:", len(MATS))
