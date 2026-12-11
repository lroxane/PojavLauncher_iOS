"""Validates, adds pack icons and writes dist/Krampus.mcaddon (+ separate .mcpack files)."""
import os, subprocess, sys, zipfile
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(__file__))
from render import Model, render

r = subprocess.run([sys.executable, "tools/validate.py", "build"])
if r.returncode: sys.exit("validation failed - nothing exported")
m = Model("out/krampus.geo.json", "out/krampus.png")
hp = m.point("head", m.B["head"]["pivot"]) + np.array([0, 12, 0])
icon = Image.fromarray(render(m, m.triangles(), 512, 512, tuple(hp + np.array([-28, 4, -62])), tuple(hp), 44)).resize((256, 256), Image.LANCZOS)
for p in ("build/Krampus_RP", "build/Krampus_BP"): icon.save(f"{p}/pack_icon.png")
os.makedirs("dist", exist_ok=True)
def add_tree(z, src, prefix):
    for root, _, files in os.walk(src):
        for fn in sorted(files):
            full = os.path.join(root, fn); z.write(full, os.path.join(prefix, os.path.relpath(full, src)))
for name in ("Krampus_RP", "Krampus_BP"):
    with zipfile.ZipFile(f"dist/{name}.mcpack", "w", zipfile.ZIP_DEFLATED) as z: add_tree(z, f"build/{name}", "")
with zipfile.ZipFile("dist/Krampus.mcaddon", "w", zipfile.ZIP_DEFLATED) as z:
    for name in ("Krampus_RP", "Krampus_BP"): add_tree(z, f"build/{name}", name)
for f in sorted(os.listdir("dist")): print(f"  dist/{f}  {os.path.getsize('dist/' + f) // 1024} KB")
