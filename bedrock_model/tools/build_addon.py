"""Packs Bellhollow into a Minecraft Bedrock add-on:
  dist/Bellhollow_RP.mcpack, dist/Bellhollow_BP.mcpack, dist/Bellhollow.mcaddon
usage: python3 tools/build_addon.py   (run from bedrock_model/)"""
import json, os, shutil, uuid, zipfile
from PIL import Image

NS = "bh:bellhollow"
VER = [1, 0, 0]
ENGINE = [1, 21, 0]
# fixed UUIDs so re-importing updates the same packs instead of creating duplicates
U = {k: str(uuid.uuid5(uuid.NAMESPACE_URL, "bellhollow-addon-" + k)) for k in ("rp", "rp_mod", "bp", "bp_mod")}
BUILD = "build"; DIST = "dist"
shutil.rmtree(BUILD, ignore_errors=True); os.makedirs(DIST, exist_ok=True)

def w(path, obj):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(obj if isinstance(obj, str) else json.dumps(obj, indent=2, ensure_ascii=False))

RP, BP = f"{BUILD}/Bellhollow_RP", f"{BUILD}/Bellhollow_BP"

# ---------------- resource pack ----------------
w(f"{RP}/manifest.json", {"format_version": 2, "header": {
    "name": "Bellhollow §7(Resources)", "description": "Bellhollow – the bell-headed giant",
    "uuid": U["rp"], "version": VER, "min_engine_version": ENGINE},
    "modules": [{"type": "resources", "uuid": U["rp_mod"], "version": VER}],
    "dependencies": [{"uuid": U["bp"], "version": VER}]})
shutil.copy("bellhollow.geo.json", f"{RP}/models/entity/bellhollow.geo.json") if os.makedirs(f"{RP}/models/entity", exist_ok=True) is None else None
os.makedirs(f"{RP}/textures/entity", exist_ok=True)
shutil.copy("bellhollow.png", f"{RP}/textures/entity/bellhollow.png")

w(f"{RP}/entity/bellhollow.entity.json", {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
    "identifier": NS,
    "materials": {"default": "entity_alphatest"},
    "textures": {"default": "textures/entity/bellhollow"},
    "geometry": {"default": "geometry.bellhollow"},
    "animations": {"idle": "animation.bellhollow.idle", "walk": "animation.bellhollow.walk",
                   "look": "animation.bellhollow.look", "attack": "animation.bellhollow.attack"},
    "scripts": {"animate": ["idle", "look", {"walk": "q.modified_move_speed * 1.6"},
                            {"attack": "v.attack_time > 0.0"}]},
    "render_controllers": ["controller.render.default"],
    "spawn_egg": {"base_color": "#2b1e19", "overlay_color": "#8a5a2b"}}}})

sin = lambda spd, amp, ph=0, t="q.life_time": f"math.sin({t} * {spd} + {ph}) * {amp}"
WALK_T = "q.modified_distance_moved * 9"            # stride phase follows real ground covered
def wk(amp, ph=0): return f"math.sin({WALK_T} + {ph}) * {amp}"
w(f"{RP}/animations/bellhollow.animation.json", {"format_version": "1.8.0", "animations": {
    "animation.bellhollow.idle": {"loop": True, "bones": {
        "chest": {"rotation": [sin(40, 1.5), 0, 0]},                                   # slow breathing
        "neck": {"rotation": [sin(23, 2), sin(11, 4), 0]},
        "neck2": {"rotation": [sin(17, 3, 40), sin(9, 7, 20), sin(13, 3)]},            # head creeps around
        "head": {"rotation": [0, 0, f"{sin(7, 4)} + math.sin(q.life_time * 230) * (math.sin(q.life_time * 3) > 0.93 ? 6 : 0)"]},  # sudden twitches
        "clapper": {"rotation": [sin(60, 6), 0, sin(45, 8, 90)]},
        "jaw": {"rotation": [f"{sin(30, 10)} + 6", 0, 0]},
        "leftArm": {"rotation": [sin(20, 2), 0, sin(25, 1.5)]},
        "rightArm": {"rotation": [sin(20, 2.5, 120), 0, sin(25, 1.5, 60)]},
        "leftFinger0_0": {"rotation": [sin(50, 6), 0, 0]}, "leftFinger2_0": {"rotation": [sin(50, 6, 90), 0, 0]},
        "rightFinger1_0": {"rotation": [sin(45, 8, 30), 0, 0]}, "rightFinger3_0": {"rotation": [sin(45, 8, 150), 0, 0]}}},
    "animation.bellhollow.walk": {"loop": True, "bones": {
        "leftLeg": {"rotation": [wk(22), 0, 0]}, "rightLeg": {"rotation": [wk(-22), 0, 0]},
        "leftShin": {"rotation": [f"math.max(0, {wk(-28, 60)})", 0, 0]},
        "rightShin": {"rotation": [f"math.max(0, {wk(28, 60)})", 0, 0]},
        "leftArm": {"rotation": [wk(-16), 0, 0]}, "rightArm": {"rotation": [wk(16), 0, 0]},
        "leftForearm": {"rotation": [wk(-8, 40), 0, 0]}, "rightForearm": {"rotation": [wk(8, 40), 0, 0]},
        "waist": {"rotation": [0, wk(5), 0], "position": [0, f"math.abs({wk(1.2)})", 0]},
        "chest": {"rotation": [0, wk(-6), wk(2)]},
        "neck2": {"rotation": [wk(3, 90), 0, wk(-4)]},
        "clapper": {"rotation": [wk(14, 30), 0, wk(10)]}}},
    "animation.bellhollow.look": {"loop": True, "bones": {
        "neck": {"rotation": ["q.target_x_rotation * 0.3", "q.target_y_rotation * 0.4", 0]},
        "neck2": {"rotation": ["q.target_x_rotation * 0.3", "q.target_y_rotation * 0.4", 0]}}},
    "animation.bellhollow.attack": {"loop": True, "bones": {
        "rightArm": {"rotation": ["math.sin(v.attack_time * 180) * -70", 0, "math.sin(v.attack_time * 180) * 15"]},
        "rightForearm": {"rotation": ["math.sin(v.attack_time * 180) * -30", 0, 0]},
        "neck2": {"rotation": ["math.sin(v.attack_time * 180) * 25", 0, 0]},
        "jaw": {"rotation": ["math.sin(v.attack_time * 180) * 40", 0, 0]}}}}})

lang = {"en_US": ("Bellhollow", "Spawn Bellhollow"), "vi_VN": ("Bellhollow", "Triệu hồi Bellhollow")}
for code, (name, egg) in lang.items():
    w(f"{RP}/texts/{code}.lang", f"entity.{NS}.name={name}\nitem.spawn_egg.entity.{NS}.name={egg}\n")
w(f"{RP}/texts/languages.json", list(lang))

# ---------------- behavior pack ----------------
w(f"{BP}/manifest.json", {"format_version": 2, "header": {
    "name": "Bellhollow §7(Behavior)", "description": "Bellhollow – the bell-headed giant",
    "uuid": U["bp"], "version": VER, "min_engine_version": ENGINE},
    "modules": [{"type": "data", "uuid": U["bp_mod"], "version": VER}],
    "dependencies": [{"uuid": U["rp"], "version": VER}]})
w(f"{BP}/entities/bellhollow.json", {"format_version": "1.21.0", "minecraft:entity": {
    "description": {"identifier": NS, "is_spawnable": True, "is_summonable": True, "is_experimental": False},
    "components": {
        "minecraft:type_family": {"family": ["bellhollow", "monster", "mob"]},
        "minecraft:health": {"value": 300, "max": 300},
        "minecraft:attack": {"damage": 14},
        "minecraft:collision_box": {"width": 1.6, "height": 11.5},
        "minecraft:movement": {"value": 0.3},
        "minecraft:movement.basic": {},
        "minecraft:navigation.walk": {"can_walk": True, "avoid_water": True, "can_pass_doors": False, "can_open_doors": False},
        "minecraft:jump.static": {},
        "minecraft:can_climb": {},
        "minecraft:physics": {},
        "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
        "minecraft:knockback_resistance": {"value": 1.0},
        "minecraft:follow_range": {"value": 64, "max": 64},
        "minecraft:fall_damage": {"value": 0.0},
        "minecraft:nameable": {},
        "minecraft:loot": {"table": "loot_tables/entities/bellhollow.json"},
        "minecraft:despawn": {"despawn_from_distance": {"min_distance": 96, "max_distance": 160}},
        "minecraft:behavior.hurt_by_target": {"priority": 1},
        "minecraft:behavior.nearest_attackable_target": {"priority": 2, "must_see": False, "within_radius": 48,
            "entity_types": [{"filters": {"test": "is_family", "subject": "other", "value": "player"}, "max_dist": 48}]},
        "minecraft:behavior.melee_attack": {"priority": 3, "speed_multiplier": 1.25, "track_target": True, "reach_multiplier": 3.5},
        "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.6, "interval": 200},
        "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 32, "probability": 0.4},
        "minecraft:behavior.random_look_around": {"priority": 8}}}})
w(f"{BP}/loot_tables/entities/bellhollow.json", {"pools": [
    {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:bone", "weight": 1,
        "functions": [{"function": "set_count", "count": {"min": 4, "max": 10}}]}]},
    {"rolls": 1, "entries": [{"type": "item", "name": "minecraft:copper_ingot", "weight": 1,
        "functions": [{"function": "set_count", "count": {"min": 2, "max": 6}}]}]}]})
# rare night spawn on the surface of open/wooded biomes, at most one nearby
w(f"{BP}/spawn_rules/bellhollow.json", {"format_version": "1.8.0", "minecraft:spawn_rules": {
    "description": {"identifier": NS, "population_control": "monster"},
    "conditions": [{
        "minecraft:spawns_on_surface": {}, "minecraft:spawns_on_block_filter": ["minecraft:grass_block", "minecraft:dirt", "minecraft:podzol"],
        "minecraft:brightness_filter": {"min": 0, "max": 7, "adjust_for_weather": True},
        "minecraft:difficulty_filter": {"min": "easy", "max": "hard"},
        "minecraft:weight": {"default": 2},
        "minecraft:herd": {"min_size": 1, "max_size": 1},
        "minecraft:density_limit": {"surface": 1},
        "minecraft:biome_filter": {"any_of": [{"test": "has_biome_tag", "value": "plains"},
                                               {"test": "has_biome_tag", "value": "forest"},
                                               {"test": "has_biome_tag", "value": "taiga"}]}}]}})

# ---------------- pack icons (cropped from the render of the head) ----------------
icon = Image.open("render.png").convert("RGB")
W = icon.width // 5
head = icon.crop((W * 4, 120, W * 5, 120 + W)).resize((256, 256), Image.LANCZOS)
for p in (RP, BP): head.save(f"{p}/pack_icon.png")

# ---------------- zip ----------------
def zipdir(src, dst, prefix=""):
    with zipfile.ZipFile(dst, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(src):
            for fn in sorted(files):
                full = os.path.join(root, fn)
                z.write(full, os.path.join(prefix, os.path.relpath(full, src)))
zipdir(RP, f"{DIST}/Bellhollow_RP.mcpack"); zipdir(BP, f"{DIST}/Bellhollow_BP.mcpack")
with zipfile.ZipFile(f"{DIST}/Bellhollow.mcaddon", "w", zipfile.ZIP_DEFLATED) as z:
    for p in (RP, BP):
        for root, _, files in os.walk(p):
            for fn in sorted(files):
                full = os.path.join(root, fn); z.write(full, os.path.relpath(full, BUILD))
print("built:", sorted(os.listdir(DIST)))
