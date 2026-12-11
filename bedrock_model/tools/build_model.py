"""Bellhollow v3 — original, very tall mummified horror creature. Its head is a cracked
bronze bell tilted forward so the open mouth faces you like a maw, lined with teeth,
with a human skull hanging inside as the clapper.
Bedrock entity geometry (format 1.12.0, box UV, UV space 256x256).
The PNG is painted at 4x (1024x1024) for detail; Bedrock samples UVs normalised, so an
HD texture works with this geometry.
Usage: python3 build_model.py <outdir>"""
import json, math, random, sys, os
import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
UV_W = UV_H = 256
SCALE = 4                     # texture pixels per UV unit
ID = "geometry.bellhollow"
bones, cubes = [], []
rnd = random.Random(1666)

def bone(name, parent, pivot, rotation=None):
    b = {"name": name, "pivot": [round(v, 3) for v in pivot]}
    if parent: b["parent"] = parent
    if rotation: b["rotation"] = [round(v, 2) for v in rotation]
    b["cubes"] = []; bones.append(b); return name

def box(bn, origin, size, mat, inflate=0.0, rot=None, piv=None):
    """size may be fractional: it is rounded up and the difference becomes negative inflate,
    so box-UV stays on whole texels."""
    isz = [max(0, math.ceil(s - 1e-6)) for s in size]
    shrink = min((i - s) / 2 for i, s in zip(isz, size) if i > 0) if any(isz) else 0
    org = [o - (i - s) / 2 + shrink for o, i, s in zip(origin, isz, size)]  # keep centre
    c = {"origin": [round(v, 3) for v in org], "size": isz}
    inf = round(inflate - shrink, 3)
    if inf: c["inflate"] = inf
    if rot: c["rotation"] = [round(v, 2) for v in rot]; c["pivot"] = [round(v, 3) for v in piv]
    next(b for b in bones if b["name"] == bn)["cubes"].append(c)
    cubes.append((bn, c, mat)); return c

def vbox(bn, cx, cz, y0, y1, w, d, mat, inflate=0.0, rot=None, piv=None):
    """vertical box centred on (cx, cz) from y0 (bottom) to y1 (top)"""
    return box(bn, [cx - w / 2, y0, cz - d / 2], [w, y1 - y0, d], mat, inflate, rot, piv)

def limb(bn, cx, cz, ytop, ybot, wtop, wmid, wbot, mat, n=5, dz=1.0):
    """tapered limb: thick at the joints, wasted in the middle (overlapping segments)"""
    L = (ytop - ybot) / n
    for i in range(n):
        t = (i + 0.5) / n
        w = (1 - t) ** 2 * wtop + 2 * t * (1 - t) * wmid + t * t * wbot
        y1 = ytop - i * L + 0.3; y0 = ytop - (i + 1) * L - 0.3
        vbox(bn, cx, cz, y0, y1, w, w * dz, mat)

# ================= skeleton (16 px = 1 block, ~12 blocks tall) =================
HIP, KNEE, SHOULDER = 104, 55, 146
bone("root", None, [0, 0, 0])

# ---- pelvis ----
bone("waist", "root", [0, HIP, 0], [4, 3, 0])
vbox("waist", 0, 1.2, 100, 109, 3, 3, "bone")                                   # sacrum
for s in (1, -1):
    box("waist", [s * 3.6 - 2.2, 102, -2.3], [4.4, 6, 1], "bone", 0, [0, -28 * s, 12 * s], [s * 3, 105, 0])  # ilium
    vbox("waist", s * 3.1, 0, 99, 102.5, 2.4, 2.4, "bone")                     # acetabulum
box("waist", [-3.2, 99.5, -2.4], [6.4, 1.4, 1.2], "bone_old")                   # pubis
vbox("waist", 0, -0.2, 101, 107, 5.6, 2.8, "skin_dark", -0.2)                  # withered flesh
for s in (1, -1):
    box("waist", [s * 2 - 0.5, 96, -1.8], [1, 6, 0.4], "skin", 0, [0, 0, 6 * s], [s * 2, 102, -1.6])  # hanging skin strip

# ---- abdomen: hollow, spine exposed ----
bone("body", "waist", [0, 109, 1], [9, -4, 2])
for i in range(6):
    y = 108.5 + i * 2.1
    vbox("body", 0, 0.6, y, y + 1.9, 2.4, 2.2, "bone")                         # lumbar vertebra body
    vbox("body", 0, 2.4, y + 0.4, y + 1.4, 1, 2, "bone_old")                   # spinous process
    for s in (1, -1):
        box("body", [s * 1.2 - (0 if s > 0 else 1.6), y + 0.6, 0.2], [1.6, 0.8, 0.8], "bone_old")  # transverse
for s in (1, -1):
    box("body", [s * 2.6 - 0.6, 108, -1.2], [1.2, 13, 1.6], "skin", 0, [0, 0, -5 * s], [s * 2.6, 114, 0])  # oblique
    box("body", [s * 1.4 - 0.4, 109, -1.6], [0.8, 11, 0.6], "tendon", 0, [0, 0, 3 * s], [s * 1.4, 114, -1.3])
box("body", [-2.2, 112, -1.3], [4.4, 5, 0.5], "skin_dark", 0, [12, 0, 0], [0, 114, -1])  # torn belly membrane
for k, (dx, L) in enumerate([(-1.6, 9), (0.4, 13), (1.8, 7)]):                   # skin ribbons dangling
    box("body", [dx - 0.4, 109 - L, -1.4], [0.8, L, 0.25], "skin_dark", 0, [4, 0, (k - 1) * 5], [dx, 109, -1.3])

# ---- thorax ----
bone("chest", "body", [0, 121, 1], [9, -6, 4])
vbox("chest", 0, -0.2, 122, 145, 7.4, 3.6, "cavity")                          # dark cavity seen between ribs
for i in range(12):
    y = 121 + i * 2.05
    vbox("chest", 0, 2.1, y, y + 1.9, 2.2, 2.2, "bone")                          # thoracic vertebrae
    box("chest", [-0.5, y + 0.2, 3.1], [1, 1.2, 2.2], "bone_old", 0, [-25, 0, 0], [0, y + 0.8, 3.2])   # spines along back
vbox("chest", 0, -3.4, 129, 142, 1.8, 0.9, "bone")                             # sternum
vbox("chest", 0, -3.5, 141, 143.6, 3, 1, "bone")                               # manubrium
for i, hw in enumerate([4.4, 5.6, 6.4, 6.9, 7.2, 7.2, 7.0, 6.6, 6.0]):
    y = 142 - i * 2.35
    for s in (1, -1):
        box("chest", [s * hw - 0.45, y, -3.2], [0.9, 0.9, 6.2], "bone", 0, [0, 0, -14 * s], [s * hw, y, 0])  # rib
        box("chest", [s * hw - 0.4, y + 0.3, 2.4], [0.8, 0.8, 1.2], "bone", 0, [0, 0, -14 * s], [s * hw, y, 0])
        fl = max(hw - 1.4, 1.2)
        x0 = 0.8 if s > 0 else -0.8 - fl
        box("chest", [x0, y - 1.7, -3.5], [fl, 0.8, 0.8], "bone_old", 0, [0, 0, 20 * s], [s * hw, y - 1.2, -3.1])  # cartilage
for s, ys in ((1, (127, 135)), (-1, (131, 138))):                                # leathery skin stretched over some ribs
    box("chest", [s * 6.3 - 1.2, ys[0], -2.6], [2.4, ys[1] - ys[0], 5.6], "skin", -0.4, [0, 0, -10 * s], [s * 6, 133, 0])
box("chest", [-6.5, 126, 1.6], [13, 15, 1], "skin", -0.15)                       # back hide
for s in (1, -1):
    box("chest", [s * 4.6 - 2.5, 131, 2.6], [5, 11, 0.8], "bone_old", 0, [0, 18 * s, -6 * s], [s * 4.6, 137, 3])  # scapula
    box("chest", [s * 5 - 3, 143.6, -3.6], [6, 1.2, 1.2], "bone", 0, [0, 14 * s, -12 * s], [s * 5, 144.2, -3])  # clavicle
    vbox("chest", s * 9.4, 0, 142.5, 147, 3.4, 3.6, "bone")                     # shoulder head
box("chest", [-10, 142.5, -1.8], [20, 3.4, 3.6], "skin_dark", -0.3)             # shoulder girdle

# ---- neck: long, tendons like cables, vertebrae showing through ----
def neck(name, parent, y0, n, rot):
    bone(name, parent, [0, y0, 0.6], rot)
    for i in range(n):
        y = y0 + i * 2.2
        vbox(name, 0, 0.6, y, y + 1.8, 2.2, 2.2, "bone")
        vbox(name, 0, 2.1, y + 0.4, y + 1.4, 0.8, 1.4, "bone_old")
    for s in (1, -1):                                                         # sternocleido tendons
        vbox(name, s * 0.9, -0.5, y0 - 0.5, y0 + n * 2.2, 0.7, 0.7, "tendon", 0, [0, 0, -3 * s], [s * 0.9, y0, -0.5])
    vbox(name, 0, 0.6, y0, y0 + n * 2.2, 1.4, 1.4, "skin_dark", 0.25)
    return y0 + n * 2.2
y = neck("neck", "chest", 146, 7, [-4, 10, -4])
T = neck("neck2", "neck", y, 7, [4, 14, -12])

# ---- head: bell, tilted forward so its mouth is a face ----
bone("head", "neck2", [0, T, 0.6], [-62, 25, 22])
c0 = 0.6
box("head", [-1.5, T - 1, c0 - 1.5], [3, 3, 3], "iron")                         # crown stem fused to the neck
for s in (1, -1):
    box("head", [s * 2.2 - 0.9, T - 1, c0 - 0.6], [1.8, 2.6, 1.2], "iron", 0, [0, 0, -30 * s], [s * 2, T, c0])  # canons
vbox("head", 0, c0, T - 2.6, T + 0.4, 4.6, 4.6, "skin_dark", -0.2)               # flesh grown over the crown
for i, (dx, dz) in enumerate([(-1.8, -1.6), (1.6, 1.4), (1.9, -1.2)]):           # flesh tendrils onto the bell
    box("head", [dx - 0.3, T - 8, c0 + dz - 0.3], [0.6, 7, 0.6], "tendon", 0, [10 * (i - 1), 0, 8 * (1 - i)], [dx, T - 1, c0 + dz])
y = T - 2
for r in [3.0, 3.6, 4.0, 4.3, 4.5]:                                              # solid upper bell
    vbox("head", 0, c0, y - 2.2, y, 2 * r, 2 * r, "bell"); y -= 2
cav_top = y
for r in [4.8, 5.3, 5.9, 6.6]:                                                   # hollow flared mouth
    t = 1.0
    box("head", [-r, y - 2.2, c0 - r], [2 * r, 2.2, t], "bell")
    box("head", [-r, y - 2.2, c0 + r - t], [2 * r, 2.2, t], "bell")
    box("head", [-r, y - 2.2, c0 - r + t], [t, 2.2, 2 * r - 2 * t], "bell")
    box("head", [r - t, y - 2.2, c0 - r + t], [t, 2.2, 2 * r - 2 * t], "bell")
    y -= 2
r, t = 7.2, 1.4                                                                  # heavy lip
lip = y
box("head", [-r, y - 1.6, c0 - r], [2 * r, 1.6, t], "bell_rim")
box("head", [-r, y - 1.6, c0 + r - t], [2 * r, 1.6, t], "bell_rim")
box("head", [-r, y - 1.6, c0 - r + t], [t, 1.6, 2 * r - 2 * t], "bell_rim")
box("head", [r - t, y - 1.6, c0 - r + t], [t, 1.6, 2 * r - 2 * t], "bell_rim")
vbox("head", 0, c0, cav_top - 1.5, cav_top + 0.2, 8.6, 8.6, "maw")               # wet inner throat
vbox("head", 0, c0, lip - 0.5, cav_top - 1, 9.0, 9.0, "maw", -0.3)
for k in range(3):                                                               # cast rings / dents / cracks
    box("head", [-4.6 - 0.1, T - 7 - k * 3.2, c0 - 4.7], [9.4, 0.6, 9.4], "bell_rim", 0.05 if k != 1 else 0.12)
box("head", [3.9, T - 12, c0 - 2.5], [1, 6, 3], "crack", 0.08, [0, 0, -8], [4.4, T - 9, c0])
box("head", [-6, lip - 3.4, c0 - 3], [1.2, 3, 3.2], "crack", 0.06, [0, 0, 14], [-5.6, lip - 2, c0])  # broken notch
# teeth: two rings of uneven fangs growing from the inner lip, pointing to the middle
for ring, (depth, count, Lmin, Lmax) in enumerate([(lip - 0.6, 18, 2.0, 4.2), (lip + 3.0, 12, 1.6, 3.0)]):
    rr = 5.9 if ring == 0 else 4.6
    for k in range(count):
        a = 2 * math.pi * k / count + rnd.uniform(-0.12, 0.12)
        px_, pz_ = rr * math.cos(a), c0 + rr * math.sin(a)
        L = rnd.uniform(Lmin, Lmax)
        # point the tooth down (along -Y, out of the mouth) and lean it toward the axis
        tilt = 35 + rnd.uniform(-10, 15)
        rx = -tilt * math.sin(a); rz = tilt * math.cos(a)
        box("head", [px_ - 0.45, depth - L, pz_ - 0.45], [0.9, L, 0.9], "tooth", 0, [rx, 0, rz], [px_, depth, pz_])
# skull clapper hanging out of the maw
bone("clapper", "head", [0, cav_top, c0], [8, 0, -10])
vbox("clapper", 0, c0, lip - 6, cav_top, 0.8, 0.8, "rope")
vbox("clapper", 0, c0, lip - 9.6, lip - 5.4, 4.2, 4.6, "skull")                  # cranium
vbox("clapper", 0, c0 - 0.4, lip - 10.6, lip - 8.6, 3.2, 3.6, "skull", -0.05)    # face
for s in (1, -1):
    vbox("clapper", s * 0.85, c0 - 2.25, lip - 9.4, lip - 8.2, 1.1, 0.4, "socket", 0.06)   # eye socket
    vbox("clapper", s * 0.85, c0 - 2.42, lip - 9.0, lip - 8.6, 0.4, 0.2, "ember")          # faint glint
vbox("clapper", 0, c0 - 2.3, lip - 10.4, lip - 9.6, 0.6, 0.3, "socket", 0.05)    # nasal cavity
bone("jaw", "clapper", [0, lip - 10.2, c0 + 1.2], [32, 0, 4])
box("jaw", [-1.5, lip - 11.4, c0 - 1.9], [3, 1, 3.2], "skull", -0.05)
for i in range(4):
    vbox("jaw", -1.05 + i * 0.7, c0 - 1.7, lip - 10.8, lip - 10.1, 0.5, 0.5, "tooth")
for i in range(4):
    vbox("clapper", -1.05 + i * 0.7, c0 - 1.9, lip - 10.9, lip - 10.3, 0.5, 0.5, "tooth")

# ================= arms: longer than the torso, fingertips at mid-shin =================
def finger(parent, x, z, ytop, segs, curl, spread, tag):
    p, y = parent, ytop
    for k, L in enumerate(segs):
        bn = bone(f"{tag}_{k}", p, [x, y, z], [curl * (1 + 0.4 * k), 0, spread if k == 0 else 0])
        vbox(bn, x, z, y - L - 0.2, y + 0.2, 0.9 - 0.1 * k, 0.9 - 0.1 * k, "skin" if k < 2 else "skin_dark")
        vbox(bn, x, z, y - 0.5, y + 0.4, 1.15 - 0.1 * k, 1.15 - 0.1 * k, "bone_old")       # swollen knuckle
        p, y = bn, y - L
    box(p, [x - 0.35, y - 3.4, z - 0.3], [0.7, 3.4, 0.6], "claw", 0, [-18, 0, 0], [x, y, z])

def arm(side, rot_up, rot_lo, rot_hand, curl):
    s = 1 if side == "left" else -1
    sx = 9.6 * s
    up = bone(f"{side}Arm", "chest", [sx, SHOULDER - 2, 0], rot_up)
    limb(up, sx, 0, SHOULDER - 1, 99, 3.4, 1.7, 2.6, "skin", n=6)                   # humerus + mummified muscle
    vbox(up, sx + 0.6 * s, 1.1, 104, 136, 0.7, 0.7, "tendon")                      # triceps cord
    vbox(up, sx - 0.3 * s, -1.0, 112, 138, 1.0, 0.8, "skin_dark")                  # biceps remnant
    box(up, [sx + 0.9 * s - 0.4, 116, -1.2], [0.8, 10, 2.4], "skin", 0, [0, 0, 16 * s], [sx + s, 126, 0])  # peeling flap
    vbox(up, sx, 0, 96.5, 100.5, 3.2, 3.2, "bone", -0.1)                            # elbow
    vbox(up, sx, 1.7, 97, 99.5, 1.6, 1.4, "bone_old")                               # olecranon spike
    lo = bone(f"{side}Forearm", up, [sx, 98.5, 0], rot_lo)
    vbox(lo, sx - 0.7, 0, 55, 98, 1.0, 1.2, "bone_old")                             # radius
    vbox(lo, sx + 0.7, 0.2, 55, 98, 0.9, 1.1, "bone_old")                           # ulna
    limb(lo, sx, 0, 97, 57, 2.6, 1.0, 1.8, "skin_dark", n=5, dz=0.8)              # shrunken skin between bones
    vbox(lo, sx, -0.6, 64, 92, 0.6, 0.6, "tendon", 0, [0, 0, 3 * s], [sx, 92, 0])
    vbox(lo, sx, 0, 53, 56, 2.6, 2.2, "bone")                                       # wrist
    h = bone(f"{side}Hand", lo, [sx, 54.5, 0], rot_hand)
    vbox(h, sx, -0.2, 46, 54, 3.6, 1.4, "skin")                                     # palm
    for j, fx in enumerate([-1.35, -0.45, 0.45, 1.35]):
        vbox(h, sx + fx, -0.9, 47, 53.5, 0.55, 0.5, "tendon")                       # tendons on the back of hand
        L = [7, 6, 4.5] if j in (1, 2) else [6, 5, 4]
        finger(h, sx + fx * 1.1, -0.2, 46.2, L, curl - j * 2, fx * 3 * s, f"{side}Finger{j}")
    th = bone(f"{side}Thumb", h, [sx - 1.8 * s, 51, -0.6], [-28, 0, -26 * s])
    vbox(th, sx - 1.8 * s, -0.6, 45, 51.2, 0.9, 0.9, "skin")
    box(th, [sx - 1.8 * s - 0.35, 42, -0.9], [0.7, 3, 0.6], "claw")
arm("left", [-2, 0, 7], [-6, 0, -2], [-4, 0, 2], -6)
arm("right", [-16, 4, -9], [-24, 0, 4], [-14, 0, 0], -14)       # right arm reaching slightly forward

# ================= legs =================
def leg(side, rt, rs, rf):
    s = 1 if side == "left" else -1
    lx = 3.2 * s
    th = bone(f"{side}Leg", "root", [lx, HIP - 3, 0], rt)
    limb(th, lx, 0, 101, KNEE, 3.8, 2.3, 3.2, "skin", n=7)
    vbox(th, lx, 1.4, 60, 92, 1.6, 0.9, "skin_dark")                                # hamstring
    vbox(th, lx - 0.8 * s, -1.3, 62, 97, 0.6, 0.6, "tendon", 0, [0, 0, -4 * s], [lx, 97, -1.3])
    vbox(th, lx + 1.0 * s, -0.4, 64, 90, 0.6, 0.6, "tendon")
    sh = bone(f"{side}Shin", th, [lx, KNEE, 0], rs)
    vbox(sh, lx, -0.2, KNEE - 2.6, KNEE + 1.8, 3.8, 3.6, "bone", -0.1)               # knee
    vbox(sh, lx, -2.1, KNEE - 2, KNEE + 0.8, 2.2, 0.8, "bone_old")                   # kneecap
    limb(sh, lx, -0.4, KNEE - 1, 6, 2.2, 1.4, 1.9, "bone_old", n=6)                  # tibia
    vbox(sh, lx + 0.9 * s, 0.6, 9, KNEE - 2, 0.8, 0.8, "bone_old")                  # fibula
    limb(sh, lx, 0.5, KNEE - 4, 18, 2.6, 2.0, 1.0, "skin_dark", n=4)                # wasted calf
    vbox(sh, lx, 0.9, 6, 30, 0.6, 0.6, "tendon")                                    # achilles
    vbox(sh, lx, 0, 2.6, 6.4, 2.6, 2.6, "bone")                                     # ankle
    ft = bone(f"{side}Foot", sh, [lx, 3.6, 0], rf)
    box(ft, [lx - 1.5, 0, -4.5], [3, 2, 6], "skin")
    vbox(ft, lx, 2.2, 0, 2.6, 1.6, 2, "bone")                                       # heel
    for j, tx in enumerate([-1.1, 0, 1.1]):
        tb = bone(f"{side}Toe{j}", ft, [lx + tx, 1, -4.5], [-8 + 4 * j, (tx * 10) * s, 0])
        vbox(tb, lx + tx, -6.5, 0.2, 1.4, 0.9, 4, "skin_dark")
        box(tb, [lx + tx - 0.35, -0.3, -11.2], [0.7, 0.8, 2.8], "claw", 0, [18, 0, 0], [lx + tx, 0.6, -8.5])
leg("left", [-10, 0, 3], [16, 0, 0], [-6, 0, 0])      # knee bent, weight shifted
leg("right", [2, 6, -3], [4, 0, 0], [-6, 0, 0])

# ================= box-UV packing =================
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
                    "visible_bounds_width": 8, "visible_bounds_height": 14, "visible_bounds_offset": [0, 6, 0]},
    "bones": bones}]}
json.dump(geo, open(os.path.join(OUT, "bellhollow.geo.json"), "w"), indent=1)

# ================= HD procedural texture =================
N = UV_W * SCALE
rng = np.random.default_rng(7)
def fbm(oct_sizes, weights):
    acc = np.zeros((N, N), np.float32)
    for sz, wt in zip(oct_sizes, weights):
        g = rng.random((sz, sz)).astype(np.float32)
        acc += wt * np.asarray(Image.fromarray(g).resize((N, N), Image.BICUBIC))
    return acc / sum(weights)
n_big = fbm([16, 32, 64], [1, .6, .3])
n_mid = fbm([64, 128, 256], [1, .7, .5])
n_fine = fbm([256, 512, 1024], [1, .8, .6])
ridge = 1 - np.abs(fbm([48, 96, 192], [1, .6, .4]) * 2 - 1)          # crack-like ridges
yy, xx = np.mgrid[0:N, 0:N].astype(np.float32)

MAT = {n: i for i, n in enumerate(["skin", "skin_dark", "tendon", "cavity", "bone", "bone_old", "claw", "bell",
                                     "bell_rim", "crack", "iron", "rope", "skull", "socket", "tooth", "maw", "ember"])}
mid = np.full((N, N), -1, np.int16); tv = np.zeros((N, N), np.float32); edge = np.full((N, N), 99, np.float32)
side = np.zeros((N, N), np.int8)                     # 1 = side face, 2 = top/bottom
for bn, c, mat in cubes:
    w, h, d = c["size"]; u, v = c["uv"]
    faces = [(u + d, v, w, d, 2), (u + d + w, v, w, d, 2), (u, v + d, d, h, 1),
             (u + d, v + d, w, h, 1), (u + d + w, v + d, d, h, 1), (u + 2 * d + w, v + d, w, h, 1)]
    for fx, fy, fw, fh, kind in faces:
        if fw == 0 or fh == 0: continue
        X0, Y0, X1, Y1 = fx * SCALE, fy * SCALE, (fx + fw) * SCALE, (fy + fh) * SCALE
        mid[Y0:Y1, X0:X1] = MAT[mat]; side[Y0:Y1, X0:X1] = kind
        ly, lx = np.mgrid[0:Y1 - Y0, 0:X1 - X0]
        tv[Y0:Y1, X0:X1] = ly / max(Y1 - Y0 - 1, 1)
        edge[Y0:Y1, X0:X1] = np.minimum(np.minimum(lx, X1 - X0 - 1 - lx), np.minimum(ly, Y1 - Y0 - 1 - ly))

def lerp(a, b, t): return a + (b - a) * t[..., None]
col = np.zeros((N, N, 3), np.float32)
def paint(name, rgb):
    m = mid == MAT[name]; col[m] = np.asarray(rgb, np.float32)[m] if np.ndim(rgb) == 3 else rgb
C = lambda *v: np.array(v, np.float32)

# mummified skin: leathery, vertical dried fibres, deep cracks, rot blotches, raw patches
fib = (np.sin(xx * 1.9 + n_mid * 14) * 0.5 + 0.5) ** 3
skin = lerp(C(70, 44, 36), C(138, 98, 78), n_big * 0.9 + n_fine * 0.25)
skin = skin * (1 - 0.28 * fib[..., None]) * (1 - 0.35 * tv[..., None] * (side == 1)[..., None])
skin = np.where((ridge > 0.93)[..., None], skin * 0.35, skin)                      # cracks
skin = np.where((n_mid > 0.68)[..., None], lerp(skin, C(48, 26, 24), np.clip((n_mid - .68) * 6, 0, 1)), skin)  # rot
skin = np.where(((n_big < 0.28) & (n_fine > 0.55))[..., None], lerp(skin, C(132, 46, 40), (n_fine - .55) * 3), skin)  # raw flesh
skin = skin + (ridge > 0.85)[..., None] * (ridge <= 0.93)[..., None] * 10        # raised highlights
paint("skin", skin)
paint("skin_dark", skin * 0.62 + C(4, -2, -2))
paint("tendon", lerp(C(120, 70, 58), C(176, 130, 104), fib * 0.8 + n_fine * 0.2))
paint("cavity", lerp(C(10, 5, 5), C(46, 16, 14), n_mid))
paint("maw", lerp(C(28, 6, 8), C(96, 22, 22), n_mid ** 2) + (n_fine > 0.75)[..., None] * C(60, 30, 26))  # wet glints
# bone: ivory, stained, pitted, darker toward joint ends
bone_c = lerp(C(120, 104, 80), C(206, 190, 160), n_mid * 0.7 + n_fine * 0.3)
bone_c *= (1 - 0.25 * np.abs(tv - 0.5)[..., None] * 2 * (side == 1)[..., None])
bone_c = np.where((n_fine < 0.22)[..., None], bone_c * 0.55, bone_c)
bone_c = np.where((ridge > 0.95)[..., None], bone_c * 0.45, bone_c)
bone_c = np.where((n_big > 0.72)[..., None], lerp(bone_c, C(92, 40, 30), (n_big - .72) * 3), bone_c)   # old blood
paint("bone", bone_c); paint("bone_old", bone_c * C(0.8, 0.76, 0.7)); paint("skull", bone_c * 1.05)
paint("tooth", lerp(C(150, 130, 90), C(214, 200, 160), 1 - tv) * (1 - 0.3 * (n_fine < .3))[..., None])
paint("claw", lerp(C(14, 10, 10), C(60, 44, 36), n_fine * (1 - tv)))
paint("socket", C(6, 2, 2)); paint("ember", C(170, 40, 24))
# bronze bell: heavy rust, verdigris, rust runs dripping down
drip = np.clip((np.sin(xx * 0.9 + n_big * 9) * 0.5 + 0.5) ** 6 * 1.4 * tv, 0, 1)
bell = lerp(C(84, 58, 34), C(150, 104, 56), n_fine)
bell = lerp(bell, C(118, 52, 20), np.clip((n_mid - 0.45) * 2.5, 0, 1))
bell = lerp(bell, C(64, 98, 82), np.clip((n_big - 0.62) * 4, 0, 1) * (n_fine > 0.4))
bell = lerp(bell, C(60, 24, 12), drip)
bell = np.where((ridge > 0.94)[..., None], bell * 0.4, bell)
paint("bell", bell); paint("bell_rim", bell * 0.72)
paint("crack", lerp(C(8, 4, 4), C(40, 20, 16), n_fine))
paint("iron", lerp(C(30, 26, 24), C(86, 60, 44), n_mid))
paint("rope", lerp(C(60, 48, 32), C(122, 100, 70), (np.sin((xx + yy) * 1.6) * .5 + .5) * .6 + n_fine * .4))
col *= np.where(edge < 2, 0.7, np.where(edge < 4, 0.85, 1.0))[..., None]           # baked occlusion at seams
col *= (0.9 + 0.2 * n_fine)[..., None]
alpha = np.where(mid >= 0, 255, 0).astype(np.uint8)
img = np.dstack([np.clip(col, 0, 255).astype(np.uint8), alpha])
Image.fromarray(img, "RGBA").save(os.path.join(OUT, "bellhollow.png"))
print("cubes:", len(cubes), "bones:", len(bones), "uv rows used:", y + shelf)
