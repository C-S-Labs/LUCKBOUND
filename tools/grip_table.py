"""The weapon grip table of the stance clips, and its drift check against the game data.

GRIPS must equal the Grip data in src/shared/Content/Weapons/Fixtures.luau (the default
Grip of each weapon and every AltGrips entry). `check_table()` parses that file with
regular expressions and fails on any difference, so the animation tools and the game
data cannot drift apart. No dependency on the generator (it is imported by it).

    python tools/grip_table.py        # runs the check
"""

from __future__ import annotations

import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEAPONS_DIR = os.path.join(ROOT, "src", "shared", "Content", "Weapons")
WEAPONS_LUAU = WEAPONS_DIR  # kept for old imports; use open_weapons()


def open_weapons():
    """A file-like object over the concatenated source of every weapon file (one per weapon)."""
    import io

    parts = []
    for name in sorted(os.listdir(WEAPONS_DIR)):
        if name.endswith(".luau") and name != "init.luau":
            with open(os.path.join(WEAPONS_DIR, name), encoding="utf-8") as fh:
                parts.append(fh.read())
    return io.StringIO("\n".join(parts))


# rot = Grip.Rotation (deg), g = Grip.Offset (weapon-local studs: the point in the
# fist), lo / hi = the weapon's extent along its +Y (butt, tip) in root-part-local
# studs, left = the weapon-local y the LEFT hand holds (None = one-handed grip).
GRIPS = {
    ("FIXTURE_SWEEP", "ONE"): dict(rot=(-15, 90, 0), g=(0, 0, 0), lo=-0.55, hi=5.0, left=None),
    ("FIXTURE_SWEEP", "TWO"): dict(rot=(-25, 75, 0), g=(0, 0.4, 0), lo=-0.55, hi=5.0, left=-0.3),
    ("FIXTURE_HEAVY", "ONE"): dict(rot=(-20, 75, 0), g=(0, 0.35, 0), lo=-0.9, hi=7.3, left=None),
    ("FIXTURE_HEAVY", "TWO"): dict(rot=(-20, 75, 0), g=(0, 0.35, 0), lo=-0.9, hi=7.3, left=-0.75),
    ("FIXTURE_THRUST", "ONE"): dict(rot=(-40, 0, 0), g=(0, -2.6, 0), lo=-4.5, hi=6.5, left=None),
    ("FIXTURE_THRUST", "TWO"): dict(rot=(-40, 0, 0), g=(0, -2.6, 0), lo=-4.5, hi=6.5, left=-0.3, left_slide=True),
    ("FIXTURE_CAST", "ONE"): dict(rot=(30, 0, 0), g=(0, -0.9, 0), lo=-3.25, hi=4.25, left=0.4),
    ("FIXTURE_CAST", "TWO"): dict(rot=(-25, 0, 0), g=(0, -0.5, 0), lo=-3.25, hi=4.25, left=0.5),
}
# stance key (the PreviewKey prefix STANCE_<key>_...) -> (weapon, grip)
STANCE_GRIP = {
    "ONEHAND": ("FIXTURE_SWEEP", "ONE"),
    "SWORD2H": ("FIXTURE_SWEEP", "TWO"),
    "HEAVY": ("FIXTURE_HEAVY", "TWO"),
    "HEAVY1H": ("FIXTURE_HEAVY", "ONE"),
    "POLEARM": ("FIXTURE_THRUST", "TWO"),
    "POLEARM1H": ("FIXTURE_THRUST", "ONE"),
    "CASTER": ("FIXTURE_CAST", "ONE"),
    "CASTMELEE": ("FIXTURE_CAST", "TWO"),
}

_VEC = r"\{\s*X\s*=\s*(-?[\d.]+)\s*,\s*Y\s*=\s*(-?[\d.]+)\s*,\s*Z\s*=\s*(-?[\d.]+)\s*\}"
_GRIP = re.compile(r"Grip\s*=\s*\{\s*Offset\s*=\s*" + _VEC + r"\s*,\s*Rotation\s*=\s*" + _VEC + r"\s*\}")
_ALT = re.compile(r"\b(ONE|TWO)\s*=\s*\{")


def _grip_of(match):
    v = [float(x) for x in match.groups()]
    return {"g": tuple(v[:3]), "rot": tuple(v[3:])}


def parse_luau_grips(text=None):
    """{(weaponId, 'ONE'|'TWO'): {'rot', 'g'}} from Fixtures.luau. A weapon's default
    grip is its top-level Grip (named by GripId, default ONE); an AltGrips entry with
    no Grip of its own inherits the default's."""
    if text is None:
        with open_weapons() as f:
            text = f.read()
    out = {}
    for block in re.split(r'\n\t\{\n\t\tId = "', text)[1:]:
        wid = block.split('"', 1)[0]
        alt_at = block.find("AltGrips")
        head = block if alt_at < 0 else block[:alt_at]
        m = _GRIP.search(head)
        if not m:
            continue
        gid = re.search(r'GripId\s*=\s*"(\w+)"', head)
        default = _grip_of(m)
        out[(wid, gid.group(1) if gid else "ONE")] = default
        if alt_at < 0:
            continue
        alt = block[alt_at:]
        starts = list(_ALT.finditer(alt))
        for i, am in enumerate(starts):
            seg = alt[am.end() : starts[i + 1].start() if i + 1 < len(starts) else len(alt)]
            gm = _GRIP.search(seg)
            out[(wid, am.group(1))] = _grip_of(gm) if gm else dict(default)
    return out


def parse_attacks(text=None):
    """{attackId: {Kind, Reach, StartAngle, EndAngle, BladeWidthDegrees, Startup,
    Active, Recovery, PreviewKey}} from Fixtures.luau."""
    if text is None:
        with open_weapons() as f:
            text = f.read()
    out = {}
    parts = re.split(r'\n\t+\w+ = \{\n\t+Id = "', text)[1:]
    for seg in parts:
        aid = seg.split('"', 1)[0]
        seg = seg.split("Impact", 1)[0]

        def num(name):
            m = re.search(name + r"\s*=\s*(-?[\d.]+)", seg)
            return float(m.group(1)) if m else None

        kind = re.search(r'Kind = "(\w+)"', seg)
        key = re.search(r'PreviewKey = "(\w+)"', seg)
        out[aid] = dict(
            Kind=kind.group(1) if kind else None,
            Reach=num("Reach"),
            StartAngle=num("StartAngle"),
            EndAngle=num("EndAngle"),
            BladeWidthDegrees=num("BladeWidthDegrees"),
            Startup=num("StartupSeconds"),
            Active=num("ActiveSeconds"),
            Recovery=num("RecoverySeconds"),
            PreviewKey=key.group(1) if key else None,
        )
    return out


STANCES_LUAU = os.path.join(ROOT, "src", "shared", "Content", "Animations", "Stances", "Fixtures.luau")
CARRY_SLOTS = ("IDLE", "WALK", "RUN", "SPRINT", "LOCKON", "EQUIP")


def expected_clip_names():
    """Every STANCE_* PreviewKey the game data names: the six carry slots of each
    stance (carry("X") in Stances/Fixtures.luau) and each attack's PreviewKey."""
    with open(STANCES_LUAU, encoding="utf-8") as f:
        text = f.read()
    names = set()
    for prefix, sheathes in re.findall(r'carry\("(\w+)"(, true)?\)', text):
        names.update(f"STANCE_{prefix}_{slot}" for slot in CARRY_SLOTS)
        if sheathes:  # carry("X", true): a weapon with a holster also has the sheathe clip (spec 7.10)
            names.add(f"STANCE_{prefix}_UNEQUIP")
    for a in parse_attacks().values():
        if a["PreviewKey"]:
            names.add(a["PreviewKey"])
    return names


def check_clip_names(produced):
    """The clips tools/stance_clips.py produces must be exactly the PreviewKeys the game data names."""
    want = expected_clip_names()
    extra, missing = sorted(set(produced) - want), sorted(want - set(produced))
    if extra or missing:
        raise SystemExit(f"stance clip names drift: unused clips {extra}; PreviewKeys with no clip {missing}")


def check_table(attack_defs=None):
    """Raises SystemExit if the grip table above (or, when given, the attack timings
    of tools/stance_specs.py) differs from Fixtures.luau."""
    luau = parse_luau_grips()
    errors = []
    for key, grip in GRIPS.items():
        got = luau.get(key)
        if got is None:
            errors.append(f"{key}: no such Grip in Fixtures.luau")
            continue
        for field in ("rot", "g"):
            if any(abs(a - b) > 1e-6 for a, b in zip(got[field], grip[field])):
                errors.append(f"{key}.{field}: Fixtures.luau {got[field]} != tools {grip[field]}")
    if attack_defs is not None:
        luau_attacks = parse_attacks()
        for aid, d in attack_defs.items():
            got = luau_attacks.get(aid)
            if got is None:
                errors.append(f"attack {aid}: not in Fixtures.luau")
                continue
            for name, want in zip(("Startup", "Active", "Recovery"), d[1]):
                if abs(got[name] - want) > 1e-6:
                    errors.append(f"attack {aid}.{name}: Fixtures.luau {got[name]} != specs {want}")
            if got["PreviewKey"] != f"STANCE_ATK_{aid}":
                errors.append(f"attack {aid}: PreviewKey {got['PreviewKey']}")
    for key in luau:
        if key not in GRIPS:
            errors.append(f"{key}: in Fixtures.luau but missing from tools/grip_table.py GRIPS")
    if errors:
        raise SystemExit("grip table drift:\n  " + "\n  ".join(errors))


_PART = re.compile(
    r'part\(\s*"(\w+)"\s*,\s*"(\w+)"\s*,\s*' + _VEC + r"\s*,\s*" + _VEC + r"\s*,\s*(\w+)", re.S
)


def parse_models(text=None):
    """{weaponId: {'cls', 'length', 'parts': [{name, shape, size, offset, color}]}} from Fixtures.luau
    (weapon-local studs; every part sits on the weapon's +Y axis)."""
    if text is None:
        with open_weapons() as f:
            text = f.read()
    out = {}
    for block in re.split(r'\n\t\{\n\t\tId = "', text)[1:]:
        wid = block.split('"', 1)[0]
        cls = re.search(r'Class = "(\w+)"', block)
        ln = re.search(r"LengthStuds = ([\d.]+)", block)
        model = block.split("Model = {", 1)[1].split("GripId", 1)[0] if "Model = {" in block else ""
        parts = []
        for m in _PART.finditer(model):
            v = [float(x) for x in m.groups()[2:8]]
            parts.append(dict(name=m.group(1), shape=m.group(2), size=tuple(v[:3]), offset=tuple(v[3:6]), color=m.group(9)))
        out[wid] = dict(cls=cls.group(1) if cls else "", length=float(ln.group(1)) if ln else 0.0, parts=parts)
    return out


def parse_combo(text=None):
    """{attackId: TransitionAt seconds} for every attack that has a Combo."""
    if text is None:
        with open_weapons() as f:
            text = f.read()
    out = {}
    parts = re.split(r'\n\t+\w+ = \{\n\t+Id = "', text)[1:]
    for seg in parts:
        aid = seg.split('"', 1)[0]
        seg = seg.split("Impact", 1)[0]
        m = re.search(r"TransitionAt\s*=\s*(-?[\d.]+)", seg)
        if m:
            out[aid] = float(m.group(1))
    return out


if __name__ == "__main__":
    check_table()
    print("grip table matches Fixtures.luau")
