# Weapon defense contract — owner direction, 2026-10-07

This is the implementation contract being settled alongside Combat Round 3. Existing code has no parry/block
runtime. [COMBAT_FOUNDATION.md](COMBAT_FOUNDATION.md) remains the current foundation contract; build spec §7.9 and
§4 must be amended before defensive runtime or a new remote is added.

## Required behavior

- Every primary weapon provides its own parry animation and defensive action. No offhand item is required.
- A brief timed tap attempts a perfect parry in a very short configurable window. Keyboard F, gamepad L2 and a
  mobile Guard button provide equivalent press/release intent. Sustained hold enters block; holding never renews
  the perfect window. The proposed input lifecycle below makes tap and hold share one accepted press.
- Defense cannot interrupt any phase of a current attack. Repeated presses cannot restart an active defense,
  bypass recovery/cooldown or reset sustained-block drain growth.
- Melee eligibility is data; some heavy enemies and specific attacks may be unparryable. Magical projectiles
  require explicit parry eligibility. Unparryable does not implicitly mean unblockable.
- Perfect parry negates the eligible hit. A projectile parry never staggers its caster and does not imply reflection.
- Physical perfect parries can stagger ordinary enemies. Future bosses accumulate pressure from repeated physical
  perfect parries before a large stagger opening. Enemy receiver policy owns thresholds, pressure decay and the
  resulting opening; generic combat does not branch on boss or weapon Class.
- Sustained block drains shared stamina, with drain increasing with hold duration. A blocked hit causes very
  reduced damage and never staggers or otherwise reacts the attacker. Defense ends at stamina exhaustion.

## Authority and integration

Server time governs accepted input, defensive windows, cooldown, eligibility and mitigation. Requests contain no
client clock, target, stamina or claimed outcome. A matching release closes the accepted press; equipment swap,
death, character removal, lost input capture and touch cancellation release defense safely.

The current stamina pool is client-owned (`CombatSystem` spends through `SPEND_FREE`). Authoritative depletion
must use the existing shared pool rather than a second defense resource. The owner chose contracts and weapon
animations first, followed by the server-authority/prediction bridge before combat is finalized. Client-reported
stamina cannot authorize mitigation. Accepted movement controls and feel remain the baseline.

Defensive action parameters and presentation belong to weapon content and its resolved equipment snapshot.
Incoming eligibility belongs to attack/receiver data. A defense is not a zero-damage attack with a dummy Delivery.
Registered receiver adapters evaluate defense before health damage; no world scans, automatic player damage
registration, PvP or enemy AI are implied.

Receipts distinguish `PARRIED` (zero damage, dedicated success feedback) and `BLOCKED` (reduced damage) from ordinary
hits. Each consumes the attack ledger once. Physical-parry pressure is routed to the attacking actor's receiver hook;
projectile parries send no such pressure. Future enemy/boss behavior consumes that hook.

## Future optional offhand slot

The owner will eventually construct a second inventory equip slot. Shields, parry daggers and similar items may
optionally provide or modify a resolved defensive action there. An empty slot never removes primary-weapon parry.
Do not implement the slot, these items or unread placeholder declarations now. Keep this extension seam documented.

## Staged implementation and input lifecycle

Owner order: finish the defensive contract and per-weapon animations, then move the existing shared stamina pool
to server authority before defensive mitigation is finalized. Contract/animation previews do not claim functional
block depletion. Stamina prediction must preserve the accepted movement controls, tuning and shared pool.

Proposed lifecycle for implementation (timings remain designer tunables, subject to owner playtesting):

1. A validated BEGIN enters parry startup immediately. Releasing quickly does not erase the short parry attempt;
   it clears the held intent. The server checks hits only inside the subsequent perfect window.
2. The perfect window lasts a few frames expressed in seconds, independent of render frame rate. Holding does
   not restart or extend it. A held press transitions to block after the window; a released press enters recovery.
3. A release during block ends mitigation and enters recovery. Duplicate presses, attack requests during defense,
   equipment changes and stale releases cannot reopen the perfect window or interrupt a current attack.
4. Perfect parry negates one eligible incoming hit through its normal ledger. A physical hit routes pressure to
   the attacker's registered receiver; a projectile sends no attacker pressure, even if its caster is nearby.
5. Sustained hold deals no passive health damage. Incoming blocked hits deal very reduced health damage;
   increasing drain consumes the shared stamina pool until release or exhaustion. Short release/repress attempts
   retain drain escalation across a configurable reset interval to prevent bypassing the hold cost.

The proposed facing rule is a configurable front cone measured by the server against the incoming physical
attack or projectile travel direction. This is an implementation assumption for owner testing, not an owner-locked
angle. It must be specified in the owning config before runtime code uses it. Keyboard F, gamepad L2 and mobile
Guard all feed the same BEGIN/END lifecycle. Focus loss and touch cancellation safely clear held intent.

Author distinct parry/guard presentations for sword, greatsword, spear and both staff styles; grip variants resolve
from primary weapon content. Stage offline previews separately until their schema, animation reader and runtime
contract are integrated. No defense is registered as a zero-damage attack or unlocked through an offhand item.

## Validation gates

Pure tests must cover exact timing boundaries, attack exclusion, duplicate BEGIN/END, spam/cooldown, increasing
drain and exhaustion, explicitly eligible projectiles, unparryable attacks, reduced block damage, projectile no-stagger
and repeated physical-parry pressure routing. Runtime validation must cover keyboard, gamepad, touch cancellation,
equipment revisions and death/removal. Per-weapon parry clips still need offline checks and owner Studio acceptance.
Combat Round 3's current attack gate remains closed until strict current attack checks pass or named waivers are
explicitly accepted; defense work does not open that gate.
