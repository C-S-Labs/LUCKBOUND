# Content/Weapons

One file per weapon. The shared conventions this folder follows (formerly the header of Fixtures.luau):

```
-- FOUNDATION FIXTURE WEAPONS (build spec §7.9, docs/COMBAT_FOUNDATION.md).
--
-- Four DELIBERATELY different weapons that exist to expose architectural
-- flaws, NOT the final playtest weapons. Each is one definition: a model
-- (placeholder parts as data), a grip, a stance, a moveset of attacks. They
-- prove, through data alone and with no System changes, that one CombatCore
-- carries:
--
--   FIXTURE_SWEEP   a wide light chain (slash, backhand, diagonal chop) plus a
--                   heavy chop, late roll cancels; a key switches it to a
--                   two-handed grip with its own slower moveset   (sword-like)
--   FIXTURE_HEAVY   rooted, large-arc, high stamina, NO cancels: a real chop
--                   chain and a separate overhead slam              (greatsword-like)
--   FIXTURE_THRUST  jabs and a lunge as the light chain, a wide slash as the
--                   heavy                                           (spear-like)
--   FIXTURE_CAST    a planted staff that casts; a key switches it to a
--                   two-handed melee grip (quarterstaff)            (staff-like)
--
-- GRIPS. The weapon root part W is welded to the right hand as
--   W = A * R * T(-g), A = hand * RightGripAttachment, R = CFrame.Angles(Grip.Rotation),
-- g = Grip.Offset = the WEAPON-LOCAL point (root-part axes, studs) that sits in the
-- fist. The attachment's +Y is the hand's thumb side, so Rotation X = -phi points the
-- weapon's +Y out of the thumb side tilted phi degrees toward the fingers. The model's
-- root part Offset is always (0,0,0): the root sits at the weapon-local origin.
-- Rotation.Y is a pure ROLL of the weapon about its own blade axis (the order is Rx * Ry * Rz,
-- so a Y-only rotation turns the weapon about its +Y). It decides where the sharp edges point:
-- a blade's edges are its local +-X sides, its flat faces +-Z. Grip rotations are authored
-- per weapon/grip (current sword ONE is {-45, 40, 0}); compound rotations must be checked
-- with real FK, rather than assuming one Y value sets the carry edge direction.
-- tools/grip_table.py holds matching rows and checks content for drift.
--
-- Each weapon's top-level Grip / StanceId / Moveset are its DEFAULT grip (GripId names it).
-- AltGrips = { TWO = { StanceId, Moveset, Grip? } } adds the toggle (a missing Grip
-- inherits the default's); a weapon without AltGrips has no toggle.
--
-- `Class` is descriptive only. Times are seconds; angles degrees (from the aim, positive
-- toward the aimer's right); distances studs. A Timeline's total must not exceed
-- GameConfig.Locomotion.MaxLockSeconds. Final weapons are authored the same way, one
-- file each (docs/COMBAT_FOUNDATION.md §10).
```
