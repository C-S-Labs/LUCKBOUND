"""Targets for the weapon stance poses (build spec 7.9): what each key must achieve.

Read by tools/stance_fit.py (which solves arm angles from them with the real grip
transform) and by tools/stance_clips.py (timing). Angles: yaw is degrees from forward,
+ toward the character's RIGHT; pitch is degrees above horizontal. A tip target is
(azimuth, horizontal reach r, height h) in studs from the pelvis in the generator's
root space; the floor is about -2.8.

Key times of an attack follow its Timeline (L = S + A + R):
  ant 0.55 S, apex 0.85 S (optional), s = S (the Active window opens),
  m = S + A/2, e = S + A (Active ends), f = S + A + 0.4 R, then the idle at L.
"""

from __future__ import annotations

from grip_table import GRIPS, STANCE_GRIP


def pose(r, l, t=(0, 0, 0)):
    """r / l = (up, yaw, out, elbow) in degrees for the right / left arm;
    t = (rx, ry, rz) for the upper torso. `out` is OUTWARD for both arms."""
    ru, ry, ro, re = r
    lu, ly, lo, le = l
    return {
        "RightUpperArm": (ru, ry, ro),
        "RightLowerArm": (re,),
        "LeftUpperArm": (lu, ly, -lo),
        "LeftLowerArm": (le,),
        "UpperTorso": tuple(t),
    }


REST_LEFT = (10, 0, 10, 22)


def _clamp(v, a, b):
    return max(a, min(b, v))


def K(name, stance, torso, two, left=REST_LEFT, **kw):
    key = dict(name=name, grip=GRIPS[STANCE_GRIP[stance]], torso=tuple(torso), two=two, left=tuple(left))
    key.update(kw)
    return key


# === carries ==================================================================
# (name, torso, two-handed?, left arm if free, targets)

CARRY_DEFS = {
    "ONEHAND": [
        ("idle", (-3, 4, 0), False, REST_LEFT, dict(dir=(5, 15, 1), lo=(0, -30, 5, 15), hi=(25, 30, 25, 50))),
        ("run", (-6, 4, 0), False, (10, 0, 10, 28), dict(dir=(8, 28, 1), lo=(0, -30, 5, 30), hi=(45, 30, 25, 75))),
        ("sprint", (-14, 0, 0), False, (0, 0, 10, 70), dict(dir=(155, 20, 1))),
        ("lockon", (-6, -10, 0), False, (50, 0, 28, 70), dict(dir=(-5, 42, 1), hand=dict(y=0.3, z=-1.4, w=0.4))),
        ("equip_from", (-2, 6, 0), False, REST_LEFT, dict(dir=(25, -10, 1), lo=(0, -30, 5, 10), hi=(30, 30, 30, 45))),
        ("equip_mid", (-6, -6, 0), False, (20, 0, 14, 40), dict(dir=(0, 70, 1), hand=dict(y=2.4, w=0.4))),
    ],
    "SWORD2H": [
        ("idle", (-4, -6, 0), True, REST_LEFT, dict(dir=(0, 50, 1), hand=dict(x=0.5, y=0.2, z=-1.2, w=0.4))),
        ("run", (-8, -4, 0), True, REST_LEFT, dict(dir=(0, 38, 1), hand=dict(x=0.5, y=0.0, z=-1.2, w=0.4))),
        ("sprint", (-14, -6, 0), True, REST_LEFT, dict(dir=(40, 55, 1), hand=dict(x=0.9, y=-0.2, z=-0.6, w=0.4))),
        ("lockon", (-6, -10, 0), True, REST_LEFT, dict(dir=(0, 32, 1), hand=dict(x=0.4, y=0.4, z=-1.5, w=0.4))),
        ("equip_from", (-2, 6, 0), False, REST_LEFT, dict(dir=(20, -12, 1), lo=(0, -30, 5, 10), hi=(30, 30, 30, 45))),
        ("equip_mid", (-6, -6, 0), True, REST_LEFT, dict(dir=(0, 70, 1), hand=dict(y=1.8, w=0.3))),
    ],
    "HEAVY": [
        ("idle", (4, 8, 0), True, REST_LEFT, dict(dir=(150, 58, 1), hand=dict(x=0.9, y=1.3, z=-0.5, w=0.4))),
        ("run", (6, 6, 0), True, REST_LEFT, dict(dir=(155, 48, 1), hand=dict(x=0.9, y=1.0, z=-0.5, w=0.4))),
        ("sprint", (-10, 6, 0), True, REST_LEFT, dict(dir=(165, 30, 1), hand=dict(x=0.9, y=0.7, z=-0.3, w=0.4))),
        ("lockon", (-7, -6, 0), True, REST_LEFT, dict(dir=(15, 35, 1), hand=dict(x=0.5, y=0.6, z=-1.3, w=0.4))),
        ("equip_from", (0, 6, 0), False, REST_LEFT, dict(dir=(150, 25, 1), hand=dict(y=-0.4, w=0.3))),
        ("equip_mid", (-4, 0, 0), True, REST_LEFT, dict(dir=(150, 70, 1), hand=dict(y=1.8, w=0.3))),
    ],
    "POLEARM": [
        ("idle", (-2, -6, 0), False, REST_LEFT, dict(dir=(4, 45, 1), hand=dict(x=1.0, y=0.3, z=-0.8, w=0.5))),
        ("run", (-9, -6, 0), True, REST_LEFT, dict(dir=(0, 22, 1), hand=dict(x=0.9, y=0.2, z=-1.2, w=0.4))),
        ("sprint", (-16, -4, 0), True, REST_LEFT, dict(dir=(0, 8, 1), hand=dict(x=0.9, y=-0.1, z=-1.0, w=0.4))),
        ("lockon", (-6, -14, 0), True, REST_LEFT, dict(dir=(0, 14, 1), hand=dict(x=0.8, y=0.4, z=-1.3, w=0.4))),
        ("equip_from", (-2, 6, 0), False, REST_LEFT, dict(dir=(10, 35, 1), hand=dict(y=-0.3, w=0.3))),
        ("equip_mid", (-6, -6, 0), True, REST_LEFT, dict(dir=(0, 60, 1), hand=dict(y=1.4, w=0.3))),
    ],
    "CASTER": [
        ("idle", (0, 4, 0), False, (6, 0, 10, 16), dict(dir=(10, 76, 1), butty=-2.65, hand=dict(x=1.2, w=0.3))),
        ("walk", (-2, 0, 0), False, (8, 0, 10, 20), dict(dir=(10, 70, 1), hand=dict(x=1.2, w=0.3))),
        ("run", (-6, 0, 0), True, REST_LEFT, dict(dir=(5, 48, 1), hand=dict(x=0.8, y=0.4, z=-1.0, w=0.4))),
        ("sprint", (-12, 0, 0), True, REST_LEFT, dict(dir=(5, 40, 1), hand=dict(x=0.8, y=0.2, z=-0.9, w=0.4))),
        ("lockon", (-4, -8, 0), True, REST_LEFT, dict(dir=(0, 42, 1), hand=dict(x=0.6, y=0.6, z=-1.3, w=0.4))),
        ("equip_from", (-2, 4, 0), False, REST_LEFT, dict(dir=(20, 40, 1), hand=dict(y=-0.4, w=0.3))),
        ("equip_mid", (-4, 0, 0), True, REST_LEFT, dict(dir=(0, 75, 1), hand=dict(y=2.0, w=0.3))),
    ],
    "CASTMELEE": [
        ("idle", (-3, -8, 0), True, REST_LEFT, dict(dir=(-10, 48, 1), hand=dict(x=0.6, y=0.5, z=-1.0, w=0.4))),
        ("run", (-8, -6, 0), True, REST_LEFT, dict(dir=(-8, 36, 1), hand=dict(x=0.6, y=0.2, z=-1.1, w=0.4))),
        ("sprint", (-14, -4, 0), True, REST_LEFT, dict(dir=(-8, 26, 1), hand=dict(x=0.7, y=-0.1, z=-0.9, w=0.4))),
        ("lockon", (-6, -10, 0), True, REST_LEFT, dict(dir=(-5, 40, 1), hand=dict(x=0.5, y=0.5, z=-1.3, w=0.4))),
        ("equip_from", (-2, 4, 0), False, REST_LEFT, dict(dir=(25, 15, 1), hand=dict(y=-0.5, w=0.3))),
        ("equip_mid", (-4, 0, 0), True, REST_LEFT, dict(dir=(0, 70, 1), hand=dict(y=1.8, w=0.3))),
    ],
}
# gaits that reuse another key's pose
CARRY_ALIAS = {
    ("ONEHAND", "walk"): "idle",
    ("SWORD2H", "walk"): "idle",
    ("HEAVY", "walk"): "idle",
    ("POLEARM", "walk"): "idle",
    ("CASTMELEE", "walk"): "idle",
}


# === attacks ==================================================================
# Each attack: stance, (S, A, R), two-handed?, free left arm, phases
# [(phase, spec)], spec: tip=(az, r, h) | dir | hand | pts | torso | orb=(x,y,z)


def T(az, r, h, **kw):
    kw["tip"] = (az, r, h)
    return kw


def O(x, y, z, **kw):
    kw["orb"] = (x, y, z)
    return kw


ATTACK_DEFS = {
    # --- one-handed sword -------------------------------------------------
    "SWEEP_L1": ("ONEHAND", (0.16, 0.16, 0.30), False, REST_LEFT, [
        ("ant", T(125, 5.5, 2.2)), ("s", T(95, 6.5, 1.6)), ("m", T(10, 7.0, 1.0)),
        ("e", T(-75, 6.5, 0.8)), ("f", T(-105, 5.5, 1.6)),
    ]),
    "SWEEP_L2": ("ONEHAND", (0.14, 0.18, 0.36), False, REST_LEFT, [
        ("ant", T(-110, 5.5, 1.8)), ("s", T(-80, 6.5, 1.0)), ("m", T(5, 7.0, 0.9)),
        ("e", T(95, 6.5, 1.2)), ("f", T(120, 5.5, 1.8)),
    ]),
    "SWEEP_L3": ("ONEHAND", (0.20, 0.18, 0.40), False, REST_LEFT, [
        ("ant", T(70, 3.5, 5.2)), ("s", T(55, 5.0, 4.5)), ("m", T(10, 6.0, 2.5)),
        ("e", T(-35, 6.5, 0.0)), ("f", T(-45, 6.5, -0.5)),
    ]),
    "SWEEP_H1": ("ONEHAND", (0.32, 0.20, 0.42), False, REST_LEFT, [
        ("ant", T(120, 4.0, 4.5)), ("s", T(100, 6.0, 2.5)), ("m", T(10, 7.0, 1.2)),
        ("e", T(-70, 6.5, -0.2)), ("f", T(-85, 6.0, 0.5)),
    ]),
    # --- two-handed sword -------------------------------------------------
    "SWEEP2H_L1": ("SWORD2H", (0.24, 0.18, 0.42), True, REST_LEFT, [
        ("ant", T(115, 5.0, 2.5)), ("s", T(90, 6.0, 1.5)), ("m", T(10, 6.5, 0.8)),
        ("e", T(-70, 6.0, 0.6)), ("f", T(-90, 5.5, 1.4)),
    ]),
    "SWEEP2H_L2": ("SWORD2H", (0.22, 0.18, 0.46), True, REST_LEFT, [
        ("ant", T(-105, 5.0, 2.0)), ("s", T(-80, 6.0, 1.2)), ("m", T(5, 6.5, 0.8)),
        ("e", T(90, 6.0, 1.0)), ("f", T(110, 5.5, 1.6)),
    ]),
    "SWEEP2H_H1": ("SWORD2H", (0.36, 0.22, 0.50), True, REST_LEFT, [
        ("ant", T(100, 4.0, 5.0)), ("s", T(90, 5.0, 3.2)), ("m", T(0, 6.5, 1.5)),
        ("e", T(-90, 6.0, 0.2)), ("f", T(-105, 5.5, 0.8)),
    ]),
    # --- greatsword -------------------------------------------------------
    "HEAVY_L1": ("HEAVY", (0.45, 0.22, 0.60), True, REST_LEFT, [
        ("ant", T(125, 3.5, 6.6)), ("s", T(105, 5.0, 4.5)), ("m", T(10, 7.0, 1.8)),
        ("e", T(-85, 7.0, -0.6)), ("f", T(-100, 6.0, 0.2)),
    ]),
    "HEAVY_L2": ("HEAVY", (0.40, 0.22, 0.65), True, REST_LEFT, [
        ("ant", T(-115, 3.5, 6.0)), ("s", T(-85, 5.0, 3.8)), ("m", T(5, 7.0, 1.4)),
        ("e", T(100, 7.0, -0.4)), ("f", T(115, 6.0, 0.4)),
    ]),
    "HEAVY_H1": ("HEAVY", (0.80, 0.22, 0.90), True, REST_LEFT, [
        ("ant", T(175, 5.5, 5.5, torso=(8, 0, 0))), ("s", T(30, 4.5, 5.4, torso=(10, -6, 0))),
        ("m", T(0, 7.2, 1.0, torso=(-18, 0, 0))), ("e", T(-30, 6.4, -1.5, torso=(-30, 4, 0))),
        ("f", T(-20, 6.4, -1.5, torso=(-26, 2, 0))),
    ]),
    # --- spear ------------------------------------------------------------
    "THRUST_L1": ("POLEARM", (0.22, 0.12, 0.46), True, REST_LEFT, [
        ("ant", dict(dir=(0, 6, 1), hand=dict(x=1.0, y=0.4, z=0.3, w=0.35), torso=(-2, -20, 0))),
        ("s", dict(dir=(0, 5, 1), hand=dict(x=1.0, y=0.4, z=0.0, w=0.35), torso=(-3, -20, 0))),
        ("m", dict(dir=(0, 4, 1), hand=dict(x=0.9, y=0.4, z=-1.8, w=0.35), torso=(-12, 10, 0))),
        ("e", dict(dir=(0, 3, 1), hand=dict(x=0.9, y=0.4, z=-2.5, w=0.35), torso=(-14, 12, 0))),
        ("f", dict(dir=(0, 4, 1), hand=dict(x=0.9, y=0.4, z=-1.3, w=0.35), torso=(-5, -4, 0))),
    ]),
    "THRUST_L3": ("POLEARM", (0.26, 0.14, 0.55), True, REST_LEFT, [
        ("ant", dict(dir=(-6, 2, 1), hand=dict(x=1.0, y=0.0, z=0.6, w=0.35), torso=(0, -26, 0))),
        ("s", dict(dir=(-4, 2, 1), hand=dict(x=1.0, y=0.0, z=0.2, w=0.35), torso=(-2, -26, 0))),
        ("m", dict(dir=(0, 2, 1), hand=dict(x=0.9, y=0.0, z=-2.2, w=0.35), torso=(-16, 12, 0))),
        ("e", dict(dir=(0, 1, 1), hand=dict(x=0.9, y=0.0, z=-2.9, w=0.35), torso=(-20, 14, 0))),
        ("f", dict(dir=(0, 3, 1), hand=dict(x=0.9, y=0.2, z=-1.5, w=0.35), torso=(-8, 0, 0))),
    ]),
    "THRUST_H1": ("POLEARM", (0.34, 0.18, 0.50), True, REST_LEFT, [
        ("ant", T(105, 6.0, 1.4)), ("s", T(85, 6.5, 1.2)), ("m", T(10, 7.5, 0.9)),
        ("e", T(-65, 6.5, 0.8)), ("f", T(-80, 6.5, 1.2)),
    ]),
    # --- staff: cast ------------------------------------------------------
    "CAST_L1": ("CASTER", (0.35, 0.08, 0.50), False, (10, 0, 12, 20), [
        ("ant", O(1.2, 4.8, -1.5, torso=(4, -4, 0))),
        ("s", O(1.0, 3.0, -4.3, torso=(-8, 6, 0))), ("m", O(1.0, 3.0, -4.6, torso=(-10, 6, 0))),
        ("e", O(1.0, 2.8, -4.5, torso=(-10, 6, 0))), ("f", O(1.0, 3.0, -3.5, torso=(-4, 2, 0))),
    ]),
    "CAST_H1": ("CASTER", (0.60, 0.10, 0.70), True, REST_LEFT, [
        ("ant", O(0.6, 5.0, -0.8, torso=(6, 0, 0))), ("apex", O(0.4, 5.8, -0.8, torso=(10, 0, 0))),
        ("s", O(1.0, 3.0, -4.3, torso=(-14, 0, 0))), ("m", O(1.0, 2.4, -4.6, torso=(-24, 0, 0))),
        ("e", O(1.0, 1.7, -4.4, torso=(-28, 0, 0))), ("f", O(1.0, 2.6, -3.6, torso=(-14, 0, 0))),
    ]),
    # --- staff: quarterstaff ----------------------------------------------
    "CAST_S1": ("CASTMELEE", (0.26, 0.18, 0.46), True, REST_LEFT, [
        ("ant", T(115, 3.5, 1.5)), ("s", T(90, 5.5, 1.2)), ("m", T(10, 6.0, 0.8)),
        ("e", T(-70, 5.5, 0.6)), ("f", T(-95, 4.5, 1.0)),
    ]),
    "CAST_S2": ("CASTMELEE", (0.30, 0.14, 0.50), True, REST_LEFT, [
        ("ant", T(170, 3.0, 5.0, torso=(8, 0, 0))), ("s", T(15, 3.5, 6.0, torso=(10, -4, 0))),
        ("m", T(0, 5.5, 1.8, torso=(-16, 0, 0))), ("e", T(-15, 6.2, -1.6, torso=(-28, 2, 0))),
        ("f", T(-10, 5.6, -1.6, torso=(-22, 1, 0))),
    ]),
}

# Order the keys of one attack are fitted in, and the timing of each phase.
PHASE_ORDER = ("ant", "apex", "s", "m", "e", "f")


def phase_times(S, A, R):
    L = S + A + R
    return {
        "ant": 0.55 * S / L,
        "apex": 0.85 * S / L,
        "s": S / L,
        "m": (S + A / 2) / L,
        "e": (S + A) / L,
        "f": (S + A + 0.4 * R) / L,
    }


def attack_keys(aid):
    stance, (S, A, R), two, left, phases = ATTACK_DEFS[aid]
    out = []
    for phase, spec in phases:
        sp = dict(spec)
        pts = []
        torso = sp.pop("torso", None)
        tip = sp.pop("tip", None)
        orb = sp.pop("orb", None)
        grip = GRIPS[STANCE_GRIP[stance]]
        if tip is not None:
            az, r, h = tip
            pts.append((grip["hi"], dict(az=az, r=r, y=h), 1.0))
            if torso is None:
                torso = (_clamp((h - 1.2) * 2.0, -16, 8), -0.45 * _clamp(az, -110, 110), 0)
        if orb is not None:
            pts.append((3.6, dict(x=orb[0], y=orb[1], z=orb[2]), 1.0))
        if torso is None:
            torso = (0, 0, 0)
        out.append(K(f"{aid}.{phase}", stance, torso, two, left, pts=pts, **sp))
    return out


def _carry_keys(stance):
    return [K(f"{stance}.{n}", stance, t, two, left, **kw) for (n, t, two, left, kw) in CARRY_DEFS[stance]]


GROUPS = []
for _stance in CARRY_DEFS:
    GROUPS.append({"init": (10, 0, 12, 30, 20, 0, 12, 40), "keys": _carry_keys(_stance)})
for _aid, _d in ATTACK_DEFS.items():
    GROUPS.append({"init_from": f"{_d[0]}.idle", "keys": attack_keys(_aid)})
