import json, math, sys, numpy as np
from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
geo = json.load(open(sys.argv[1]))["minecraft:geometry"][0]; tex = Image.open(sys.argv[2]).convert("RGB")
B = {b["name"]: b for b in geo["bones"]}
def rot(r):
    x, y, z = [math.radians(v) for v in r]; x, y = -x, -y
    Rx = np.array([[1,0,0],[0,math.cos(x),-math.sin(x)],[0,math.sin(x),math.cos(x)]])
    Ry = np.array([[math.cos(y),0,math.sin(y)],[0,1,0],[-math.sin(y),0,math.cos(y)]])
    Rz = np.array([[math.cos(z),-math.sin(z),0],[math.sin(z),math.cos(z),0],[0,0,1]])
    return Rz @ Ry @ Rx
def M(piv, r):
    m = np.eye(4); m[:3,:3] = rot(r); p = np.array(piv)
    m[:3,3] = p - m[:3,:3] @ p; return m
cache = {}
def world(n):
    if n in cache: return cache[n]
    b = B[n]; m = M(b["pivot"], b.get("rotation", [0,0,0]))
    if "parent" in b: m = world(b["parent"]) @ m
    cache[n] = m; return m
polys, cols = [], []
for b in geo["bones"]:
    W = world(b["name"])
    for c in b.get("cubes", []):
        o = np.array(c["origin"]) - c.get("inflate",0); s = np.array(c["size"]) + 2*c.get("inflate",0)
        Wc = W @ (M(c["pivot"], c["rotation"]) if "rotation" in c else np.eye(4))
        v = [o + s*np.array([i,j,k]) for i in (0,1) for j in (0,1) for k in (0,1)]
        v = [(Wc @ np.append(p,1))[:3] for p in v]
        u0, v0 = c["uv"]; d = math.ceil(c["size"][2]); w = math.ceil(c["size"][0]); h = math.ceil(c["size"][1])
        reg = tex.crop((u0+d, v0+d, u0+d+w, v0+d+h)).resize((1,1)).getpixel((0,0))
        col = np.array(reg)/255
        for f, sh in [((0,1,3,2),.7),((4,5,7,6),.8),((0,1,5,4),.9),((2,3,7,6),.75),((0,2,6,4),1),((1,3,7,5),.6)]:
            polys.append([[v[i][0], v[i][2], v[i][1]] for i in f]); cols.append(np.clip(col*sh,0,1))
fig = plt.figure(figsize=(18,10), facecolor=(0.42,0.47,0.52))
for k,(el,az,t,lim) in enumerate([(5,-90,"Front",None),(5,0,"Side",None),(15,-55,"3/4",None),(8,-65,"Head","auto")]):
    ax = fig.add_subplot(1,4,k+1, projection="3d"); ax.set_facecolor((0.42,0.47,0.52))
    ax.add_collection3d(Poly3DCollection(polys, facecolors=cols, edgecolors=(0,0,0,0.3), linewidths=0.15))
    if lim:
        hp = np.array([p for P in polys[:0] for p in P]) if False else None
        hb = [p for b2 in ("head","clapper","jaw") for p in [(world(b2) @ np.append(B[b2]["pivot"],1))[:3]]]
        cx, cy, cz = hb[0]; a,b,c,d = cx-13, cx+13, cy-24, cy+8
        ax.set_xlim(a,b); ax.set_ylim(cz-13,cz+13); ax.set_zlim(c,d); ax.set_box_aspect((1,1,(d-c)/(b-a)))
    elif False: ax.set_xlim(a,b); ax.set_ylim(a-6,b-6); ax.set_zlim(c,d); ax.set_box_aspect((1,1,(d-c)/(b-a)))
    else: ax.set_xlim(-40,40); ax.set_ylim(-40,40); ax.set_zlim(0,165); ax.set_box_aspect((80,80,165))
    ax.view_init(el, az); ax.axis("off"); ax.set_title(t)
plt.tight_layout(); plt.savefig(sys.argv[3], dpi=130)
im = Image.open(sys.argv[3]).convert("RGB"); bg = Image.new("RGB", im.size, im.getpixel((2,2)))
from PIL import ImageChops
bb = ImageChops.difference(im, bg).getbbox(); im.crop((0, bb[1]-10, im.width, bb[3]+10)).save(sys.argv[3])
