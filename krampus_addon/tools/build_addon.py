"""Assembles the Krampus add-on: animations, animation controllers, client entity, sounds,
behaviour (state machine on synced entity properties), spawn rules, loot, packs and .mcaddon.
Runs a full validation pass before writing the archives.
usage: python3 tools/build_addon.py   (after build_geo.py out && build_sounds.py out/sounds)"""
import json, math, os, re, shutil, sys, uuid, zipfile
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
from render import Model

NS = "kr:krampus"; P = "kr"
VER = [1, 0, 0]; ENGINE = [1, 21, 0]
U = {k: str(uuid.uuid5(uuid.NAMESPACE_URL, "krampus-addon-" + k)) for k in ("rp", "rp_mod", "bp", "bp_mod")}
SRC, BUILD, DIST = "out", "build", "dist"
RP, BP = f"{BUILD}/Krampus_RP", f"{BUILD}/Krampus_BP"
shutil.rmtree(BUILD, ignore_errors=True); os.makedirs(DIST, exist_ok=True)
EYES = json.load(open(f"{SRC}/eyes.json"))
NE = len(EYES)

def w(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False))

# ---------------------------------------------------------------- Molang helpers
def sn(speed, amp, ph=0, t="q.life_time", off=0):
    s = f"math.sin({t} * {speed} + {ph}) * {amp}"
    return f"{off} + {s}" if off else s
def cs(speed, amp, ph=0, t="q.life_time"): return f"math.cos({t} * {speed} + {ph}) * {amp}"
def burst(speed, sharp=10): return f"math.pow(math.max(0, math.sin(q.life_time * {speed})), {sharp})"
def rnd_step(rate, k, ph=0): return f"math.sin(math.floor(q.life_time * {rate} + {ph}) * {k})"
def add(*xs): return " + ".join(f"({x})" for x in xs if x not in (0, "0", None))
def kf(**frames):
    """keyframes: kf(t0_0=[..], t0_5=[..]) -> {"0.0": [..], "0.5": [..]}"""
    return {k[1:].replace("_", "."): v for k, v in frames.items()}
def K(d): return {f"{t:g}" if t != int(t) else f"{t:.1f}": v for t, v in d.items()}

FINGERS = lambda side: [f"{side}Finger{j}_{k}" for j in range(4) for k in range(3)]
HAT = ["hat", "hat1", "hat2", "hat3", "hat4", "pompom"]
TONGUE = ["tongue0", "tongue1", "tongue2", "tongue3"]

# ---------------------------------------------------------------- crouch / enraged leg FK (keep hooves on the ground)
model = Model(f"{SRC}/krampus.geo.json", f"{SRC}/krampus.png")
def ground_offset(pose):
    lo = []
    for b in ("leftHoof", "rightHoof"):
        M = model.matrices(pose)[b]
        for c in model.B[b]["cubes"]:
            o = np.array(c["origin"]); s = np.array(c["size"])
            for i in (0, 1):
                for j in (0, 1):
                    for k in (0, 1):
                        lo.append((M @ np.append(o + s * np.array([i, j, k]), 1))[1])
    return min(lo)
G0 = ground_offset({})
CROUCH_LEGS = {"leftLeg": [-30, 0, 0], "rightLeg": [-24, 0, 0], "leftShin": [38, 0, 0], "rightShin": [34, 0, 0],
               "leftCannon": [-16, 0, 0], "rightCannon": [-18, 0, 0], "leftHoof": [6, 0, 0], "rightHoof": [8, 0, 0]}
ENRAGED_LEGS = {"leftLeg": [-12, 0, 0], "rightLeg": [-10, 0, 0], "leftShin": [14, 0, 0], "rightShin": [14, 0, 0],
                "leftCannon": [-4, 0, 0], "rightCannon": [-4, 0, 0]}
def drop_for(legs):
    pose = {b: {"rotation": r} for b, r in legs.items()}
    return round(G0 - ground_offset(pose), 2)
CROUCH_Y = drop_for(CROUCH_LEGS); ENRAGED_Y = drop_for(ENRAGED_LEGS)

# ================================================================ ANIMATIONS
A = {}
T_ = "q.life_time"

# ---------- idle ----------
idle = {
    "root": {"position": [0, sn(40, 0.4), 0]},
    "waist": {"rotation": [sn(40, 1.5), sn(9, 7), add(sn(12, 4), sn(4.3, 2))]},               # slow posture shifts
    "leftLeg": {"rotation": [sn(12, 3, 90), 0, sn(12, 2.5)]}, "rightLeg": {"rotation": [sn(12, -3, 90), 0, sn(12, 2.5)]},
    "leftShin": {"rotation": [f"math.max(0, {sn(12, 6)})", 0, 0]}, "rightShin": {"rotation": [f"math.max(0, {sn(12, -6)})", 0, 0]},
    "chest": {"rotation": [sn(40, 3.5, 30), sn(11, 6), sn(9, 3)]},                               # breathing
    "neck": {"rotation": [sn(23, 5), add(sn(11, 14), f"{rnd_step(0.25, 77)} * 18"), sn(9, 7)]},
    "head": {"rotation": [sn(17, 3, 40), sn(13, 6, 20), add(sn(7, 5), f"{burst(31, 30)} * {sn(900, 6)}")]},  # twitches
    "jaw": {"rotation": [add(sn(40, 3), f"{burst(13, 20)} * 14"), 0, 0]},
    "rightArm": {"rotation": [sn(20, 7, 120), sn(14, 5), sn(25, 4, 60)]},
    "rightForearm": {"rotation": [sn(26, 8, 40), 0, 0]},
    "leftArm": {"rotation": [sn(20, 4), 0, sn(25, 2.5)]},
    "leftForearm": {"rotation": [sn(22, 5, 70), 0, 0]},
    "sack": {"rotation": [sn(35, 6), 0, sn(28, 5, 50)]},
    "sackBody": {"rotation": [sn(35, 2, -60), 0, sn(28, 2, -20)]},
    "sackLump": {"position": [f"{burst(47, 12)} * 1.6", f"{burst(47, 12)} * 1.0", f"{burst(29, 16)} * -1.4"],
                 "rotation": [0, 0, f"{burst(47, 12)} * 15"]},                                 # something struggling inside
    "beltBells": {"rotation": [sn(60, 2), 0, sn(45, 3)]},
}
for i, b in enumerate(HAT[1:]): idle[b] = {"rotation": [sn(30, 1 + i, -25 * i), 0, sn(22, 1.5 + i, -30 * i)]}
for i, b in enumerate(TONGUE): idle[b] = {"rotation": [sn(50, 3 + 2 * i, -40 * i), 0, sn(37, 4 + 2 * i, -35 * i)]}
for j in range(4): idle[f"rightFinger{j}_0"] = {"rotation": [add(sn(55, 4, j * 50), f"{burst(19 + j, 18)} * -15"), 0, 0]}
A["animation.krampus.idle"] = {"loop": True, "animation_length": 12.0, "bones": idle,
    "sound_effects": {"0.4": {"effect": "breath"}, "8.5": {"effect": "sack"}}}

# ---------- eyes ----------
def eye_anim(mode):
    bones = {}
    for i, e in enumerate(EYES):
        a1, a2, r = 31 + 7 * i, 23 + 5 * i, 0.35 + 0.11 * i
        blink = f"1 - {burst(17 + 3.7 * i, 60)} * 0.9"
        if mode == "wander":
            rx = add(sn(a1, 6, i * 40), f"{rnd_step(r, 57 + i, i)} * 16")
            ry = add(sn(a2, 8, i * 70), f"{rnd_step(r * 0.8, 91 + i, i * 2)} * 24")
            sc = [1, blink, 1]
        elif mode == "focus":                      # converge toward the head's front (the target)
            fx = max(-38, min(38, e["elev"])); fy = max(-42, min(42, -e["yaw"]))
            if abs(e["yaw"]) > 120: fy = 40 * (1 if e["yaw"] < 0 else -1)
            rx = add(fx, sn(600 + 40 * i, 1.2)); ry = add(fy, sn(530 + 30 * i, 1.2))
            sc = [f"1.12 + {sn(200 + 20 * i, 0.04)}"] * 3
        elif mode == "frantic":
            rx = add(f"{rnd_step(4 + 0.7 * i, 63 + i)} * 30", sn(1100 + 50 * i, 2))
            ry = add(f"{rnd_step(3.3 + 0.6 * i, 37 + i, 0.5)} * 40", sn(900 + 40 * i, 2))
            sc = [f"1.18 + {sn(380 + 33 * i, 0.1)}"] * 3
        else:                                      # scan: wide slow sweeps, slightly out of sync
            rx = add(sn(31, 14, i * 25), f"{rnd_step(0.6, 13 + i)} * 6")
            ry = add(sn(42, 38, i * 18), f"{rnd_step(0.5, 29 + i)} * 8")
            sc = [1, f"1 - {burst(11 + 2 * i, 60)} * 0.9", 1]
        bones[f"eye{i}"] = {"rotation": [rx, ry, 0], "scale": sc}
    return {"loop": True, "bones": bones}
for m in ("wander", "focus", "frantic", "scan"): A[f"animation.krampus.eyes_{m}"] = eye_anim(m)

# ---------- look at target (neck + head share it) ----------
A["animation.krampus.look"] = {"loop": True, "bones": {
    "neck": {"rotation": ["q.target_x_rotation * 0.35", "q.target_y_rotation * 0.45", 0]},
    "head": {"rotation": ["q.target_x_rotation * 0.45", "q.target_y_rotation * 0.55", 0]}}}

# ---------- walk: heavy, slow, digitigrade gait (2 s cycle, driven by real movement speed) ----------
W = "q.anim_time * 180"
def gait(amp_leg, amp_shin, amp_can, ph="0", t=W):
    return {"leg": f"-math.sin({t} + {ph}) * {amp_leg}", "shin": f"math.max(0, math.cos({t} + {ph})) * {amp_shin}",
            "can": f"-math.max(0, math.cos({t} + {ph})) * {amp_can}", "hoof": f"math.sin({t} + {ph} + 60) * 10"}
gl, gr = gait(18, 22, 16, "0"), gait(18, 22, 16, "180")
walk = {
    "leftLeg": {"rotation": [gl["leg"], 0, 0]}, "rightLeg": {"rotation": [gr["leg"], 0, 0]},
    "leftShin": {"rotation": [gl["shin"], 0, 0]}, "rightShin": {"rotation": [gr["shin"], 0, 0]},
    "leftCannon": {"rotation": [gl["can"], 0, 0]}, "rightCannon": {"rotation": [gr["can"], 0, 0]},
    "leftHoof": {"rotation": [gl["hoof"], 0, 0]}, "rightHoof": {"rotation": [gr["hoof"], 0, 0]},
    "root": {"position": [f"math.sin({W}) * 0.8", f"-math.abs(math.cos({W})) * 1.8 + 0.9", 0]},
    "waist": {"rotation": [f"3 + math.sin({W} * 2) * 1.5", f"math.sin({W}) * 6", f"math.sin({W} + 90) * 3"]},
    "chest": {"rotation": [f"math.sin({W} * 2 + 40) * 2", f"-math.sin({W}) * 7", f"-math.sin({W} + 90) * 2.5"]},
    "neck": {"rotation": [f"math.sin({W} * 2 + 80) * -1.5", f"math.sin({W}) * 3", 0]},
    "head": {"rotation": [f"math.sin({W} * 2 + 120) * -2", f"math.sin({W}) * 2.5", f"math.sin({W} + 90) * 2"]},
    "rightArm": {"rotation": [f"math.sin({W}) * 15", 0, f"math.abs(math.sin({W})) * -2"]},
    "rightForearm": {"rotation": [f"-math.abs(math.sin({W} + 30)) * 9 - 3", 0, 0]},
    "leftArm": {"rotation": [f"-math.sin({W}) * 6", 0, 0]},
    "sack": {"rotation": [f"math.sin({W} - 50) * 10", 0, f"math.sin({W} * 2 + 40) * 4"]},
    "sackBody": {"rotation": [f"math.sin({W} - 100) * 7", 0, f"math.sin({W} * 2 - 10) * 4"]},
    "coatFrontL": {"rotation": [f"-math.sin({W}) * 10 - 2", 0, 0]}, "coatFrontR": {"rotation": [f"math.sin({W}) * 10 - 2", 0, 0]},
    "coatBack": {"rotation": [f"math.abs(math.sin({W} - 30)) * 5 + 2", 0, 0]},
    "coatSideL": {"rotation": [0, 0, f"math.sin({W} + 60) * 5"]}, "coatSideR": {"rotation": [0, 0, f"math.sin({W} + 60) * 5"]},
    "beltBells": {"rotation": [f"math.sin({W} * 4) * 8", 0, f"math.sin({W} * 2) * 10"]},
    "chestChain": {"rotation": [0, 0, f"math.sin({W} * 2) * 3"]},
}
for i, b in enumerate(HAT[1:]): walk[b] = {"rotation": [f"math.sin({W} * 2 - {40 + 30 * i}) * {2 + i}", 0, f"math.sin({W} - {40 + 40 * i}) * {3 + 2 * i}"]}
for i, b in enumerate(TONGUE): walk[b] = {"rotation": [f"math.sin({W} * 2 - {30 * i}) * {4 + 2 * i}", 0, f"math.sin({W} - {40 * i}) * {5 + 3 * i}"]}
A["animation.krampus.walk"] = {"loop": True, "animation_length": 2.0,
    "anim_time_update": "q.anim_time + q.delta_time * math.clamp(q.modified_move_speed * 2.4, 0.35, 1.6)",
    "bones": walk, "sound_effects": {"0.0": {"effect": "step"}, "1.0": {"effect": "step"}}}

# ---------- run: aggressive, long strides, leaning, everything trailing with momentum ----------
R_ = "q.anim_time * 360"
rl, rr = gait(34, 34, 24, "0", R_), gait(34, 34, 24, "180", R_)
run = {
    "leftLeg": {"rotation": [rl["leg"], 0, 0]}, "rightLeg": {"rotation": [rr["leg"], 0, 0]},
    "leftShin": {"rotation": [rl["shin"], 0, 0]}, "rightShin": {"rotation": [rr["shin"], 0, 0]},
    "leftCannon": {"rotation": [rl["can"], 0, 0]}, "rightCannon": {"rotation": [rr["can"], 0, 0]},
    "leftHoof": {"rotation": [rl["hoof"], 0, 0]}, "rightHoof": {"rotation": [rr["hoof"], 0, 0]},
    "root": {"position": [0, f"math.abs(math.sin({R_})) * 3 - 2.4", 0]},
    "waist": {"rotation": [f"16 + math.sin({R_} * 2) * 3", f"math.sin({R_}) * 9", f"math.sin({R_} + 90) * 4"]},
    "chest": {"rotation": [f"6 + math.sin({R_} * 2 + 60) * 3", f"-math.sin({R_}) * 12", 0]},
    "neck": {"rotation": [4, f"math.sin({R_}) * 4", 0]},
    "head": {"rotation": [f"-20 + math.sin({R_} * 2 + 90) * 3", f"-math.sin({R_}) * 3", 0]},
    "jaw": {"rotation": [f"10 + math.sin({R_} * 2) * 6", 0, 0]},
    "rightArm": {"rotation": [f"math.sin({R_}) * 42 - 12", 0, -6]},
    "rightForearm": {"rotation": [f"-30 - math.sin({R_}) * 16", 0, 0]},
    "leftArm": {"rotation": [f"-math.sin({R_}) * 12 - 22", 0, 10]},                    # sack hauled up off the ground
    "leftForearm": {"rotation": [-32, 0, 0]},
    "sack": {"rotation": [f"62 + math.sin({R_} - 70) * 18", 0, f"math.sin({R_} * 2) * 10"]},   # counter-rotated: hangs with gravity
    "sackBody": {"rotation": [f"math.sin({R_} - 130) * 14", 0, f"math.sin({R_} * 2 - 40) * 9"]},
    "coatBack": {"rotation": [f"16 + math.sin({R_} * 2) * 7", 0, 0]},
    "coatFrontL": {"rotation": [f"-math.sin({R_}) * 20 + 4", 0, 0]}, "coatFrontR": {"rotation": [f"math.sin({R_}) * 20 + 4", 0, 0]},
    "coatSideL": {"rotation": [10, 0, f"math.sin({R_} + 60) * 9"]}, "coatSideR": {"rotation": [10, 0, f"math.sin({R_} + 60) * -9"]},
    "beltBells": {"rotation": [f"math.sin({R_} * 4) * 18", 0, f"math.sin({R_} * 2) * 20"]},
    "hat": {"rotation": [f"-10 + math.sin({R_} * 2) * 3", 0, 0]},
}
for i, b in enumerate(HAT[1:]): run[b] = {"rotation": [f"-{8 + 2 * i} + math.sin({R_} * 2 - {50 * i}) * {3 + i}", 0, f"math.sin({R_} - {50 * i}) * {5 + 3 * i}"]}
for i, b in enumerate(TONGUE): run[b] = {"rotation": [f"{18 - 4 * i} + math.sin({R_} * 2 - {40 * i}) * {8 + 3 * i}", 0, f"math.sin({R_} - {40 * i}) * {8 + 3 * i}"]}
A["animation.krampus.run"] = {"loop": True, "animation_length": 1.0,
    "anim_time_update": "q.anim_time + q.delta_time * math.clamp(q.modified_move_speed * 1.7, 0.6, 2.2)",
    "bones": run, "sound_effects": {"0.0": {"effect": "step"}, "0.5": {"effect": "step"}}}

# ---------- hunting overlay: unique predatory movements on top of the run ----------
hunt = {
    "neck": {"rotation": [6, 0, add(10, f"{burst(70, 10)} * {sn(400, 14)}")]},               # cocked head, twitch bursts
    "head": {"rotation": [-6, 0, add(6, f"{burst(53, 14)} * {sn(520, 10)}")]},
    "jaw": {"rotation": [add(8, sn(900, 4)), 0, 0]},                                           # chattering teeth
    "rightArm": {"rotation": [-22, 0, -8]},                                                    # clawed hand reaching ahead
    "rightHand": {"rotation": [-15, 0, 0]},
    "sackLump": {"position": [f"{burst(90, 6)} * 2", 0, f"{burst(61, 6)} * -2"], "rotation": [0, 0, f"{burst(90, 6)} * 25"]},
}
for j in range(4):
    for k in range(3): hunt[f"rightFinger{j}_{k}"] = {"rotation": [sn(280, 10, j * 45 + k * 30), 0, 0]}
A["animation.krampus.hunt"] = {"loop": True, "animation_length": 7.0, "bones": hunt,
    "sound_effects": {"0.0": {"effect": "hunt"}}}

# ---------- crouch: low stalking posture, head pushed forward, scanning ----------
crouch = {b: {"rotation": r} for b, r in CROUCH_LEGS.items()}
crouch.update({
    "root": {"position": [0, f"{CROUCH_Y}", 0]},
    "waist": {"rotation": [24, 0, 0]}, "body": {"rotation": [8, 0, 0]}, "chest": {"rotation": [add(8, sn(40, 1.5)), 0, 0]},
    "neck": {"rotation": [18, sn(24, 34), 0]},
    "head": {"rotation": [-38, sn(24, 18, -35), sn(31, 6)]},
    "rightArm": {"rotation": [-34, 0, -4]}, "rightForearm": {"rotation": [-18, 0, 0]},
    "leftArm": {"rotation": [-28, 0, 4]}, "leftForearm": {"rotation": [-10, 0, 0]},
    "sack": {"rotation": [add(26, sn(30, 3)), 0, 0]},
    "coatBack": {"rotation": [-20, 0, 0]}, "coatFrontL": {"rotation": [-30, 0, 0]}, "coatFrontR": {"rotation": [-30, 0, 0]},
    "hat": {"rotation": [8, 0, 0]}, "hat1": {"rotation": [10, 0, 0]},
})
A["animation.krampus.crouch"] = {"loop": True, "animation_length": 10.0, "bones": crouch,
    "sound_effects": {"1.0": {"effect": "breath"}}}

# ---------- detection (one-shot, 2.0 s) ----------
det = {
    "chest": {"rotation": K({0: [0, 0, 0], 0.12: [-12, 0, 0], 0.4: [8, 0, 0], 1.3: [7, 0, 0], 2.0: [0, 0, 0]})},
    "waist": {"rotation": K({0: [0, 0, 0], 0.12: [-4, 0, 0], 0.4: [5, 0, 0], 2.0: [0, 0, 0]})},
    "neck": {"rotation": K({0: [0, 0, 0], 0.12: [-14, 0, 0], 0.4: [12, 0, 16], 0.8: [10, 0, -8], 1.3: [10, 0, 12], 2.0: [3, 0, 0]})},
    "head": {"rotation": K({0: [0, 0, 0], 0.12: [0, 22, 0], 0.28: [0, -12, 0], 0.45: [0, 4, 0], 0.6: [0, 0, 0], 2.0: [0, 0, 0]})},
    "jaw": {"rotation": K({0: [0, 0, 0], 0.5: [4, 0, 0], 0.7: [34, 0, 0], 1.4: [30, 0, 0], 1.8: [2, 0, 0]})},
    "tongue0": {"rotation": K({0: [0, 0, 0], 0.7: [-28, 0, 0], 1.0: [-10, 0, 10], 1.4: [-24, 0, -8], 2.0: [0, 0, 0]})},
    "tongue1": {"rotation": K({0: [0, 0, 0], 0.8: [20, 0, 15], 1.1: [-15, 0, -15], 1.5: [10, 0, 10], 2.0: [0, 0, 0]})},
    "rightArm": {"rotation": K({0: [0, 0, 0], 0.15: [-8, 0, -24], 0.6: [-14, 0, -10], 2.0: [0, 0, 0]})},
    "leftArm": {"rotation": K({0: [0, 0, 0], 0.15: [-4, 0, 12], 0.6: [0, 0, 4], 2.0: [0, 0, 0]})},
    "sack": {"rotation": K({0: [0, 0, 0], 0.15: [16, 0, -6], 0.5: [-12, 0, 5], 1.0: [6, 0, -2], 1.5: [-2, 0, 0], 2.0: [0, 0, 0]})},
    "hat": {"rotation": K({0: [0, 0, 0], 0.15: [-6, 0, -10], 0.5: [4, 0, 8], 1.0: [0, 0, -3], 2.0: [0, 0, 0]})},
    "beltBells": {"rotation": K({0: [0, 0, 0], 0.1: [20, 0, 25], 0.3: [-20, 0, -25], 0.5: [12, 0, 15], 0.8: [0, 0, 0]})},
}
for j in range(4): det[f"rightFinger{j}_0"] = {"rotation": K({0: [0, 0, 0], 0.15: [22, 0, (j - 1.5) * -8], 0.6: [10, 0, 0], 2.0: [0, 0, 0]})}
for i in range(NE): det[f"eye{i}"] = {"scale": K({0: [1, 1, 1], 0.15: [1.4, 1.4, 1.4], 0.5: [1.15, 1.15, 1.15], 2.0: [1, 1, 1]})}
A["animation.krampus.detect"] = {"loop": False, "animation_length": 2.0, "bones": det,
    "sound_effects": {"0.05": {"effect": "detect"}}}

# ---------- roar (one-shot, 2.4 s) ----------
TREM = lambda base, a=1.4: f"{base} + math.sin(q.life_time * 1500) * {a}"
roar = {
    "waist": {"rotation": K({0: [0, 0, 0], 0.45: [-6, 0, 0], 0.62: [8, 0, 0], 1.8: [8, 0, 0], 2.4: [0, 0, 0]})},
    "chest": {"rotation": K({0: [0, 0, 0], 0.45: [-16, 0, 0], 0.62: [14, 0, 0], 1.0: [TREM(13), 0, 0], 1.8: [TREM(12), 0, 0], 2.4: [0, 0, 0]})},
    "neck": {"rotation": K({0: [0, 0, 0], 0.45: [-22, 0, 0], 0.62: [16, 0, 0], 1.2: [TREM(14, 2), 0, 6], 1.8: [14, 0, -4], 2.4: [0, 0, 0]})},
    "head": {"rotation": K({0: [0, 0, 0], 0.45: [-14, 0, 0], 0.62: [-12, 0, 0], 1.8: [-10, 0, 0], 2.4: [0, 0, 0]})},
    "jaw": {"rotation": K({0: [0, 0, 0], 0.45: [6, 0, 0], 0.62: [48, 0, 0], 1.8: [TREM(44, 3), 0, 0], 2.2: [0, 0, 0]})},
    "tongue0": {"rotation": K({0: [0, 0, 0], 0.62: [-42, 0, 0], 1.8: [-40, 0, 0], 2.4: [0, 0, 0]})},
    "tongue1": {"rotation": [sn(900, 22), 0, sn(700, 16)]}, "tongue2": {"rotation": [sn(800, 18, 60), 0, sn(650, 14, 30)]},
    "rightArm": {"rotation": K({0: [0, 0, 0], 0.45: [-20, 0, -10], 0.62: [-40, 0, -46], 1.8: [-38, 0, -42], 2.4: [0, 0, 0]})},
    "leftArm": {"rotation": K({0: [0, 0, 0], 0.45: [-12, 0, 8], 0.62: [-26, 0, 32], 1.8: [-24, 0, 30], 2.4: [0, 0, 0]})},
    "rightForearm": {"rotation": K({0: [0, 0, 0], 0.62: [-30, 0, 0], 1.8: [-28, 0, 0], 2.4: [0, 0, 0]})},
    "sack": {"rotation": K({0: [0, 0, 0], 0.62: [-26, 0, 10], 1.2: [16, 0, -6], 1.8: [-8, 0, 3], 2.4: [0, 0, 0]})},
    "leftLeg": {"rotation": K({0: [0, 0, 0], 0.62: [-8, 0, 3], 1.8: [-8, 0, 3], 2.4: [0, 0, 0]})},
    "rightLeg": {"rotation": K({0: [0, 0, 0], 0.62: [6, 0, -3], 1.8: [6, 0, -3], 2.4: [0, 0, 0]})},
    "hat": {"rotation": K({0: [0, 0, 0], 0.45: [-10, 0, 0], 0.62: [18, 0, 6], 1.8: [14, 0, 4], 2.4: [0, 0, 0]})},
    "beltBells": {"rotation": [sn(1300, 14), 0, sn(1100, 18)]},
}
for i, b in enumerate(HAT[1:]): roar[b] = {"rotation": [sn(600, 6 + 2 * i, -40 * i), 0, sn(500, 6 + 2 * i, -30 * i)]}
for j in range(4):
    roar[f"rightFinger{j}_0"] = {"rotation": K({0: [0, 0, 0], 0.62: [30, 0, (j - 1.5) * -10], 1.8: [28, 0, (j - 1.5) * -10], 2.4: [0, 0, 0]})}
for i in range(NE): roar[f"eye{i}"] = {"scale": K({0: [1, 1, 1], 0.6: [1.3, 1.3, 1.3], 1.8: [1.25, 1.25, 1.25], 2.4: [1, 1, 1]})}
A["animation.krampus.roar"] = {"loop": False, "animation_length": 2.4, "bones": roar,
    "sound_effects": {"0.45": {"effect": "roar"}}}

# ---------- injured flinch (one-shot, 0.6 s) ----------
inj = {
    "chest": {"rotation": K({0: [0, 0, 0], 0.08: [-14, 6, 0], 0.3: [4, 0, 0], 0.6: [0, 0, 0]})},
    "neck": {"rotation": K({0: [0, 0, 0], 0.08: [-6, 0, 14], 0.35: [2, 0, -4], 0.6: [0, 0, 0]})},
    "head": {"rotation": K({0: [0, 0, 0], 0.08: [0, -16, 0], 0.35: [0, 4, 0], 0.6: [0, 0, 0]})},
    "jaw": {"rotation": K({0: [0, 0, 0], 0.1: [24, 0, 0], 0.45: [4, 0, 0]})},
    "rightArm": {"rotation": K({0: [0, 0, 0], 0.08: [-18, 0, -12], 0.6: [0, 0, 0]})},
    "leftArm": {"rotation": K({0: [0, 0, 0], 0.08: [-6, 0, 10], 0.6: [0, 0, 0]})},
    "sack": {"rotation": K({0: [0, 0, 0], 0.1: [14, 0, -8], 0.35: [-6, 0, 3], 0.6: [0, 0, 0]})},
}
for i in range(NE): inj[f"eye{i}"] = {"scale": K({0: [1, 1, 1], 0.08: [1.1, 0.3, 1.1], 0.4: [1, 1, 1]})}
A["animation.krampus.injured"] = {"loop": False, "animation_length": 0.6, "bones": inj,
    "sound_effects": {"0.0": {"effect": "injured"}}}

# ---------- half-health transformation (one-shot, 3.2 s) ----------
spasm = {0: 0, 0.15: -12, 0.3: 10, 0.42: -8, 0.55: 14, 0.7: -6, 0.85: 16, 1.0: -10, 1.2: 18, 1.35: -20, 1.5: 16, 2.6: 14, 3.2: 8}
roll = {0: 0, 0.2: 30, 0.45: -28, 0.7: 35, 0.95: -20, 1.2: 0, 3.2: 0}
tr = {
    "root": {"position": K({0: [0, 0, 0], 1.2: [0, -6, 0], 1.35: [0, 1.5, 0], 1.6: [0, -2, 0], 3.2: [0, ENRAGED_Y, 0]})},
    "chest": {"rotation": K({t: [v, 0, v * 0.3] for t, v in spasm.items()})},
    "body": {"rotation": K({t: [v * 0.5, 0, -v * 0.2] for t, v in spasm.items()})},
    "neck": {"rotation": K({t: [abs(v) * 0.3, 0, v] for t, v in roll.items()})},
    "head": {"rotation": K({0: [0, 0, 0], 0.3: [0, 60, 0], 0.6: [0, -50, 0], 0.9: [10, 80, 0], 1.2: [0, 0, 0], 1.35: [-18, 0, 0], 2.6: [-14, 0, 0], 3.2: [-14, 0, 0]})},
    "jaw": {"rotation": K({0: [0, 0, 0], 0.3: [20, 0, 0], 0.5: [2, 0, 0], 0.8: [25, 0, 0], 1.2: [5, 0, 0], 1.35: [50, 0, 0], 2.6: [TREM(48, 3), 0, 0], 3.2: [18, 0, 0]})},
    "rightArm": {"rotation": K({0: [0, 0, 0], 0.6: [-30, 0, 20], 1.2: [-34, 0, 24], 1.35: [-30, 0, -60], 2.6: [-28, 0, -56], 3.2: [-12, 0, -10]})},
    "leftArm": {"rotation": K({0: [0, 0, 0], 0.6: [-20, 0, -14], 1.2: [-24, 0, -16], 1.35: [-20, 0, 50], 2.6: [-18, 0, 46], 3.2: [-6, 0, 8]})},
    "rightForearm": {"rotation": K({0: [0, 0, 0], 1.2: [-50, 0, 0], 1.35: [-10, 0, 0], 3.2: [-14, 0, 0]})},
    "leftLeg": {"rotation": K({0: [0, 0, 0], 1.2: [-26, 0, 0], 1.35: [-6, 0, 4], 3.2: ENRAGED_LEGS["leftLeg"]})},
    "rightLeg": {"rotation": K({0: [0, 0, 0], 1.2: [-22, 0, 0], 1.35: [-4, 0, -4], 3.2: ENRAGED_LEGS["rightLeg"]})},
    "leftShin": {"rotation": K({0: [0, 0, 0], 1.2: [30, 0, 0], 1.35: [8, 0, 0], 3.2: ENRAGED_LEGS["leftShin"]})},
    "rightShin": {"rotation": K({0: [0, 0, 0], 1.2: [28, 0, 0], 1.35: [8, 0, 0], 3.2: ENRAGED_LEGS["rightShin"]})},
    "sack": {"rotation": K({0: [0, 0, 0], 0.3: [20, 0, 10], 0.6: [-20, 0, -8], 0.9: [24, 0, 6], 1.35: [-30, 0, 12], 1.9: [14, 0, -4], 2.6: [-6, 0, 0], 3.2: [0, 0, 0]})},
    "sackLump": {"position": [sn(1600, 1.6), sn(1300, 1.2), sn(1450, 1.4)], "rotation": [0, 0, sn(1700, 20)]},
    "hat": {"rotation": K({0: [0, 0, 0], 0.4: [10, 0, -14], 0.8: [-6, 0, 12], 1.35: [-26, 0, -6], 2.6: [-20, 0, -4], 3.2: [-6, 0, 4]})},
    "beltBells": {"rotation": [sn(1500, 16), 0, sn(1200, 22)]},
    "tongue0": {"rotation": K({0: [0, 0, 0], 1.35: [-45, 0, 0], 2.6: [-40, 0, 0], 3.2: [-10, 0, 0]})},
    "tongue1": {"rotation": [sn(1000, 25), 0, sn(800, 18)]},
}
for i, b in enumerate(HAT[1:]): tr[b] = {"rotation": [sn(700, 8 + 2 * i, -40 * i), 0, sn(560, 8 + 2 * i, -30 * i)]}
pulse = {0: 1, 0.2: 1.45, 0.4: 0.8, 0.6: 1.5, 0.8: 0.9, 1.0: 1.4, 1.2: 0.85, 1.35: 1.55, 2.6: 1.3, 3.2: 1.15}
for i in range(NE): tr[f"eye{i}"] = {"scale": K({t: [v, v, v] for t, v in pulse.items()})}
for j in range(4):
    tr[f"rightFinger{j}_0"] = {"rotation": K({0: [0, 0, 0], 1.2: [-30, 0, 0], 1.35: [32, 0, (j - 1.5) * -12], 2.6: [30, 0, (j - 1.5) * -12], 3.2: [-14, 0, 0]})}
A["animation.krampus.transform"] = {"loop": False, "animation_length": 3.2, "bones": tr,
    "sound_effects": {"0.0": {"effect": "transform"}}}

# ---------- enraged posture overlay (loop) ----------
enr = {b: {"rotation": r} for b, r in ENRAGED_LEGS.items()}
enr.update({
    "root": {"position": [0, f"{ENRAGED_Y}", 0]},
    "waist": {"rotation": [8, 0, 0]}, "chest": {"rotation": [TREM(8, 0.8), 0, 0]},
    "neck": {"rotation": [6, 0, sn(13, 6)]}, "head": {"rotation": [-14, 0, 0]},
    "jaw": {"rotation": [add(18, sn(700, 5)), 0, 0]},
    "rightArm": {"rotation": [-12, 0, -10]}, "rightForearm": {"rotation": [-14, 0, 0]},
    "leftArm": {"rotation": [-6, 0, 8]},
    "hat": {"rotation": [-6, 0, 4]},
    "sackLump": {"position": [f"{burst(120, 4)} * 2.4", 0, f"{burst(83, 4)} * -2.2"], "rotation": [0, 0, f"{burst(120, 4)} * 30"]},
})
for j in range(4):
    for k in range(3): enr[f"rightFinger{j}_{k}"] = {"rotation": [add(-12, sn(350, 6, j * 40 + k * 25)), 0, 0]}
for i, b in enumerate(TONGUE): enr[b] = {"rotation": [sn(110, 6 + 3 * i, -40 * i), 0, sn(90, 7 + 3 * i, -30 * i)]}
A["animation.krampus.enraged"] = {"loop": True, "animation_length": 9.0, "bones": enr,
    "sound_effects": {"1.2": {"effect": "breath"}}}

# ---------- head drop (one-shot, 3.0 s): the head lifts off, turns and sinks to float before the chest ----------
HD_POS = [0, -34, -16]; HD_ROT = [18, 0, 18]
hd = {
    "head": {"position": K({0: [0, 0, 0], 0.5: [0, 0, 0], 0.8: [0, 7, 0], 1.1: [0, 4, -4], 1.7: [0, -36, -17], 2.1: [0, -31, -15], 3.0: HD_POS}),
             "rotation": K({0: [0, 0, 0], 0.3: [0, 0, 14], 0.5: [0, 0, -10], 0.8: [0, 45, -10], 1.1: [-10, 90, 0], 1.7: [26, 20, 26], 2.1: [14, 0, 14], 3.0: HD_ROT})},
    "jaw": {"rotation": K({0: [0, 0, 0], 0.8: [30, 0, 0], 1.7: [40, 0, 0], 3.0: [24, 0, 0]})},
    "neck": {"rotation": K({0: [0, 0, 0], 0.5: [-10, 0, 0], 1.0: [-22, 0, 0], 3.0: [-15, 0, 0]})},
    "chest": {"rotation": K({0: [0, 0, 0], 0.5: [6, 0, 0], 0.8: [-8, 0, 0], 3.0: [4, 0, 0]})},
    "rightArm": {"rotation": K({0: [0, 0, 0], 0.8: [-70, 0, -14], 1.7: [-40, 0, -8], 3.0: [-20, 0, -6]})},
    "rightForearm": {"rotation": K({0: [0, 0, 0], 0.8: [-30, 0, 0], 3.0: [-10, 0, 0]})},
    "leftArm": {"rotation": K({0: [0, 0, 0], 0.8: [-16, 0, 14], 3.0: [-4, 0, 6]})},
    "sack": {"rotation": K({0: [0, 0, 0], 0.8: [-18, 0, 10], 1.4: [12, 0, -5], 2.2: [-4, 0, 2], 3.0: [0, 0, 0]})},
    "hat": {"rotation": K({0: [0, 0, 0], 0.8: [-16, 0, 0], 1.7: [20, 0, 10], 3.0: [10, 0, 6]})},
}
for i in range(NE): hd[f"eye{i}"] = {"scale": K({0: [1, 1, 1], 0.5: [1.3, 1.3, 1.3], 1.1: [0.9, 0.9, 0.9], 1.7: [1.35, 1.35, 1.35], 3.0: [1.15, 1.15, 1.15]})}
A["animation.krampus.head_drop"] = {"loop": False, "animation_length": 3.0, "bones": hd,
    "sound_effects": {"0.0": {"effect": "head_drop"}}}
# keeps the separated head floating for the rest of the fight
A["animation.krampus.head_float"] = {"loop": True, "bones": {
    "head": {"position": [HD_POS[0], add(HD_POS[1], sn(90, 2)), add(HD_POS[2], sn(47, 1.5))],
             "rotation": [add(HD_ROT[0], sn(70, 6)), sn(30, 25), add(HD_ROT[2], sn(53, 7))]},
    "neck": {"rotation": [add(-15, sn(60, 3)), 0, sn(41, 4)]}}}

# ---------- attack swipe (one-shot, 0.7 s) ----------
atk = {
    "rightArm": {"rotation": K({0: [0, 0, 0], 0.2: [-130, 0, -30], 0.35: [-20, 0, 10], 0.7: [0, 0, 0]})},
    "rightForearm": {"rotation": K({0: [0, 0, 0], 0.2: [-40, 0, 0], 0.35: [0, 0, 0], 0.7: [0, 0, 0]})},
    "chest": {"rotation": K({0: [0, 0, 0], 0.2: [-6, 16, 0], 0.35: [10, -20, 0], 0.7: [0, 0, 0]})},
    "neck": {"rotation": K({0: [0, 0, 0], 0.35: [12, 0, 0], 0.7: [0, 0, 0]})},
    "jaw": {"rotation": K({0: [0, 0, 0], 0.25: [38, 0, 0], 0.4: [4, 0, 0], 0.7: [0, 0, 0]})},
    "sack": {"rotation": K({0: [0, 0, 0], 0.35: [-14, 0, 8], 0.7: [0, 0, 0]})},
}
for j in range(4): atk[f"rightFinger{j}_0"] = {"rotation": K({0: [0, 0, 0], 0.2: [30, 0, (j - 1.5) * -12], 0.35: [-20, 0, 0], 0.7: [0, 0, 0]})}
A["animation.krampus.attack"] = {"loop": False, "animation_length": 0.7, "bones": atk,
    "sound_effects": {"0.2": {"effect": "hunt"}}}

w(f"{RP}/animations/krampus.animation.json", {"format_version": "1.8.0", "animations": A})

# ================================================================ ANIMATION CONTROLLERS
def S(x): return f"q.property('{P}:state') == '{x}'"
ENR = f"q.property('{P}:enraged')"
MOV = "q.modified_move_speed > 0.05"
FAST = "q.modified_move_speed > 0.6"
ONE_SHOT = ["head_drop", "transforming", "roaring", "detecting"]
raw = {   # raw condition per state, in priority order (first match wins)
    "head_drop": S("head_drop"),
    "transforming": S("transforming"),
    "roaring": S("roaring"),
    "detecting": S("detecting"),
    "injured": "q.hurt_time > 0",
    "enraged": f"{ENR} && {S('hunting')}",
    "crouching": S("crouching"),
    "hunting": S("hunting"),
    "running": f"{MOV} && {FAST}",
    "walking": MOV,
    "idle": "1.0",
}
order = list(raw)
def pred(state):
    """exclusive predicate: this state's condition and none of the higher-priority ones"""
    higher = order[:order.index(state)]
    parts = [f"({raw[state]})"] + [f"!({raw[h]})" for h in higher]
    return " && ".join(parts) if state != "idle" else " && ".join(f"!({raw[h]})" for h in higher)
STATE_ANIMS = {
    "idle": ["idle"],
    "walking": ["walk"],
    "running": ["run"],
    "crouching": ["crouch", {"walk": "math.clamp(q.modified_move_speed * 2.0, 0, 0.6)"}],
    "detecting": ["detect"],
    "hunting": [{"run": "math.clamp(q.modified_move_speed * 3.0, 0, 1)"}, {"idle": "1 - math.clamp(q.modified_move_speed * 3.0, 0, 1)"}, "hunt"],
    "roaring": ["roar"],
    "injured": ["injured"],
    "transforming": ["transform"],
    "enraged": ["enraged", {"run": "math.clamp(q.modified_move_speed * 3.0, 0, 1)"}, "hunt"],
    "head_drop": ["head_drop"],
}
BLEND = {"detecting": 0.15, "injured": 0.1, "roaring": 0.2, "transforming": 0.2, "head_drop": 0.2}
states = {}
for st in order:
    trans = []
    for tgt in order:
        if tgt == st: continue
        cond = pred(tgt)
        if st == "injured" and tgt not in ONE_SHOT:      # let the flinch finish unless something more important happens
            cond = f"({cond}) && q.all_animations_finished"
        trans.append({tgt: cond})
    states[st] = {"animations": STATE_ANIMS[st], "transitions": trans, "blend_transition": BLEND.get(st, 0.35)}
ctrl = {"format_version": "1.10.0", "animation_controllers": {
    "controller.animation.krampus.main": {"initial_state": "idle", "states": states},
    "controller.animation.krampus.eyes": {"initial_state": "wander", "states": {
        "wander": {"animations": ["eyes_wander"], "blend_transition": 0.3, "transitions": [
            {"frantic": f"{ENR} || {S('roaring')} || {S('transforming')} || {S('head_drop')}"},
            {"focus": f"{S('detecting')} || {S('hunting')}"}, {"scan": S("crouching")}]},
        "scan": {"animations": ["eyes_scan"], "blend_transition": 0.3, "transitions": [
            {"frantic": f"{ENR} || {S('roaring')} || {S('transforming')} || {S('head_drop')}"},
            {"focus": f"{S('detecting')} || {S('hunting')}"}, {"wander": f"!{S('crouching')}"}]},
        "focus": {"animations": ["eyes_focus"], "blend_transition": 0.12, "transitions": [
            {"frantic": f"{ENR} || {S('roaring')} || {S('transforming')} || {S('head_drop')}"},
            {"scan": S("crouching")}, {"wander": f"!({S('detecting')} || {S('hunting')})"}]},
        "frantic": {"animations": ["eyes_frantic"], "blend_transition": 0.2, "transitions": [
            {"focus": f"!{ENR} && ({S('detecting')} || {S('hunting')})"},
            {"scan": f"!{ENR} && {S('crouching')}"},
            {"wander": f"!{ENR} && ({S('idle')})"}]}}},
    "controller.animation.krampus.headless": {"initial_state": "attached", "states": {
        "attached": {"transitions": [{"detached": f"q.property('{P}:headless') && !{S('head_drop')}"}]},
        "detached": {"animations": ["head_float"], "blend_transition": 0.3,
                     "transitions": [{"attached": f"!q.property('{P}:headless')"}]}}},
    "controller.animation.krampus.attack": {"initial_state": "ready", "states": {
        "ready": {"transitions": [{"swipe": "v.attack_time > 0.0 && q.is_alive"}]},
        "swipe": {"animations": ["attack"], "blend_transition": 0.1,
                  "transitions": [{"ready": "q.all_animations_finished"}]}}},
}}
w(f"{RP}/animation_controllers/krampus.animation_controllers.json", ctrl)

# ================================================================ CLIENT ENTITY
anim_map = {k.split("animation.krampus.")[1]: k for k in A}
anim_map.update({"ctrl_main": "controller.animation.krampus.main", "ctrl_eyes": "controller.animation.krampus.eyes",
                 "ctrl_headless": "controller.animation.krampus.headless", "ctrl_attack": "controller.animation.krampus.attack"})
SFX = {"breath": "kr.breath", "step": "kr.step", "detect": "kr.detect", "hunt": "kr.hunt", "roar": "kr.roar",
       "transform": "kr.transform", "injured": "kr.injured", "head_drop": "kr.head_drop", "sack": "kr.sack"}
w(f"{RP}/entity/krampus.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": NS,
    "materials": {"default": "entity_alphatest"},
    "textures": {"default": "textures/entity/krampus"},
    "geometry": {"default": "geometry.krampus"},
    "animations": anim_map,
    "sound_effects": SFX,
    "scripts": {"animate": ["look", "ctrl_main", "ctrl_eyes", "ctrl_headless", "ctrl_attack"],
                "should_update_bones_and_effects_offscreen": True},
    "render_controllers": ["controller.render.default"],
    "spawn_egg": {"base_color": "#5a0d0f", "overlay_color": "#e8e1d2"}}}})

# ================================================================ SOUNDS
snd_files = sorted(f[:-4] for f in os.listdir(f"{SRC}/sounds") if f.endswith(".ogg"))
def files(prefix): return [f for f in snd_files if re.fullmatch(prefix + r"\d*", f)]
DEFS = {}
for ev, (prefix, vol, dist, pitch) in {
        "kr.breath": ("breath", 0.35, 12, [0.9, 1.05]), "kr.step": ("step", 0.7, 24, [0.85, 1.1]),
        "kr.detect": ("detect", 1.0, 48, [1, 1]), "kr.hunt": ("hunt", 0.55, 24, [0.95, 1.05]),
        "kr.roar": ("roar", 1.0, 64, [0.95, 1.0]), "kr.transform": ("transform", 1.0, 64, [1, 1]),
        "kr.injured": ("injured", 0.9, 32, [0.9, 1.1]), "kr.head_drop": ("head_drop", 1.0, 48, [1, 1]),
        "kr.sack": ("sack", 0.35, 10, [0.9, 1.1]), "kr.death": ("death", 1.0, 64, [1, 1])}.items():
    fl = files(prefix); assert fl, ev
    DEFS[ev] = {"category": "hostile", "min_distance": 4.0, "max_distance": float(dist),
                "sounds": [{"name": f"sounds/krampus/{f}", "volume": vol, "pitch": 1.0} for f in fl]}
w(f"{RP}/sounds/sound_definitions.json", {"format_version": "1.14.0", "sound_definitions": DEFS})
w(f"{RP}/sounds.json", {"entity_sounds": {"entities": {NS: {"volume": 1.0, "pitch": [0.9, 1.0],
    "events": {"death": "kr.death"}}}}})
os.makedirs(f"{RP}/sounds/krampus", exist_ok=True)
for f in snd_files: shutil.copy(f"{SRC}/sounds/{f}.ogg", f"{RP}/sounds/krampus/{f}.ogg")

# ================================================================ RESOURCE PACK misc
w(f"{RP}/manifest.json", {"format_version": 2, "header": {
    "name": "Krampus §c(Resources)", "description": "§7Krampus – a many-eyed Christmas horror",
    "uuid": U["rp"], "version": VER, "min_engine_version": ENGINE},
    "modules": [{"type": "resources", "uuid": U["rp_mod"], "version": VER}],
    "dependencies": [{"uuid": U["bp"], "version": VER}]})
os.makedirs(f"{RP}/models/entity", exist_ok=True); os.makedirs(f"{RP}/textures/entity", exist_ok=True)
shutil.copy(f"{SRC}/krampus.geo.json", f"{RP}/models/entity/krampus.geo.json")
shutil.copy(f"{SRC}/krampus.png", f"{RP}/textures/entity/krampus.png")
LANG = {"en_US": ("Krampus", "Spawn Krampus"), "vi_VN": ("Krampus", "Triệu hồi Krampus")}
for code, (name, egg) in LANG.items():
    w(f"{RP}/texts/{code}.lang", f"entity.{NS}.name={name}\nitem.spawn_egg.entity.{NS}.name={egg}\n")
w(f"{RP}/texts/languages.json", list(LANG))

# ================================================================ BEHAVIOUR PACK
STATES = ["idle", "crouching", "detecting", "hunting", "roaring", "transforming", "head_drop"]
def st_is(v): return {"test": "enum_property", "domain": f"{P}:state", "value": v}
def flag(name, v): return {"test": "bool_property", "domain": f"{P}:{name}", "operator": "==", "value": v}
MAXHP = 300
ALL_GROUPS = ["kr_calm", "kr_crouch", "kr_frozen", "kr_detecting", "kr_hunting", "kr_hunting_enraged",
              "kr_roaring", "kr_transforming", "kr_head_drop"]
def go(state, add=(), extra=None):
    ev = {"remove": {"component_groups": [g for g in ALL_GROUPS if g not in add]},
          "add": {"component_groups": list(add)}, "set_property": {f"{P}:state": state}}
    if extra: ev["set_property"].update(extra)
    return ev
def hunt_ev(only_from=None):
    """switch to hunting; the enraged flag decides which hunting group is used (no overlapping groups)"""
    steps = [{"remove": {"component_groups": ALL_GROUPS}},
             {"filters": flag("enraged", False), "add": {"component_groups": ["kr_hunting"]}},
             {"filters": flag("enraged", True), "add": {"component_groups": ["kr_hunting_enraged"]}},
             {"set_property": {f"{P}:state": "hunting"}}]
    if only_from:
        steps = [{**st, "filters": {"all_of": [only_from] + ([st["filters"]] if "filters" in st else [])}} for st in steps]
    return {"sequence": steps}
def selector(radius, must_see):
    return {"minecraft:behavior.nearest_attackable_target": {"priority": 2, "must_see": must_see, "reselect_targets": True,
        "within_radius": radius, "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": radius}]}}
STROLL = {"minecraft:behavior.random_stroll": {"priority": 7, "speed_multiplier": 0.8, "interval": 60}}
hunting_core = {
    **selector(48, False), **STROLL,
    "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.0, "track_target": True, "reach_multiplier": 3.0},
    "minecraft:movement": {"value": 0.34},
    "minecraft:timer": {"looping": False, "time": [18, 30], "randomInterval": True, "time_down_event": {"event": f"{P}:roar"}},
}
frozen = {"minecraft:movement": {"value": 0.0}, **selector(48, False),
          "minecraft:behavior.look_at_player": {"priority": 0, "look_distance": 48, "probability": 1.0, "look_time": [3, 5]}}
invulnerable = {"minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": False}]}}
bp_entity = {"format_version": "1.20.80", "minecraft:entity": {
    "description": {"identifier": NS, "is_spawnable": True, "is_summonable": True, "is_experimental": False,
        "properties": {
            f"{P}:state": {"type": "enum", "values": STATES, "default": "idle", "client_sync": True},
            f"{P}:enraged": {"type": "bool", "default": False, "client_sync": True},
            f"{P}:headless": {"type": "bool", "default": False, "client_sync": True}}},
    "component_groups": {
        "kr_calm": {"minecraft:movement": {"value": 0.2}, **selector(22, True),
                    "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 1.0, "interval": 120},
                    "minecraft:timer": {"looping": False, "time": [25, 45], "randomInterval": True, "time_down_event": {"event": f"{P}:crouch"}}},
        "kr_crouch": {"minecraft:movement": {"value": 0.12}, **selector(26, True),
                      "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 1.0, "interval": 40},
                      "minecraft:timer": {"looping": False, "time": [7, 11], "randomInterval": True, "time_down_event": {"event": f"{P}:uncrouch"}}},
        "kr_frozen": frozen,
        "kr_detecting": {"minecraft:timer": {"looping": False, "time": 2.0, "time_down_event": {"event": f"{P}:start_hunt"}}},
        "kr_hunting": hunting_core,
        "kr_roaring": {"minecraft:timer": {"looping": False, "time": 2.4, "time_down_event": {"event": f"{P}:end_roar"}}},
        "kr_transforming": {**invulnerable, "minecraft:timer": {"looping": False, "time": 3.2, "time_down_event": {"event": f"{P}:end_transform"}}},
        "kr_hunting_enraged": {**hunting_core, "minecraft:attack": {"damage": 20}, "minecraft:movement": {"value": 0.4},
                       "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.15, "track_target": True, "reach_multiplier": 3.2},
                       "minecraft:timer": {"looping": False, "time": [12, 20], "randomInterval": True, "time_down_event": {"event": f"{P}:roar"}}},
        "kr_head_drop": {**invulnerable, "minecraft:timer": {"looping": False, "time": 3.0, "time_down_event": {"event": f"{P}:end_head_drop"}}},
    },
    "components": {
        "minecraft:type_family": {"family": ["krampus", "monster", "mob"]},
        "minecraft:health": {"value": MAXHP, "max": MAXHP},
        "minecraft:attack": {"damage": 14},
        "minecraft:collision_box": {"width": 1.4, "height": 7.0},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_walk": True, "avoid_water": True, "can_pass_doors": False, "can_open_doors": False},
        "minecraft:jump.static": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:follow_range": {"value": 64, "max": 64},
        "minecraft:nameable": {},
        "minecraft:loot": {"table": "loot_tables/entities/krampus.json"},
        "minecraft:despawn": {"despawn_from_distance": {"min_distance": 96, "max_distance": 160}},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 24, "probability": 0.3},
        "minecraft:behavior.random_look_around": {"priority": 8},
        "minecraft:damage_sensor": {"triggers": [
            {"cause": "fall", "deals_damage": False},
            {"on_damage": {"filters": {"all_of": [{"test": "is_family", "subject": "other", "value": "player"},
                                                  {"any_of": [st_is("idle"), st_is("crouching")]}]},
                           "event": f"{P}:detect"}, "deals_damage": True}]},
        "minecraft:environment_sensor": {"triggers": [
            {"filters": {"all_of": [{"test": "actor_health", "subject": "self", "operator": "<=", "value": MAXHP // 2}, flag("enraged", False)]},
             "event": f"{P}:enrage"},
            {"filters": {"all_of": [{"test": "actor_health", "subject": "self", "operator": "<=", "value": MAXHP // 4},
                                    flag("enraged", True), flag("headless", False), st_is("hunting")]},
             "event": f"{P}:head_drop"},
            {"filters": {"all_of": [{"test": "has_target", "subject": "self", "value": True},
                                    {"any_of": [st_is("idle"), st_is("crouching")]}]},
             "event": f"{P}:detect"},
            {"filters": {"all_of": [{"test": "has_target", "subject": "self", "value": False},
                                    st_is("hunting"), flag("enraged", False)]},
             "event": f"{P}:calm"}]},
    },
    "events": {
        "minecraft:entity_spawned": {"add": {"component_groups": ["kr_calm"]}, "set_property": {f"{P}:state": "idle"}},
        f"{P}:crouch": {"sequence": [{"filters": st_is("idle"), **go("crouching", ["kr_crouch"])}]},
        f"{P}:uncrouch": {"sequence": [{"filters": st_is("crouching"), **go("idle", ["kr_calm"])}]},
        f"{P}:detect": {"sequence": [{"filters": {"any_of": [st_is("idle"), st_is("crouching")]}, **go("detecting", ["kr_frozen", "kr_detecting"])}]},
        f"{P}:start_hunt": hunt_ev(st_is("detecting")),
        f"{P}:roar": {"sequence": [{"filters": st_is("hunting"), **go("roaring", ["kr_frozen", "kr_roaring"])}]},
        f"{P}:end_roar": hunt_ev(st_is("roaring")),
        f"{P}:calm": go("idle", ["kr_calm"]),
        f"{P}:enrage": {"sequence": [{"filters": {"all_of": [flag("enraged", False), {"test": "enum_property", "domain": f"{P}:state", "operator": "!=", "value": "head_drop"}]},
                                      **go("transforming", ["kr_frozen", "kr_transforming"], {f"{P}:enraged": True})}]},
        f"{P}:end_transform": hunt_ev(st_is("transforming")),
        f"{P}:head_drop": {"sequence": [{"filters": {"all_of": [st_is("hunting"), flag("headless", False)]},
                                         **go("head_drop", ["kr_frozen", "kr_head_drop"], {f"{P}:headless": True})}]},
        f"{P}:end_head_drop": hunt_ev(st_is("head_drop")),
    }}}
w(f"{BP}/entities/krampus.json", bp_entity)
w(f"{BP}/loot_tables/entities/krampus.json", {"pools": [
    {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:coal", "weight": 1, "functions": [{"function": "set_count", "count": {"min": 4, "max": 12}}]}]},
    {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:stick", "weight": 1, "functions": [{"function": "set_count", "count": {"min": 3, "max": 8}}]}]},
    {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:bone", "weight": 3, "functions": [{"function": "set_count", "count": {"min": 2, "max": 6}}]},
                             {"type": "item", "name": "minecraft:emerald", "weight": 1, "functions": [{"function": "set_count", "count": {"min": 1, "max": 3}}]}]}]})
w(f"{BP}/spawn_rules/krampus.json", {"format_version": "1.8.0", "minecraft:spawn_rules": {
    "description": {"identifier": NS, "population_control": "monster"},
    "conditions": [{
        "minecraft:spawns_on_surface": {},
        "minecraft:spawns_on_block_filter": ["minecraft:grass_block", "minecraft:snow", "minecraft:snow_layer", "minecraft:podzol", "minecraft:dirt"],
        "minecraft:brightness_filter": {"min": 0, "max": 7, "adjust_for_weather": True},
        "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
        "minecraft:weight": {"default": 3},
        "minecraft:herd": {"min_size": 1, "max_size": 1},
        "minecraft:density_limit": {"surface": 1},
        "minecraft:biome_filter": {"any_of": [{"test": "has_biome_tag", "value": t} for t in ("frozen", "cold", "taiga", "forest", "plains")]}}]}})
w(f"{BP}/manifest.json", {"format_version": 2, "header": {
    "name": "Krampus §c(Behavior)", "description": "§7Krampus – a many-eyed Christmas horror",
    "uuid": U["bp"], "version": VER, "min_engine_version": ENGINE},
    "modules": [{"type": "data", "uuid": U["bp_mod"], "version": VER}],
    "dependencies": [{"uuid": U["rp"], "version": VER}]})
json.dump({"anims": A, "controllers": ctrl, "crouch_y": CROUCH_Y, "enraged_y": ENRAGED_Y}, open(f"{SRC}/anim_dump.json", "w"))
print("animations:", len(A), "| crouch drop:", CROUCH_Y, "| enraged drop:", ENRAGED_Y)
