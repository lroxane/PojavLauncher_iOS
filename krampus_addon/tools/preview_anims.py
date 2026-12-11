"""Renders key frames of every animation (evaluated through the Molang subset) for visual QA.
usage: python3 tools/preview_anims.py out/anims.png"""
import json, os, sys
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(__file__))
from render import Model, render
import molang as M

anims = json.load(open("build/Krampus_RP/animations/krampus.animation.json"))["animations"]
model = Model("out/krampus.geo.json", "out/krampus.png")

def pose(layers, life, **kw):
    out = {}
    for name, weight, t in layers:
        a = anims["animation.krampus." + name]; c = M.ctx(t, life, **kw)
        for bn, chans in a["bones"].items():
            p = out.setdefault(bn, {"rotation": [0, 0, 0], "position": [0, 0, 0], "scale": 1.0})
            for cn, ch in chans.items():
                v = M.channel(ch, t, c)
                if cn == "scale": p["scale"] *= 1 + (sum(v) / 3 - 1) * weight
                else: p[cn] = [x + y * weight for x, y in zip(p[cn], v)]
    return out

FR = [("rest", [], 0, {}),
      ("idle", [("idle", 1, 2.1), ("eyes_wander", 1, 2.1), ("look", 1, 0)], 2.1, {}),
      ("walk", [("walk", 1, 0.5), ("eyes_wander", 1, 0.5)], 0.5, {"speed": 0.4}),
      ("run (hunting)", [("run", 1, 0.25), ("hunt", 1, 0.3), ("eyes_focus", 1, 1)], 1.3, {"speed": 0.9}),
      ("crouch", [("crouch", 1, 1.0), ("eyes_scan", 1, 1.0)], 1.0, {}),
      ("detect 0.6s", [("detect", 1, 0.6), ("eyes_focus", 1, 0.6)], 0.6, {}),
      ("roar 1.0s", [("roar", 1, 1.0), ("eyes_frantic", 1, 1.0)], 1.0, {}),
      ("injured 0.1s", [("injured", 1, 0.1), ("eyes_wander", 1, 0.1)], 0.1, {}),
      ("transform 1.4s", [("transform", 1, 1.4), ("eyes_frantic", 1, 1.4)], 1.4, {}),
      ("enraged run", [("enraged", 1, 0.4), ("run", 1, 0.25), ("hunt", 1, 0.4), ("eyes_frantic", 1, 0.4)], 0.4, {"speed": 0.9}),
      ("head drop 1.7s", [("head_drop", 1, 1.7), ("eyes_frantic", 1, 1.7)], 1.7, {}),
      ("headless hunt", [("head_float", 1, 2.0), ("enraged", 1, 2.0), ("run", 1, 0.75), ("eyes_frantic", 1, 2)], 2.0, {"speed": 0.9}),
      ("attack 0.2s", [("attack", 1, 0.2), ("eyes_focus", 1, 0.2)], 0.2, {})]
W, H = 330, 640
tiles = []
for label, layers, life, kw in FR:
    tris = model.triangles(pose(layers, life, **kw))
    im = Image.fromarray(render(model, tris, W, H, (250, 115, -265), (0, 92, 0), 40))
    ImageDraw.Draw(im).text((8, 8), label, fill=(255, 255, 255))
    tiles.append(np.asarray(im))
cols = 7
rows = [np.concatenate(tiles[i:i + cols] + [np.zeros_like(tiles[0])] * (cols - len(tiles[i:i + cols])), 1) for i in range(0, len(tiles), cols)]
Image.fromarray(np.concatenate(rows, 0)).save(sys.argv[1])
