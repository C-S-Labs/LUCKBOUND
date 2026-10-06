"""Measure each fixture attack clip against its configured delivery.

    python tools/probe_attacks.py

For every attack clip: the weapon tip's azimuth (degrees from forward, + toward the
character's right, the convention of HitDeliveryCore) at the moment the Active
window opens and closes, against the configured StartAngle / EndAngle, plus the
largest tip reach over the window (a THRUST's tip must reach the configured Reach
together with its own forward step). Orbs of casts are reported at the release.
Configured values are parsed from Content/Weapons/Fixtures.luau.
"""

from __future__ import annotations

import math

import grip_fk as fk
import grip_table
import render_stance_refs as ref
import stance_clips
import stance_specs as specs


def main():
    import re

    with open(grip_table.WEAPONS_LUAU, encoding="utf-8") as fh:
        om = re.search(r"OriginOffset = \{ X = (\S+), Y = (\S+), Z = (-?[\d.]+) \}", fh.read())
    origin = f"({om.group(1).strip(chr(44))}, {om.group(2).strip(chr(44))}, {om.group(3)})"
    steps = {}
    with open(grip_table.WEAPONS_LUAU, encoding="utf-8") as fh:
        for aid, seg in re.findall(r'Id = "(\w+)",(.*?)Impact', fh.read(), re.S):
            ss, sd = re.search(r"StepSpeed = ([\d.]+)", seg), re.search(r"StepSeconds = ([\d.]+)", seg)
            steps[aid] = float(ss.group(1)) * float(sd.group(1)) if ss and sd else 0.0
    clips = stance_clips.clips()
    luau = grip_table.parse_attacks()
    print(f"{'attack':12s} {'cfg start':>9s} {'meas':>6s} {'cfg end':>8s} {'meas':>6s} {'reach cfg':>9s} {'max tip r':>9s}  notes")
    for aid, (stance, (S, A, R), two, _left, _phases) in specs.ATTACK_DEFS.items():
        clip = clips[f"STANCE_ATK_{aid}"]
        t = specs.phase_times(S, A, R)
        d = luau[aid]
        grip = fk.grip_for(stance)

        def tip_at(u):
            return fk.tip_butt(ref.pose_dict(ref.frame_values(clip, u)), grip)[0]

        a0, a1 = fk.azimuth(tip_at(t["s"])), fk.azimuth(tip_at(t["e"]))
        rmax = max(math.hypot(*(lambda p: (p[0], p[2]))(tip_at(t["s"] + (t["e"] - t["s"]) * i / 20))) for i in range(21))
        notes = ""
        if d["Kind"] == "PROJECTILE":
            pose = ref.pose_dict(ref.frame_values(clip, t["s"]))
            orb = fk.wpoint(fk.weapon_frame(pose, grip), 3.6)
            notes = f"orb at release ({orb[0]:.1f}, {orb[1]:.1f}, {orb[2]:.1f}) vs Luau OriginOffset {origin}"
        if d["Kind"] == "THRUST":
            notes = f"tip r + forward step {steps.get(aid, 0):.1f} = {rmax + steps.get(aid, 0):.1f} vs Reach"
        cs = "-" if d["StartAngle"] is None else f"{d['StartAngle']:.0f}"
        ce = "-" if d["EndAngle"] is None else f"{d['EndAngle']:.0f}"
        print(f"{aid:12s} {cs:>9s} {a0:6.1f} {ce:>8s} {a1:6.1f} {d['Reach'] or 0:9.1f} {rmax:9.1f}  {notes}")


if __name__ == "__main__":
    main()
