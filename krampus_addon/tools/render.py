"""Textured software renderer for Bedrock geometry, with optional pose (bone rotation/position
offsets, as an animation would apply). Preview/validation only.
CLI: render.py geo.json tex.png out.png"""
import json, math, sys
import numpy as np
from PIL import Image

def rot(r):
    x, y, z = [math.radians(v) for v in r]; x, y = -x, -y
    Rx = np.array([[1,0,0],[0,math.cos(x),-math.sin(x)],[0,math.sin(x),math.cos(x)]])
    Ry = np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]])
    Rz = np.array([[math.cos(z),-math.sin(z),0],[math.sin(z),math.cos(z),0],[0,0,1]])
    return Rz @ Ry @ Rx

class Model:
    def __init__(self, geo_path, tex_path):
        g = json.load(open(geo_path))["minecraft:geometry"][0]
        self.g = g; self.B = {b["name"]: b for b in g["bones"]}
        self.tex = np.asarray(Image.open(tex_path).convert("RGBA")).astype(np.float32)
        self.uvw, self.uvh = g["description"]["texture_width"], g["description"]["texture_height"]

    def matrices(self, pose=None):
        pose = pose or {}; cache = {}
        def world(n):
            if n in cache: return cache[n]
            b = self.B[n]; p = np.array(b["pivot"], float)
            r = np.array(b.get("rotation", [0, 0, 0]), float)
            off = np.zeros(3); sc = 1.0
            if n in pose:
                r = r + np.array(pose[n].get("rotation", [0, 0, 0]), float)
                off = np.array(pose[n].get("position", [0, 0, 0]), float)
                sc = pose[n].get("scale", 1.0)
            m = np.eye(4); m[:3, :3] = rot(r) * sc; m[:3, 3] = p - m[:3, :3] @ p
            t = np.eye(4); t[:3, 3] = off * np.array([-1, 1, 1])   # Bedrock anim position: x is mirrored
            m = t @ m
            cache[n] = (world(b["parent"]) @ m) if "parent" in b else m
            return cache[n]
        return {n: world(n) for n in self.B}

    def triangles(self, pose=None):
        W = self.matrices(pose); tris = []
        for b in self.g["bones"]:
            Wb = W[b["name"]]
            for c in b.get("cubes", []):
                inf = c.get("inflate", 0); o = np.array(c["origin"], float) - inf; s = np.array(c["size"], float) + 2 * inf
                Mc = np.eye(4)
                if "rotation" in c:
                    p = np.array(c["pivot"], float); Mc[:3, :3] = rot(c["rotation"]); Mc[:3, 3] = p - Mc[:3, :3] @ p
                Wc = Wb @ Mc
                P = lambda i, j, k: (Wc @ np.append(o + s * np.array([i, j, k]), 1))[:3]
                w, h, d = c["size"]; u, v = c["uv"]
                F = [((1,1,0),(0,1,0),(0,0,0),(1,0,0),(u+d, v+d, w, h)), ((0,1,1),(1,1,1),(1,0,1),(0,0,1),(u+2*d+w, v+d, w, h)),
                     ((1,1,1),(1,1,0),(1,0,0),(1,0,1),(u, v+d, d, h)), ((0,1,0),(0,1,1),(0,0,1),(0,0,0),(u+d+w, v+d, d, h)),
                     ((1,1,1),(0,1,1),(0,1,0),(1,1,0),(u+d, v, w, d)), ((1,0,0),(0,0,0),(0,0,1),(1,0,1),(u+d+w, v, w, d))]
                for a, b_, c_, d_, (u0, v0, fw, fh) in F:
                    if fw == 0 or fh == 0: continue
                    pts = [P(*a), P(*b_), P(*c_), P(*d_)]
                    uvs = [(u0, v0), (u0 + fw, v0), (u0 + fw, v0 + fh), (u0, v0 + fh)]
                    tris.append((pts[0], pts[1], pts[2], uvs[0], uvs[1], uvs[2]))
                    tris.append((pts[0], pts[2], pts[3], uvs[0], uvs[2], uvs[3]))
        return tris

    def point(self, bone, local, pose=None):
        return (self.matrices(pose)[bone] @ np.append(np.array(local, float), 1))[:3]

def background(W, H, horizon=0.86):
    g = np.linspace(0, 1, H)[:, None, None]
    bg = np.repeat((1 - g) * np.array([14, 18, 30]) + g * np.array([70, 80, 96]), W, 1).astype(float)
    hz = int(H * horizon)
    snow = np.array([150, 158, 170]) + np.random.default_rng(1).normal(0, 6, (H - hz, W, 3))
    bg[hz:] = snow * np.linspace(.65, 1, H - hz)[:, None, None]
    return bg

def render(model, tris, W, H, eye, target, fov=36, bg=None):
    TH, TW = model.tex.shape[:2]
    eye = np.array(eye, float); target = np.array(target, float)
    f = target - eye; f /= np.linalg.norm(f); r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); up = np.cross(r, f)
    fl = 0.5 * H / math.tan(math.radians(fov) / 2)
    img = (background(W, H) if bg is None else bg).copy(); zb = np.full((H, W), np.inf)
    L = np.array([-0.5, 0.75, -0.45]); L /= np.linalg.norm(L)
    L2 = np.array([0.6, 0.25, 0.8]); L2 /= np.linalg.norm(L2)
    for p0, p1, p2, t0, t1, t2 in tris:
        pts = np.array([p0, p1, p2]); n = np.cross(p1 - p0, p2 - p0); nl = np.linalg.norm(n)
        if nl < 1e-9: continue
        n /= nl
        cam = np.stack([(pts - eye) @ r, (pts - eye) @ up, (pts - eye) @ f], 1)
        if (cam[:, 2] < 1).any(): continue
        sx = W / 2 + fl * cam[:, 0] / cam[:, 2]; sy = H / 2 - fl * cam[:, 1] / cam[:, 2]
        x0, x1 = int(max(0, math.floor(sx.min()))), int(min(W - 1, math.ceil(sx.max())))
        y0, y1 = int(max(0, math.floor(sy.min()))), int(min(H - 1, math.ceil(sy.max())))
        if x0 > x1 or y0 > y1: continue
        X, Y = np.meshgrid(np.arange(x0, x1 + 1) + .5, np.arange(y0, y1 + 1) + .5)
        den = (sy[1] - sy[2]) * (sx[0] - sx[2]) + (sx[2] - sx[1]) * (sy[0] - sy[2])
        if abs(den) < 1e-9: continue
        a = ((sy[1] - sy[2]) * (X - sx[2]) + (sx[2] - sx[1]) * (Y - sy[2])) / den
        b = ((sy[2] - sy[0]) * (X - sx[2]) + (sx[0] - sx[2]) * (Y - sy[2])) / den
        c = 1 - a - b; m = (a >= 0) & (b >= 0) & (c >= 0)
        if not m.any(): continue
        z = 1 / (a / cam[0, 2] + b / cam[1, 2] + c / cam[2, 2])
        sub = zb[y0:y1 + 1, x0:x1 + 1]; m &= z < sub
        if not m.any(): continue
        uu = (a * t0[0] / cam[0, 2] + b * t1[0] / cam[1, 2] + c * t2[0] / cam[2, 2]) * z
        vv = (a * t0[1] / cam[0, 2] + b * t1[1] / cam[1, 2] + c * t2[1] / cam[2, 2]) * z
        tx = np.clip((uu / model.uvw * TW).astype(int), 0, TW - 1); ty = np.clip((vv / model.uvh * TH).astype(int), 0, TH - 1)
        texel = model.tex[ty, tx]; m &= texel[..., 3] > 10
        if not m.any(): continue
        if n @ (eye - pts.mean(0)) < 0: n = -n
        lam = 0.24 + 0.95 * max(0, n @ L) + 0.45 * max(0, n @ L2) ** 2
        rgb = texel[..., :3] * lam * np.array([0.86, 0.92, 1.05])
        fog = np.clip((z - 260) / 600, 0, 0.35)[..., None]
        rgb = rgb * (1 - fog) + np.array([60, 70, 86]) * fog
        sub[m] = z[m]; img[y0:y1 + 1, x0:x1 + 1][m] = rgb[m]
    return np.clip(img, 0, 255).astype(np.uint8)

def sheet(model, pose=None, W=420, H=760, head_bone="head", head_local=None):
    tris = model.triangles(pose)
    hp = model.point(head_bone, head_local or model.B[head_bone]["pivot"], pose)
    views = [((0, 100, -360), (0, 96, 0), 36), ((310, 92, -200), (0, 96, 0), 36), ((360, 96, 0), (0, 96, 0), 36),
             ((-280, 110, 250), (0, 96, 0), 36), (tuple(hp + np.array([-40, 14, -78])), tuple(hp + np.array([0, 12, 0])), 40)]
    return np.concatenate([render(model, tris, W, H, e, t, f) for e, t, f in views], 1)

if __name__ == "__main__":
    m = Model(sys.argv[1], sys.argv[2])
    Image.fromarray(sheet(m)).save(sys.argv[3])
