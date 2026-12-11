"""Validates the built packs. Exit code 1 on any error.  usage: python3 tools/validate.py build"""
import json, math, os, re, sys
sys.path.insert(0, os.path.dirname(__file__))
import molang as M
from PIL import Image

ROOT = sys.argv[1] if len(sys.argv) > 1 else "build"
RP, BP = f"{ROOT}/Krampus_RP", f"{ROOT}/Krampus_BP"
errors, notes = [], []
def err(m): errors.append(m)

# 1. every JSON parses
J = {}
for base in (RP, BP):
    for r, _, fs in os.walk(base):
        for f in fs:
            p = os.path.join(r, f)
            if f.endswith(".json"):
                try: J[os.path.relpath(p, ROOT)] = json.load(open(p, encoding="utf-8"))
                except Exception as e: err(f"JSON {p}: {e}")
notes.append(f"{len(J)} JSON files parsed")

# 2. manifests
mrp, mbp = J["Krampus_RP/manifest.json"], J["Krampus_BP/manifest.json"]
if mrp["dependencies"][0]["uuid"] != mbp["header"]["uuid"] or mbp["dependencies"][0]["uuid"] != mrp["header"]["uuid"]:
    err("manifest dependencies do not reference each other")
if len({mrp["header"]["uuid"], mbp["header"]["uuid"], mrp["modules"][0]["uuid"], mbp["modules"][0]["uuid"]}) != 4: err("duplicate UUIDs")

# 3. geometry
geo = J["Krampus_RP/models/entity/krampus.geo.json"]["minecraft:geometry"][0]
bones = {b["name"]: b for b in geo["bones"]}
if len(bones) != len(geo["bones"]): err("duplicate bone names")
tw, th = geo["description"]["texture_width"], geo["description"]["texture_height"]
img = Image.open(f"{RP}/textures/entity/krampus.png")
if img.width * th != img.height * tw: err(f"texture aspect {img.size} does not match UV space {tw}x{th}")
ncubes = 0
for b in geo["bones"]:
    if "parent" in b and b["parent"] not in bones: err(f"bone {b['name']} has missing parent {b['parent']}")
    for c in b.get("cubes", []):
        ncubes += 1
        w_, h_, d_ = c["size"]; u, v = c["uv"]
        if u < 0 or v < 0 or u + 2 * d_ + 2 * w_ > tw or v + d_ + h_ > th: err(f"cube uv out of texture in {b['name']}")
        if any(s < 0 for s in c["size"]): err(f"negative size in {b['name']}")
notes.append(f"geometry: {len(bones)} bones, {ncubes} cubes, texture {img.size}")
for need in ("head", "hat", "sack", "leftHand", "jaw"):
    if need not in bones: err(f"missing bone {need}")
def ancestors(n):
    out = []
    while "parent" in bones[n]: n = bones[n]["parent"]; out.append(n)
    return out
if "head" not in ancestors("hat"): err("hat is not attached to the head")
if "leftHand" not in ancestors("sack"): err("sack does not follow the left hand")
eyes = [n for n in bones if re.fullmatch(r"eye\d+", n)]
if len(eyes) != 10: err(f"expected 10 eye bones, got {len(eyes)}")
if any("head" not in ancestors(e) for e in eyes): err("an eye is not attached to the head")

# 4. animations + molang
anims = J["Krampus_RP/animations/krampus.animation.json"]["animations"]
ce = J["Krampus_RP/entity/krampus.entity.json"]["minecraft:client_entity"]["description"]
ctrls = J["Krampus_RP/animation_controllers/krampus.animation_controllers.json"]["animation_controllers"]
amap = ce["animations"]
for short, full in amap.items():
    if full not in anims and full not in ctrls: err(f"client entity animation '{short}' -> {full} is not defined")
for sc in ce["scripts"]["animate"]:
    k = sc if isinstance(sc, str) else next(iter(sc))
    if k not in amap: err(f"scripts.animate references unknown '{k}'")
sfx = ce["sound_effects"]
sdefs = J["Krampus_RP/sounds/sound_definitions.json"]["sound_definitions"]
for name, sd in sdefs.items():
    for s in sd["sounds"]:
        if not os.path.exists(f"{RP}/{s['name']}.ogg"): err(f"sound file missing for {name}: {s['name']}")
for k, v in sfx.items():
    if v not in sdefs: err(f"sound effect {k} -> {v} has no sound definition")
for ev_name in J["Krampus_RP/sounds.json"]["entity_sounds"]["entities"]["kr:krampus"]["events"].values():
    if ev_name not in sdefs: err(f"entity sound {ev_name} not defined")
contexts = [M.ctx(a, l, s, st, en, hl, hu, at, fin) for a, l, s in ((0, 0, 0), (0.37, 3.3, 0.2), (1.1, 17.9, 0.7), (2.9, 101.4, 1.2))
            for st, en, hl in (("idle", False, False), ("hunting", True, True), ("crouching", False, False))
            for hu, at, fin in ((0, 0, False), (5, 0.4, True))]
nexpr = 0
def chk_expr(e, where):
    global nexpr
    if isinstance(e, (int, float)): return
    if not isinstance(e, str): err(f"{where}: bad value {e!r}"); return
    nexpr += 1
    for n in M.check_names(e): err(f"{where}: unsupported molang '{n}' in {e}")
    for c in contexts:
        try:
            v = M.ev(e, c)
            if isinstance(v, float) and not math.isfinite(v): err(f"{where}: non-finite result"); break
        except Exception as x:
            err(f"{where}: {x} in {e}"); break
for an, a in anims.items():
    for bn, chans in a.get("bones", {}).items():
        if bn not in bones: err(f"{an}: unknown bone '{bn}'")
        for cn, ch in chans.items():
            if cn not in ("rotation", "position", "scale"): err(f"{an}.{bn}: bad channel {cn}")
            vals = ch.values() if isinstance(ch, dict) else [ch]
            for v in vals:
                for x in (v if isinstance(v, list) else [v]): chk_expr(x, f"{an}.{bn}.{cn}")
            if isinstance(ch, dict):
                ts = [float(t) for t in ch]
                if a.get("animation_length") and max(ts) > a["animation_length"] + 1e-6: err(f"{an}.{bn}: keyframe after end")
    for t, eff in a.get("sound_effects", {}).items():
        if eff["effect"] not in sfx: err(f"{an}: sound effect '{eff['effect']}' not declared in client entity")
        if a.get("animation_length") and float(t) > a["animation_length"]: err(f"{an}: sound after end")
    if "anim_time_update" in a: chk_expr(a["anim_time_update"], f"{an}.anim_time_update")
# 5. controllers
REQ = {"idle", "walking", "running", "crouching", "detecting", "hunting", "roaring", "injured", "enraged", "head_drop"}
main = ctrls["controller.animation.krampus.main"]["states"]
miss = REQ - set(main)
if miss: err(f"main controller missing states {miss}")
for cn, c in ctrls.items():
    if c["initial_state"] not in c["states"]: err(f"{cn}: bad initial state")
    for sn, s in c["states"].items():
        for a in s.get("animations", []):
            k = a if isinstance(a, str) else next(iter(a))
            if k not in amap: err(f"{cn}.{sn}: unknown animation '{k}'")
            if isinstance(a, dict): chk_expr(a[k], f"{cn}.{sn} blend")
        for tr in s.get("transitions", []):
            (tgt, cond), = tr.items()
            if tgt not in c["states"]: err(f"{cn}.{sn}: transition to unknown state {tgt}")
            chk_expr(cond, f"{cn}.{sn}->{tgt}")
# main controller: exactly one destination predicate true in every context (no flicker / dead ends)
for st in ("idle", "crouching", "detecting", "hunting", "roaring", "transforming", "head_drop"):
    for en in (False, True):
        for spd in (0, 0.3, 0.9):
            for hurt in (0, 5):
                c = M.ctx(0, 1, spd, st, en, False, hurt, 0, True)
                wanted = [s for s in main if s != "idle" and any(M.ev(list(t.values())[0], c) for x in main.values()
                          for t in x["transitions"] if list(t)[0] == s)]
                # evaluate each target's predicate from the idle state's transition list
                preds = {list(t)[0]: M.ev(list(t.values())[0], c) for t in main["idle"]["transitions"]}
                if sum(preds.values()) > 1: err(f"ambiguous main-controller target for state={st} enraged={en} speed={spd}: {preds}")
notes.append(f"{len(anims)} animations, {len(ctrls)} controllers, {nexpr} molang expressions evaluated")

# 6. behaviour pack
ent = J["Krampus_BP/entities/krampus.json"]["minecraft:entity"]
if ent["description"]["identifier"] != "kr:krampus": err("BP identifier mismatch")
props = ent["description"]["properties"]; groups = ent["component_groups"]; events = ent["events"]
def walk(o, fn):
    if isinstance(o, dict):
        fn(o)
        for v in o.values(): walk(v, fn)
    elif isinstance(o, list):
        for v in o: walk(v, fn)
def ev_refs(o):
    for k in ("event",):
        if k in o and isinstance(o[k], str) and ":" in o[k] and o[k] not in events: err(f"event '{o[k]}' referenced but not defined")
    if o.get("test") in ("enum_property", "bool_property"):
        p = o["domain"]
        if p not in props: err(f"filter uses unknown property {p}")
        elif o["test"] == "enum_property" and o["value"] not in props[p]["values"]: err(f"enum value {o['value']} invalid for {p}")
    if "set_property" in o:
        for p, v in o["set_property"].items():
            if p not in props: err(f"set_property unknown {p}")
            elif props[p]["type"] == "enum" and v not in props[p]["values"]: err(f"set_property {p}={v} invalid")
            elif props[p]["type"] == "bool" and not isinstance(v, bool): err(f"set_property {p} must be bool")
    for k in ("add", "remove"):
        if k in o and isinstance(o[k], dict):
            for g in o[k].get("component_groups", []):
                if g not in groups: err(f"event uses unknown component group {g}")
walk(ent, ev_refs)
for st in props["kr:state"]["values"]:
    if not re.fullmatch(r"[a-z_]{1,32}", st): err(f"bad enum value {st}")
states_set = {v for v in props["kr:state"]["values"]}
used = set()
walk(J["Krampus_RP/animation_controllers/krampus.animation_controllers.json"], lambda o: None)
for cond in re.findall(r"q\.property\('kr:state'\) == '(\w+)'", json.dumps(ctrls)): used.add(cond)
if used - states_set: err(f"controllers test states not defined in BP: {used - states_set}")
lt = ent["components"]["minecraft:loot"]["table"]
if not os.path.exists(f"{BP}/{lt}"): err("loot table missing")
sr = J["Krampus_BP/spawn_rules/krampus.json"]["minecraft:spawn_rules"]["description"]["identifier"]
if sr != "kr:krampus": err("spawn rule identifier mismatch")
# simulate the server state machine: spawn -> detect -> hunt -> roar -> enrage -> head drop
def filt(f, state):
    if not f: return True
    if "all_of" in f: return all(filt(x, state) for x in f["all_of"])
    if "any_of" in f: return any(filt(x, state) for x in f["any_of"])
    if f["test"] in ("enum_property", "bool_property"):
        eq = state[f["domain"]] == f.get("value", True)
        return eq if f.get("operator", "==") in ("==", "equals") else not eq
    raise ValueError(f"cannot simulate filter {f}")
def fire(name, state):
    e = events[name]; seq = e.get("sequence", [e])
    for step in seq:
        if not filt(step.get("filters"), state): continue
        for p, v in step.get("set_property", {}).items(): state[p] = v
        for g in step.get("remove", {}).get("component_groups", []): state["groups"].discard(g)
        for g in step.get("add", {}).get("component_groups", []): state["groups"].add(g)
    return state
s = {"kr:state": "idle", "kr:enraged": False, "kr:headless": False, "groups": set()}
trace = []
for evn in ("minecraft:entity_spawned", "kr:crouch", "kr:detect", "kr:start_hunt", "kr:roar", "kr:end_roar",
            "kr:enrage", "kr:end_transform", "kr:head_drop", "kr:end_head_drop"):
    s = fire(evn, s); trace.append(f"{evn.split(':')[1]}->{s['kr:state']}{sorted(s['groups'])}")
    if evn == "kr:end_roar" and s["groups"] != {"kr_hunting"}: err(f"after first roar expected kr_hunting only: {s['groups']}")
    for g in s["groups"]:
        timer = groups[g].get("minecraft:timer")
        if timer and timer["time_down_event"]["event"] not in events: err(f"timer in {g} fires unknown event")
if not (s["kr:state"] == "hunting" and s["kr:enraged"] and s["kr:headless"] and s["groups"] == {"kr_hunting_enraged"}):
    err(f"state machine simulation ended wrong: {s}")
notes.append("state machine: " + " | ".join(trace))

print("\n".join("  - " + n for n in notes))
if errors:
    print(f"\nVALIDATION FAILED ({len(errors)} errors):"); print("\n".join(" * " + e for e in errors[:60])); sys.exit(1)
print("VALIDATION PASSED")
