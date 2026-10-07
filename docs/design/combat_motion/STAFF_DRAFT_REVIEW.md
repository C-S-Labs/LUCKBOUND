# Staff live versus parked draft — owner review

The owner approved developing the draft three-light chain plus separate heavy on 2026-10-07. The parked source remains preserved. This comparison does not certify or promote its failing bakes. Partial development is isolated in `C:/Dev/branch/r3-codex-staff-draft-pass`; it is not yet integrated into live content. Current live validation and previews are in [ROUND3_VALIDATION.md](ROUND3_VALIDATION.md).

Owner clarification (2026-10-07): staff designs may be magic-only or hybrid melee/magic. Melee is optional per weapon;
this draft is one hybrid proposal, not a mandatory moveset for every staff. A magic-only staff needs no TWO grip.

| Attack | Live role; Startup / Active / Recovery | Draft role; Startup / Active / Recovery |
|---|---|---|
| CAST_L1 | ONE light projectile; .30 / .04 / .40 (0.74s) | Same planted cast and timing |
| CAST_H1 | ONE heavy projectile; .60 / .10 / .70 (1.40s) | Ground-stamp cast; .66 / .06 / .60 (1.32s) |
| CAST_S1 | TWO standalone light sweep; .26 / .18 / .46 (0.90s) | Lead-end falling slant, first light; .34 / .10 / .40 (0.84s) |
| CAST_S2 | TWO standalone heavy sweep; .30 / .14 / .50 (0.94s) | Butt-led return, second light; .26 / .10 / .38 (0.74s) |
| CAST_S3 | Absent | Windmill finisher, third light; .34 / .22 / .62 (1.18s) |
| CAST_SH | Absent | Separate grip-shift smash heavy; .58 / .10 / .70 (1.38s) |

The main choice is the TWO-grip moveset: keep separate S1 light/S2 heavy, or develop the draft S1 → S2 → S3 light chain plus SH heavy. Draft S2 starts from S1 at 0.58s; S3 starts from S2 at 0.50s. It intentionally releases the left hand after S1, then slides/regrips that hand along the shaft. The right hand remains welded.

Staff geometry and existing grip offsets/rotations are unchanged. Draft runtime delivery, damage, cancel windows, chains and projectile origins are not fully defined; choosing this design would authorize completing that content, not certify the parked animation as ready. The draft also lacks the newly repaired live CAST_L1 carry endpoint links.

## Separate offline draft review

- [ONE planted cast and ground-stamp proposal](previews/staff_draft_review/one.png)
- [TWO light chain and separate heavy proposal](previews/staff_draft_review/two.png)
- [Idle/grip closeups](previews/staff_draft_review/grips.png)
- [Fresh draft-only geometry evidence](staff_draft_review.json)

These eight specs (two idles, six attacks) were solved separately with the current reviewed solver. No live asset
was overwritten. All six draft attack probes still list failures: the draft needs endpoint, contact, anatomical
and/or clearance repairs. S2 also penetrates the floor. This evidence uses draft timelines and sliding/butt-end
geometry; it deliberately does not certify live runtime delivery, damage or combo configuration for the different
draft moveset. The owner is reviewing design intent, not accepting these failing bakes for Studio.

Studio remains closed under the live strict gate. Historical metrics in round3_staff_draft_probe.json precede the
latest repairs and are not current acceptance. Adopting the proposal would require repairing its clips and completing
the corresponding runtime content before any acceptance gate opens.

Keep the parked source, legacy live clips and historical previews until replacement validation and owner acceptance. No deletion is approved.
