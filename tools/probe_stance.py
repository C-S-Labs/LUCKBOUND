"""Verify every weapon stance clip against the real grip transform.

    python tools/probe_stance.py

For EVERY baked frame (30 fps, gen.sample on the clip keys, not only the keys) of
every STANCE_* clip it reports the lowest weapon point (tip or butt) against the
floor (tools/grip_fk.FLOOR + MIN_CLEAR), and on two-handed frames the largest gap
between the left palm and the weapon point it should hold (0 = the hands meet).
Exits non-zero if any weapon point is below the floor clearance. The solver that
produces the poses is tools/stance_fit.py; the attack arcs are tools/probe_attacks.py.
"""

from __future__ import annotations

import sys

import gen_player_anims as gen
import grip_fk as fk
import render_stance_refs as ref
import stance_clips
import stance_specs as specs

LIMIT = fk.FLOOR + fk.MIN_CLEAR


def frames(clip):
    n = max(2, round(clip["length"] * gen.FPS) + 1)
    for f in range(n):
        u = f / (n - 1)
        yield u, ref.frame_values(clip, u)


def two_handed(name):
    """Is the left hand on the weapon in this clip (per tools/stance_specs.py)?"""
    if name.startswith("STANCE_ATK_"):
        return specs.ATTACK_DEFS[name[len("STANCE_ATK_") :]][2]
    prefix, gait = name[len("STANCE_") :].rsplit("_", 1)
    if prefix not in fk.STANCE_GRIP or fk.grip_for(prefix)["left"] is None:
        return False
    gait = specs.CARRY_ALIAS.get((prefix, gait.lower()), gait.lower())
    for (g, _t, two, _l, _kw) in specs.CARRY_DEFS[prefix]:
        if g == gait:
            return two
    return False


def stance_of(name):
    if name.startswith("STANCE_ATK_"):
        return specs.ATTACK_DEFS[name[len("STANCE_ATK_") :]][0]
    return name[len("STANCE_") :].rsplit("_", 1)[0]


def main():
    clips = stance_clips.clips()
    worst = 0
    bad = []
    print(f"{'clip':28s} {'lowest weapon pt':>17s} {'max left gap':>13s}")
    for name, clip in clips.items():
        stance = stance_of(name)
        grip = fk.grip_for(stance)
        low, gap = 99.0, 0.0
        window = (0.0, 1.0)  # an attack's left hand is on the weapon from the wind-up to the follow-through
        if name.startswith("STANCE_ATK_"):
            d = specs.ATTACK_DEFS[name[len("STANCE_ATK_") :]]
            t = specs.phase_times(*d[1])
            window = (t["ant"], t["f"])
        for u, values in frames(clip):
            pose = ref.pose_dict(values)
            low = min(low, fk.lowest_weapon(pose, grip))
            if two_handed(name) and window[0] <= u <= window[1]:
                gap = max(gap, fk.left_gap(pose, grip)[0])
        flag = "" if low >= LIMIT else "  BELOW FLOOR"
        if low < LIMIT:
            bad.append(name)
        print(f"{name:28s} {low:17.2f} {gap:13.2f}{flag}")
        worst = min(worst, low) if worst else low
    print(f"floor {fk.FLOOR} + clearance {fk.MIN_CLEAR} = {LIMIT:.2f}; lowest anywhere {worst:.2f}")
    if bad:
        print("FAIL:", ", ".join(bad))
        sys.exit(1)


if __name__ == "__main__":
    main()
