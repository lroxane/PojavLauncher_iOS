"""Tiny Molang subset evaluator (enough to validate and preview this add-on)."""
import math, re
ALLOWED_Q = {"anim_time", "life_time", "modified_move_speed", "delta_time", "target_x_rotation", "target_y_rotation",
             "property", "hurt_time", "all_animations_finished", "is_alive", "modified_distance_moved"}
ALLOWED_V = {"attack_time"}
ALLOWED_M = {"sin", "cos", "abs", "max", "min", "clamp", "pow", "floor", "lerp", "sqrt"}
D = math.radians
FUNCS = {"m_sin": lambda a: math.sin(D(a)), "m_cos": lambda a: math.cos(D(a)), "m_abs": abs, "m_max": max, "m_min": min,
         "m_clamp": lambda v, a, b: max(a, min(b, v)), "m_pow": lambda a, b: math.pow(a, b), "m_floor": math.floor,
         "m_lerp": lambda a, b, t: a + (b - a) * t, "m_sqrt": math.sqrt}

def check_names(expr):
    errs = []
    for kind, name in re.findall(r"\b(q|query|v|variable|math)\.(\w+)", expr):
        ok = {"q": ALLOWED_Q, "query": ALLOWED_Q, "v": ALLOWED_V, "variable": ALLOWED_V, "math": ALLOWED_M}[kind]
        if name not in ok: errs.append(f"{kind}.{name}")
    if expr.count("(") != expr.count(")"): errs.append("unbalanced parentheses")
    return errs

def to_py(expr):
    e = expr
    e = re.sub(r"q\.property\(", "prop(", e)
    e = re.sub(r"\bmath\.(\w+)", r"m_\1", e)
    e = re.sub(r"\b(?:q|query)\.(\w+)", r"q_\1", e)
    e = re.sub(r"\b(?:v|variable)\.(\w+)", r"v_\1", e)
    e = e.replace("&&", " and ").replace("||", " or ")
    e = re.sub(r"!(?!=)", " not ", e)
    return e

def ev(expr, ctx):
    if isinstance(expr, (int, float)): return float(expr)
    env = dict(FUNCS); env.update(ctx)
    return eval(to_py(expr), {"__builtins__": {}}, env)

def ctx(anim_time=0.0, life=0.0, speed=0.0, state="idle", enraged=False, headless=False, hurt=0.0, attack=0.0, finished=False):
    props = {"kr:state": state, "kr:enraged": enraged, "kr:headless": headless}
    return {"q_anim_time": anim_time, "q_life_time": life, "q_modified_move_speed": speed, "q_delta_time": 0.05,
            "q_target_x_rotation": 0.0, "q_target_y_rotation": 0.0, "q_hurt_time": hurt, "q_all_animations_finished": finished,
            "q_is_alive": True, "q_modified_distance_moved": life * speed, "v_attack_time": attack, "prop": lambda k: props[k]}

def channel(ch, t, c):
    """evaluate a bone channel (list or keyframe dict) at time t -> [x,y,z]"""
    if isinstance(ch, list):
        return [ev(v, c) for v in ch]
    if isinstance(ch, (int, float, str)):
        v = ev(ch, c); return [v, v, v]
    keys = sorted((float(k), v) for k, v in ch.items())
    def val(v): v = v["post"] if isinstance(v, dict) else v; return channel(v, t, c)
    if t <= keys[0][0]: return val(keys[0][1])
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            a, b = val(v0), val(v1); f = (t - t0) / (t1 - t0) if t1 > t0 else 0
            return [x + (y - x) * f for x, y in zip(a, b)]
    return val(keys[-1][1])
