# Weapon defense contract — owner direction, 2026-10-07

This is the implementation contract being settled alongside Combat Round 3. Existing code has no parry/block
runtime. [COMBAT_FOUNDATION.md](COMBAT_FOUNDATION.md) remains the current foundation contract; build spec §7.9 and
§4 must be amended before defensive runtime or a new remote is added.

## Required behavior

- Every primary weapon provides its own parry animation and defensive action. No offhand item is required.
- A brief timed tap attempts a perfect parry in a very short configurable window. Keyboard F, gamepad L2 and a
  mobile Guard button provide equivalent press/release intent. Sustained hold enters block; holding never renews
  the perfect window. Input classification and facing details must be specified before code consumes them.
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
must use the existing shared pool rather than a second defense resource. The owner is deciding whether this round
includes the additive server-authority/prediction bridge or first delivers the contract/animations. Client-reported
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

## Validation gates

Pure tests must cover exact timing boundaries, attack exclusion, duplicate BEGIN/END, spam/cooldown, increasing
drain and exhaustion, explicitly eligible projectiles, unparryable attacks, reduced block damage, projectile no-stagger
and repeated physical-parry pressure routing. Runtime validation must cover keyboard, gamepad, touch cancellation,
equipment revisions and death/removal. Per-weapon parry clips still need offline checks and owner Studio acceptance.
Combat Round 3's current attack gate remains closed until strict current attack checks pass or named waivers are
explicitly accepted; defense work does not open that gate.
