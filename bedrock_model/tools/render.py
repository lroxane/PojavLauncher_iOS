"""Textured software renderer for the Bedrock geo (preview only).
usage: render.py geo.json texture.png out.png"""
import json, math, sys
import numpy as np
from PIL import Image
geo = json.load(open(sys.argv[1]))["minecraft:geometry"][0]
tex = np.asarray(Image.open(sys.argv[2]).convert("RGBA")).astype(np.float32)
TH, TW = tex.shape[:2]; UVW = geo["description"]["texture_width"]; UVH = geo["description"]["texture_height"]
B = {b["name"]: b for b in geo["bones"]}
def rot(r):
    x, y, z = [math.radians(v) for v in r]; x, y = -x, -y
    Rx = np.array([[1,0,0],[0,math.cos(x),-math.sin(x)],[0,math.sin(x),math.cos(x)]])
    Ry = np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]])
    Rz = np.array([[math.cos(z),-math.sin(z),0],[math.sin(z),math.cos(z),0],[0,0,1]])
    return Rz @ Ry @ Rx
def M(piv, r):
    m = np.eye(4); m[:3,:3] = rot(r); p = np.array(piv, float); m[:3,3] = p - m[:3,:3] @ p; return m
cache = {}
def world(n):
    if n not in cache:
        b = B[n]; m = M(b["pivot"], b.get("rotation", [0,0,0]))
        cache[n] = world(b["parent"]) @ m if "parent" in b else m
    return cache[n]
tris = []   # (3 world pts, 3 uv)
for b in geo["bones"]:
    W = world(b["name"])
    for c in b.get("cubes", []):
        inf = c.get("inflate", 0); o = np.array(c["origin"], float) - inf; s = np.array(c["size"], float) + 2 * inf
        Wc = W @ (M(c["pivot"], c["rotation"]) if "rotation" in c else np.eye(4))
        P = lambda i, j, k: (Wc @ np.append(o + s * np.array([i, j, k]), 1))[:3]
        w, h, d = c["size"]; u, v = c["uv"]
        # face: corners (tl, tr, br, bl) in model space + uv rect (u0, v0, fw, fh)
        F = [((1,1,0),(0,1,0),(0,0,0),(1,0,0), (u+d, v+d, w, h)),          # north (front, -Z)
             ((0,1,1),(1,1,1),(1,0,1),(0,0,1), (u+2*d+w, v+d, w, h)),      # south
             ((1,1,1),(1,1,0),(1,0,0),(1,0,1), (u, v+d, d, h)),            # east (+X)
             ((0,1,0),(0,1,1),(0,0,1),(0,0,0), (u+d+w, v+d, d, h)),        # west
             ((1,1,1),(0,1,1),(0,1,0),(1,1,0), (u+d, v, w, d)),            # up
             ((1,0,0),(0,0,0),(0,0,1),(1,0,1), (u+d+w, v, w, d))]          # down
        for a, b_, c_, d_, (u0, v0, fw, fh) in F:
            if fw == 0 or fh == 0: continue
            pts = [P(*a), P(*b_), P(*c_), P(*d_)]
            uvs = [(u0, v0), (u0 + fw, v0), (u0 + fw, v0 + fh), (u0, v0 + fh)]
            tris.append((pts[0], pts[1], pts[2], uvs[0], uvs[1], uvs[2]))
            tris.append((pts[0], pts[2], pts[3], uvs[0], uvs[2], uvs[3]))

def render(W_, H_, eye, target, fov, out_bg):
    eye = np.array(eye, float); target = np.array(target, float)
    f = target - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); up = np.cross(r, f)
    fl = 0.5 * H_ / math.tan(math.radians(fov) / 2)
    img = out_bg.copy(); zb = np.full((H_, W_), np.inf)
    L = np.array([-0.5, 0.75, -0.45]); L /= np.linalg.norm(L)                  # cold moonlight, front-left
    L2 = np.array([0.6, 0.2, 0.8]); L2 /= np.linalg.norm(L2)                   # rim light from behind
    for p0, p1, p2, t0, t1, t2 in tris:
        pts = np.array([p0, p1, p2]); n = np.cross(p1 - p0, p2 - p0); nl = np.linalg.norm(n)
        if nl < 1e-9: continue
        n /= nl
        cam = np.stack([(pts - eye) @ r, (pts - eye) @ up, (pts - eye) @ f], 1)
        if (cam[:, 2] < 1).any(): continue
        sx = W_ / 2 + fl * cam[:, 0] / cam[:, 2]; sy = H_ / 2 - fl * cam[:, 1] / cam[:, 2]
        x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W_ - 1, math.ceil(sx.max())))
        y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H_ - 1, math.ceil(sy.max())))
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        den = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
        if abs(den) < 1e-9: continue
        a = ((sy[1] - sy[2]) * (X - sx[2]) + (sx[2] - sx[1]) * (Y - sy[2])) / den
        b = ((sy[2] - sy[0]) * (X - sx[2]) + (sx[0] - sx[2]) * (Y - sy[2])) / den
        c = 1 - a - b; m = (a >= 0) & (b >= 0) & (c >= 0)
        if not m.any(): continue
        iz = a / cam[0, 2] + b / cam[1, 2] + c / cam[2, 2]; z = 1 / iz
        sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= z < sub
        if not m.any(): continue
        uu = (a * t0[0] / cam[0, 2] + b * t1[0] / cam[1, 2] + c * t2[0] / cam[2, 2]) * z
        vv = (a * t0[1] / cam[0, 2] + b * t1[1] / cam[1, 2] + c * t2[1] / cam[2, 2]) * z
        tx = np.clip((uu / UVW * TW).astype(int), 0, TW - 1); ty = np.clip((vv / UVH * TH).astype(int), 0, TH - 1)
        texel = tex[ty, tx]; m &= texel[..., 3] > 10
        if not m.any(): continue
        if n @ (eye - pts.mean(0)) < 0: n = -n
        lam = 0.22 + 0.95 * max(0, n @ L) + 0.45 * max(0, n @ L2) ** 2
        rgb = texel[..., :3] * lam * np.array([0.82, 0.9, 1.05])
        fog = np.clip((z - 260) / 600, 0, 0.35)[..., None]
        rgb = rgb * (1 - fog) + np.array([78, 88, 100]) * fog
        sub[m] = z[m]; img[y0:y1 + 1, x0:x1 + 1][m] = rgb[m]
    return img

def background(W_, H_):
    g = np.linspace(0, 1, H_)[:, None, None]
    sky = (1 - g) * np.array([28, 34, 44]) + g * np.array([92, 100, 108])
    bg = np.repeat(sky, W_, 1).astype(float)
    hz = int(H_ * 0.86); bg[hz:] = np.array([30, 28, 26]) + np.random.default_rng(1).normal(0, 4, (H_ - hz, W_, 3))
    return bg

hp = (world("head") @ np.array([0, 0, 0, 1.0]))[:3]
hp = (world("head") @ np.append(B["head"]["pivot"], 1))[:3]
hc = (world("clapper") @ np.append(B["clapper"]["pivot"], 1))[:3]
hm = (hp + hc) / 2
md = world("head")[:3, :3] @ np.array([0, -1.0, 0]); md /= np.linalg.norm(md)
views = [((0, 105, -350), (0, 98, 0), 36, "front"), ((300, 95, -190), (0, 98, 0), 36, "3/4"),
         ((350, 100, 0), (0, 98, 0), 36, "side"), (tuple(hm + md * 70 + np.array([0, -75, 0])), tuple(hm), 38, "low"),
         (tuple(hm + md * 55 + np.array([8, 4, 0])), tuple(hm), 34, "head")]
W_, H_ = 460, 820
panels = []
for eye, tgt, fov, name in views:
    im = render(W_, H_, eye, tgt, fov, background(W_, H_))
    panels.append(np.clip(im, 0, 255).astype(np.uint8))
Image.fromarray(np.concatenate(panels, 1)).save(sys.argv[3])
