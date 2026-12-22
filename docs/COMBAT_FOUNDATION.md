# LUCKBOUND — Combat + Weapon Foundation

**Owns:** how a weapon is defined, equipped, carried (stance) and fought with (attack lifecycle, hit delivery,
damage, network). **Spec:** build spec §7.9. **Does not own:** movement (`PLAYER_ABILITIES.md`), enemy behaviour
(`ENEMY_AI.md`), inventory, loot, weapon persistence. Those attach at the seams listed in §10.

## 1. Ownership (locked by the owner, 2026-10-05)

| Layer | Owns | Module(s) |
|---|---|---|
| **Movement** | where/how the character moves: WASD, sprint, jump, roll, air dash, facing, lock-on movement, stamina rules | `LocomotionCore`, `LocomotionController` (accepted, frozen) |
| **Weapon presentation (stance)** | how the body *carries* the weapon: idle/walk/run/sprint overlays, equip/unequip, lock-on/ready posture | `AnimationCore` (pure resolution), `CharacterAnimator` (playback), `Content/Animations/Stances/*` |
| **Combat** | what an attack *is*: lifecycle, combos, buffer, commitment, cancels, stamina cost, hit delivery, damage request | `CombatCore`, `HitDeliveryCore`, `DamageCore`, `CombatSystem` (server), `CombatController` (client) |
| **Equipment** | which weapon is equipped; its model/grip; handing a resolved weapon to stance and combat | `EquipmentCore`, `EquipmentSystem`, `EquipmentController` |

Final presentation = movement state (shared gait underneath) + stance overlay (upper body, `Action` priority) +
combat action on top (`Action3`); roll/air-dash (`Action2`) win over the stance and *retire* the attack. **No weapon has
its own movement.** No generic module branches on `Class`; `Class` is descriptive metadata only.

## 2. Content contracts (data only; `Schema.validateWeapons` runs at boot)

```text
WeaponDefinition  (Content/Weapons/<File>.luau returns { WeaponDefinition })
  Id            UPPER_SNAKE          Class "SWORD"|"GREATSWORD"|"SPEAR"|"STAFF"|… (metadata)
  DisplayName
  Model         { Parts = { {Name, Shape, Size, Offset, Color, Material?} }, RootPartName, LengthStuds }
                -- fixture/placeholder geometry as data; a real art template is TemplateName? (later)
                -- The ROOT part's Offset MUST be (0,0,0) (Schema error otherwise): the weapon-local origin. Every
                -- other part is welded at its Offset relative to the root.
  GripId        "ONE" | "TWO" (default "ONE" when absent)  -- the id of the DEFAULT grip below
  Grip          { Offset = {X,Y,Z}, Rotation = {X,Y,Z} }  -- the DEFAULT grip (see "Grip semantics")
  StanceId      -> Content/Animations/Stances            -- the DEFAULT grip's carry
  Moveset       { Entry = { GROUND = {LIGHT=attackId, HEAVY=attackId?}, AIR = {...}? }, Attacks = { [id]=Attack } }
                -- the DEFAULT grip's moveset. GROUND.LIGHT is required for every grip.
  AltGrips?     { TWO = { StanceId, Moveset, Grip? } }    -- optional alternates (keys in Combat.GripIds, never the
                -- default's id); a missing Grip inherits the default's. No AltGrips = no grip toggle for the weapon.
  DamageProfile { Base, Type }       -- resolved ONCE by EquipmentCore.resolveWeapon (modifier seam, §8)

Attack
  Id, Presentation = { Slot = "Attack"|"Cast"..., PreviewKey?, AnimationId? }
                -- Presentation also takes optional FadeInSeconds / FadeOutSeconds / ChainFadeInSeconds, each a
                -- number in [0, 0.5] (Schema error otherwise; checked for the default grip and every AltGrips
                -- moveset). They override CharacterAnimation.CombatFadeInSeconds / CombatFadeOutSeconds /
                -- CombatChainFadeInSeconds for that attack only. There is no Speed override: Timeline is authority for
                -- gameplay. Optional Presentation.ClipSeconds (>= the Timeline total) plays the clip at its own pace: the
                -- Timeline may end first, handing control back while the clip blends out into the carry (2026-10-09).
  Timeline      { StartupSeconds, ActiveSeconds, RecoverySeconds }       -- the AUTHORITY on timing (see §7 note)
                -- total must be <= GameConfig.Locomotion.MaxLockSeconds (Schema error otherwise)
  StaminaCost
  Damage        multiplier on the weapon DamageProfile.Base
  Aim           "FLAT" (default: horizontal, frozen at request) | "FREE" (validated 3D direction retained; casts)
  Delivery      HitDelivery (below)
  Movement      MovementPolicy -> LocomotionCore.lock spec fields (SpeedMultiplier, FaceDirection, StepSpeed, StepSeconds,
                StepStartAt) -- the lock Allow* flags are DRIVEN by Cancels windows, never authored here
  Next          { LIGHT = attackId?, HEAVY = attackId? }
  Combo         { OpenAt, TransitionAt }   -- OpenAt: from when intent is accepted/buffered; TransitionAt: when the
                successor may START (>= OpenAt, <= total). Intent never starts a successor before TransitionAt.
  Cancels       { ROLL = {From,To}?, AIRDASH = ..., JUMP = ..., SPRINT = ... }  -- absence == commitment;
                BACKSTEP is gated by the ROLL window (one authored window covers both)
  Impact        { StaggerWeight, ReactionId? }       -- metadata only (carried in DamageEvent); consumers are future
  -- VFX/SFX hooks are SIGNALS (CombatSystem.on, CombatController.onHit), not content fields: a cue can fail without
  -- affecting combat, and no field is declared that nothing reads.

HitDelivery  (discriminated by Kind; strategies know geometry, never weapon class)
  SWEEP        { Reach, Height, ArcDegrees, BladeWidthDegrees, StartAngle, EndAngle }   -- swept yaw band across ACTIVE
  THRUST       { Reach, Radius, TipLength, TipStartFraction, TipEndFraction }   -- capsule of length TipLength ending at
                                                                               -- the advancing tip: only the tip hurts, never the shaft
  PROJECTILE   { Speed, Radius, LifetimeSeconds, Pierce = false }    -- spawned at ACTIVE open ("release")
  (all)        OriginOffset = Vector3 root-local (default 0): where the delivery originates from the validated root

StanceSet  (Content/Animations/Stances/<File>.luau returns { StanceSet })
  Id
  Slots { Idle, Walk, Run, Sprint, CombatReady, LockOn, Rise, Fall, Equip, Unequip }
                -- ALL optional; exactly the slots CharacterAnimator plays (AnimationCore.STANCE_SLOTS). Attack/cast
                -- clips are NOT stance slots: they come only from Attack.Presentation (one action resolver, not two).
                -- Turn / jump / land / block / parry overrides are additive later (a new slot = a validator row + a reader).
  SlotOverrides { <baseline slot name> = clip }   -- whole-slot replacement of a baseline gait slot
  clip = { AnimationId = "rbxassetid://…"?, PreviewKey = "STANCE_…"? }
```

**Grip semantics.** The weapon root part `W` is placed at `W = A * R * T(-g)`, where `A = hand * RightGripAttachment`,
`R = CFrame.Angles(rad(Grip.Rotation))` is the rotation of the weapon frame relative to the grip attachment frame, and
`g = Grip.Offset` is the WEAPON-LOCAL point (studs, in the root part's own axes) that sits in the fist. The Motor6D is
`C0 = attachment.CFrame`, `C1 = CFrame.new(g) * R:Inverse()`. (Attachment +Y is the hand's thumb side, -Z of the hand;
attachment +Z points up the forearm toward the elbow.) A grip change moves the same Motor6D's `C1` in place.
`/griptune` edits `Rotation` / `Offset` live and prints the text to paste.

**Grips.** `EquipmentCore.gripData(definition, gripId)` gives `{GripId, StanceId, Moveset, Grip}` for the default or an
alternate; `supportedGrips(definition)` lists them, default first. `resolveWeapon(..., revision, gripId?)` returns a
`ResolvedWeapon` whose `Stance` / `Moveset` / `Grip` are the ACTIVE grip's, plus `GripId` and `SupportedGrips`.

**Staff designs (owner, 2026-10-07).** A staff may be magic-only or combine melee and ranged magic, determined by
that weapon's design. A magic-only staff needs no melee moveset or alternate grip. A hybrid can mix `PROJECTILE`,
`SWEEP` and `THRUST` attacks in the same moveset, or offer an alternate grip. Class remains metadata; generic
Systems do not branch on staff type. The Ascendant's legendary greataxe/staff is an example of hybrid intent,
not authorization to build or overwrite its owner-edited asset here. The parked fixture draft is a proposed
hybrid moveset whose three-light chain and separate heavy the owner approved for development on 2026-10-07.
Its parked source remains preserved; failing draft bakes are not accepted for Studio.
Equip always starts at the default grip. Every grip change bumps the equipment revision.

Adding a weapon = one `Content/Weapons` file (+ a stance file if it needs a new carry). No System changes.
`WeaponDefinition` is authored content. A future `OwnedWeaponInstance` (Uid, ItemId, RolledStats — already shaped
as `Types.ItemInstance`) resolves into the same `ResolvedWeapon` through `EquipmentCore.resolveWeapon`, the **single
effective-stat resolution point**; combat only ever sees the `ResolvedWeapon` snapshot.

## 3. Combat lifecycle (`CombatCore`, pure, deterministic)

```text
IDLE ──request(input)──▶ validate ──▶ STARTUP ─▶ ACTIVE ─▶ RECOVERY ─▶ IDLE
                               │                    │            │
                               └─ reject (Result)   └─ cancel(ROLL/AIRDASH/JUMP/SPRINT, only inside Attack.Cancels windows)
RECOVERY/ACTIVE ──request(input) inside ComboWindow──▶ next attack (Attack.Next[input])
intent before Combo.OpenAt or while no transition exists: ONE pending intent is buffered
  {RequestId, Input, Aim, ExpiresAt, EquipmentRevision}, newest replaces older; it is consumed exactly once, at
  max(Combo.TransitionAt, now) (stamina spent and AttackStarted emitted once, at consumption)
```

* State is a plain table: `{Phase, AttackId, Sequence, StartedAt, Buffered}`. Phase is **derived** from
  `now - StartedAt` and the attack Timeline, never from animation callbacks or `task.wait`.
* `request(state, moveset, input, mode, now, cfg) -> (state, Result<Started>)`; `step(state, moveset, now) ->
  (state, effects)` emits ordered effects: `AttackStarted`, `ActiveOpened`, `ActiveClosed`, `AttackEnded`,
  `AttackCancelled`. `step` processes every crossed boundary in one call (large frames never skip or double-fire).
* `canCancel(state, moveset, action, now)`: only inside `Attack.Cancels[action]`. No automatic startup/recovery cancels.
* Commitment is the absence of cancel windows + the Attack's `Movement` policy. Sword allows late-recovery cancels,
  Greatsword none: both plain data.
* Client and server run the *same* core on their own clocks. Client predicts (animation, lock, stamina); the server
  is authoritative for hits and damage. **No replay/reconcile of timing:** the client timeline is cosmetic and starts
  at press; the server timeline starts at request receipt (a one-way-latency lag is accepted). `Rejected` makes the client fade
  its prediction and unlock. `Accepted` carries `ServerNow` (`workspace:GetServerTimeNow()`) for cosmetics on other clients only.
* Cancel notices carry the attack RequestId (the server widens BOTH window edges by `Combat.CancelToleranceSeconds`, never shifting the window); the server ignores a notice whose RequestId is not the *current* attack
  (a delayed notice can never cancel a successor attack or a new character; state resets on character/equipment change).
  Notices share a per-player rate budget with attack requests.
* **Cancel windows reach movement by driving the lock flags.** While an attack is live the CombatController updates the
  active lock AllowRoll/AllowAirDash/AllowJump/AllowSprint each frame from `canCancel` via
  `LocomotionController.setLockPermissions` (section 6), without restarting the lock. A roll/jump/sprint that *actually begins* fires
  the action listener, which retires the attack and unlocks **before** movement computes roll speed/mode.

## 4. Hit delivery and damage

* **One pipeline.** `CombatSystem` (server) advances every live attack **and projectile** each Heartbeat (one
  connection, connected only while either exists; projectiles outlive their attack and keep their immutable damage snapshot and ledger;
  swap, death, character removal and player removal retire them with an explicit reason). Per-tick work is bounded by
  `GameConfig.Combat` caps (live attacks, live projectiles, targets per query). On `ActiveOpened` it starts the attack's Delivery; each tick strategies return `HitCandidate`s; every
  candidate goes through `DamageCore.resolve` and then the target's `receive`.
* **Targets are registered, not discovered.** `CombatSystem.registerTarget(model, receiver, hurt)` where
  `hurt = {Radius, Height, Offset}` and `receiver.receive(event) -> Receipt` (a plain table, not a Result; a receiver that errors is logged and skipped). No world scans, no ancestor
  Humanoid guessing, and the lock-on tag never implies damageability. Weapons know no enemy types; enemies know no weapon types.
* **SWEEP** (Sword/Greatsword fixtures): per tick, test registered targets against the *swept yaw band* between the previous
  and current blade angle (`HitDeliveryCore.sweepHits`, pure). **THRUST** (Spear): capsule from the validated origin along
  aim, only the TipLength segment ending at the advancing tip is damaging (`thrustHits`, pure). **PROJECTILE** (Staff): server-owned numerical projectile,
  `HitDeliveryCore.stepProjectile` (pure motion + segment-vs-hurt-cylinder); a world raycast ends it on blockers; a target
  and a wall on the same segment resolve by nearest segment fraction.
  `.Touched` is never used.
* **Authority.** The server derives origin from the character root (+ OriginOffset), aim from a *sanity-checked* client
  direction (finite, non-zero; `GameConfig.Combat.MaxAimDeviationDegrees` is now 180, i.e. only a sanity bound, because the client
  aims by camera or lock-on target and either may be directly behind the body; FLAT projects to horizontal and is frozen at request), and damage from the equipped `ResolvedWeapon`. The client
  sends intent only.
* **Duplicate hits.** Per attack-instance ledger keyed `(TargetId)`: one committed hit per target per attack (projectiles
  included). Explicit multi-hit is a future Delivery field (`RehitDelaySeconds`), not implemented.
* **DamageEvent** `{SourceId, AttackInstanceId, WeaponId, AttackId, DeliveryKind, Amount, DamageType, HitPosition, Direction,
  Impact, ModifierContext}`; `ModifierContext` is built server-side and passed through `DamageCore`'s identity modifier hook.
  Receipt `{TargetId, Outcome, AppliedAmount, HealthRemaining, Killed}`.
* **Feedback hooks** (signals only; presentation may fail without affecting combat): `AttackStarted`, `AttackEnded`,
  `ProjectileLaunched`, `ProjectileEnded`, `DamageApplied`, `TargetDied`; client mirrors via `Combat_StateChanged` /
  `Combat_HitConfirmed`.
* **Test target.** `/combatdummies` creates registered dummy targets with health (extends the existing `/dummies` idea).
  Player-as-target and enemy receivers are future adapters of the same `receive` contract.

## 5. Network (build spec §4 rows are added in the same change)

| Remote | Dir | Payload | Guard |
|---|---|---|---|
| `Combat_RequestAttack` | C→S | `{ RequestId, Input = "LIGHT"\|"HEAVY", Aim = Vector3, Mode = "GROUND"\|"AIR" }` | exact shape; finite non-zero aim; token budget; equipped weapon + revision; legal transition (server `CombatCore`). `Mode` only selects between the weapon's OWN authored entry tables (a client lying about it gets another of that weapon's attacks, nothing it did not have) |
| `Combat_RequestDodge` | C→S | `{ Action = "ROLL"\|"AIRDASH"\|"BACKSTEP"\|"JUMP"\|"SPRINT" }` | cancel *notice*: server applies `canCancel` with its own clock; ignored when not legal (used to end an attack lifecycle early) |
| `Combat_StateChanged` | S→C | tagged: `Accepted{RequestId,SourceId,AttackInstanceId,WeaponId,AttackId,ServerNow}` / `Rejected{RequestId,Reason}` / `Ended{AttackInstanceId,Reason}` / `ProjectileLaunched{…}` / `ProjectileEnded{…}` | server only; others see accepted/ended facts for cosmetics |
| `Combat_HitConfirmed` | S→C | `{AttackInstanceId, TargetId, AppliedAmount, HitPosition, Direction, Impact, Killed}` | committed damage only |
| `Equipment_RequestGrip` | C→S | `{ Grip = "ONE"\|"TWO" }` (the explicit target, not a toggle) | exact shape (one field); a member of `Combat.GripIds` and of the equipped weapon's `SupportedGrips`; `Combat.GripSwitchCooldownSeconds` per player; refused unarmed / dead / mid-attack (`SwapDuringAttack`); silent on refusal, the replicated attributes are the answer. No client prediction |

No per-frame traffic. Equipped weapon replicates as Player attributes `EquippedWeaponId`, `EquippedWeaponGrip` and
`EquippedWeaponRevision` (in that order, so a client reacting to the revision already sees the grip; late-joiner safe); the model
is a server-created child of the character. The only equipment remote is `Equipment_RequestGrip`.

**Aim and input (client).** FLAT aim (`CombatCore.resolveAim`, pure): the lock-on target, else (shoulder camera / shift lock)
the camera's flat look vector, else the held move direction (> 0.1), else the body's facing; the lock facing and step direction are
that aim (`CombatCore.movementFace`). So strafing with A in shift lock swings where the camera faces. FREE aim is unchanged.
Inputs are `GameConfig.Combat.Inputs` (`LIGHT` MouseButton1 / ButtonR1, `HEAVY` MouseButton2 / ButtonR2, `GRIP` Z / ButtonY),
bound with `ContextActionService:BindActionAtPriority` and always returning `Pass`, so the default camera's right-mouse rotate
and GUI buttons still work. Light fires on press. Heavy fires on press in shoulder camera and lock-on (the mouse is locked, no
drag exists); in the free camera, `HeavyFreeCameraMode = "CLICK"` fires on release only when the press was a click
(`CombatCore.isHeavyClick`: held <= `HeavyClickMaxSeconds` and moved <= `HeavyClickMaxPixels`), so a camera drag attacks
nothing; `"PRESS"` fires on press. The GRIP key sends `Equipment_RequestGrip` for the other supported grip and does nothing when
unarmed, without an alternate, or while `CombatController.isBusy()`.

**Stamina authority (decision, flagged for owner acceptance):** stamina stays where Movement V2 accepted it — client-owned in
`LocomotionCore` state. Combat spends through `LocomotionCore.trySpendStamina` (the *same* rules, no CombatStamina).
Making stamina server-authoritative needs a movement-intent bridge (server shadow of `LocomotionCore`) and is **out of scope**.
Known limitation: a modified client can skip the stamina cost and so sustain more damage output; damage values, targets, aim
and hit validity stay server-side, and the server bounds attack *cadence* by the authored Timeline/Combo.TransitionAt, so it can
never attack faster than the moveset allows. Recorded in `RESERVED.md` / `STATUS.md`.

## 6. Combat ↔ movement (the only movement-file touches)

Existing interface: `LocomotionController.mode/lock/unlock`. Additive, backward-compatible extensions (defaults preserve
accepted behaviour byte-for-byte):

Each is inert when its field/listener is absent (explicit nil checks; an explicit false is preserved):

1. `lock` spec `AllowAirDash`: nil falls back to `AllowRoll`; explicit false stays false. Floor/air classification happens
   before the permission check in `canRoll`.
2. `lock` spec `FaceX`, `FaceZ` (a flat direction, normalised by the core; combat sets it from an attack's `Movement.Face = true`
   and its aim): applied last in the facing resolution, after WASD / shoulder camera / lock-on, for the lock length only.
3. `lock` spec `StepSpeed`, `StepSeconds`, `StepStartAt` (needs a facing; speed clamped to `Locomotion.MaxLockStepSpeed`): an
   **authored forward step** executed by locomotion along the lock facing, *replacing* held-input travel for that window
   (the existing ground controller still applies; no extra momentum is carried out of it). No universal lunge: absent = no step.
4. `LocomotionCore.setLockPermissions(state, perms)` + `LocomotionController.setLockPermissions(perms)`: mutate the active
   lock flags (AllowRoll/AllowAirDash/AllowJump/AllowSprint) without restarting the lock.
5. `LocomotionController.setActionListener(fn?)`: called when a jump (immediate or buffered), roll/backstep/air-dash, or a
   sprint false-to-true edge *actually begins*; nil does nothing; cleared on character teardown.
6. `LocomotionCore.trySpendStamina(state, cost, now, t) -> (state, ok)` (public wrapper of the private `spend` rules:
   positive-stamina admission) + `LocomotionController.trySpendStamina(cost)`, which scales the authored cost by
   `GameConfig.Combat.StaminaMultiplier[profile]` (0 in the hub, as stamina is unlimited there). The multiplier lives in the combat
   config because a test pins that movement config carries no combat number.
7. `LocomotionController.lockTargetPosition()`: a read accessor for the lock-on target, so combat can aim at it.
   `LocomotionController.shoulderCameraActive()`: read-only, `shoulderCamera and lockTarget == nil`, so combat can aim by the camera.
8. A persistent stance **speed multiplier** is not added (deferral against `PLAYER_ABILITIES.md` section 6.1 recorded there).

## 7. Stance resolution (`AnimationCore` pure + `CharacterAnimator` playback)

* `AnimationCore.validateStance`, `resolveBaseSlot(baseline, stance, name)` (stance whole-slot override → baseline),
  `resolveStanceSlot(stance, name)` (explicit fallback chains: Sprint→Run→Walk→Idle→none; LockOn→CombatReady→Idle;
  Walk→Idle; Fall/Rise→Idle; missing Equip/Unequip/Turn/Land → no extra clip; missing Attack → no overlay).
* Stance clips are **upper-body only** loops at `Action` priority, weighted with the same movement weights as the baseline gait so the
  legs keep running underneath; the stance never replaces locomotion. Missing slot = baseline shows through. Unarmed = no stance.
* `CharacterAnimator.setStance(stance?)` crossfades outgoing/incoming stance tracks (never `bind()`); `playCombatAction`
  fades the attack in over the carry and out into the *current* carry (no snap), `stopCombatAction`; `playEquipmentAction`
  for Equip/Unequip. Fade times live in `GameConfig.CharacterAnimation`.
* **Combat action layer (attack clips are full-body at `Action3`).**
  * *Procedural suppression.* While an attack track plays the animator scales its procedural layer (lean pitch/bank,
    strafe leg yaw, waist counter-yaw, head look) by `AnimationCore.suppressScale(combatSuppress, residual)`; roll tumble and
    roll yaw are never scaled. `combatSuppress` (0..1) is stepped linearly by `AnimationCore.suppressStep` toward 1 while a
    combat track exists and toward 0 otherwise, over max(`CombatSuppressInSeconds`, the attack's fade-in) and
    max(`CombatSuppressOutSeconds`, its fade-out), so it follows the clip's weight with no pop. Residuals (1 = untouched,
    0 = removed): `CombatSuppressLean`, `CombatSuppressLegYaw`, `CombatSuppressWaist`, `CombatSuppressHeadLook` (all 0).
    The smoothed procedural state keeps running unscaled underneath, so release is continuous. Factor 0 (no attack) = identical to before.
  * *Chained crossfade.* `AttackStarted.Chained` reaches `playCombatAction({ Chained })`. `AnimationCore.combatFades(presentation,
    chained, config)` returns `(fadeIn, fadeOut, previousFadeOut)`: an entry start = (`FadeInSeconds` or `CombatFadeInSeconds`,
    own fade-out, `CombatFadeOutSeconds`); a chained start = (`ChainFadeInSeconds` or `CombatChainFadeInSeconds`, own fade-out,
    the same chain time), so the previous clip is crossfaded out, never stopped abruptly. Own fade-out = `FadeOutSeconds` or `CombatFadeOutSeconds`.
  * *Cancel.* A roll / air-dash / jump / sprint cancel (`CombatController.onAction`) calls `stopCombatAction(CombatCancelFadeSeconds)`
    (short) so the hip does not fight the incoming Action2 roll pose; normal endings and swaps keep the attack's fade-out.
  * *Airborne gate.* `CombatController.press` refuses to start an attack unless `AnimationCore.canStartAttack(grounded,
    Combat.AllowAirborneAttacks)` (default false: reserved for the jump-attack work). A running attack is not re-checked when the player leaves the ground.
* **Timing.** `Attack.Timeline` seconds ARE the baked marker offsets (`Tell`-`HitStart` = Startup, `HitStart`-`HitEnd` = Active,
  `HitEnd`-clip end = Recovery, `ENEMY_AI.md` section 4): authoring exports marker times into the weapon file; the server runs the data, never
  a client marker callback. Placeholder clips are fitted with `AdjustSpeed` to the Timeline total; real clips are authored to it.
* Placeholder clips: `tools/gen_player_anims.py` emits masked upper-body fixture clips (`PreviewKey`s), Studio plays them
  unuploaded; published play needs group-owned uploads (existing constraint).

## 8. Equipment

`EquipmentSystem` (server) owns `{Weapon: ResolvedWeapon?, Revision}` per player (session-only; respawn re-mounts; reconnect
and cross-server teleport start unarmed — documented limitation). API: `canEquipWeapon(player, definitionId)`,
`equipWeapon(player, definitionId)` and `unequipWeapon(player)` return `Result` (value: a frozen snapshot);
`getEquippedWeapon(player)` returns the frozen snapshot `{Weapon, Revision}` directly (Weapon is nil when unarmed).
`setGrip(player, gripId)` / `canSetGrip(player, gripId)` (Result) switch the held weapon's grip: refused when unarmed, unsupported,
dead or attacking; selecting the active grip is an OK no-op; a real change bumps `Revision`, mutates the existing `LuckboundGrip`
Motor6D in place, publishes `EquippedWeaponGrip` before the revision, and reports reason `GRIP_CHANGED` so CombatSystem retires
the old attack, buffer and projectiles exactly like a swap. A respawn keeps the current grip; an equip starts at the default grip.
`tuneGrip(player, rotation?, offset?)` is the dev (`/griptune`) override: per player and session, never content.
`onChanged(fn)` tells listeners (CombatSystem) EQUIPPED / UNEQUIPPED / GRIP_CHANGED / CHARACTER_ADDED / CHARACTER_REMOVED / PLAYER_REMOVED.
Replication: Player attributes `EquippedWeaponId`, `EquippedWeaponGrip` and `EquippedWeaponRevision` (`GameConfig.Combat`); clients read them.
`EquipmentController.current()` adds `GripId`, `SupportedGrips` and the ACTIVE grip's `Stance` / `Moveset` / `Grip`.
Swap transaction: validate/resolve → build model+Motor6D grip (R15 `RightHand`, unanchored/massless/non-colliding) → retire old
combat (clear state/buffer/ledgers/projectiles, bump `Revision`) → destroy old model → commit → set `EquippedWeaponId`. Failure
before commit keeps the old weapon; character teardown always cleans. Async callbacks check `Revision` + character identity.
Dev `/equipweapon <id>`, `/unequipweapon`, `/grip [ONE|TWO]` call these same functions (`/griptune` is the live tuning override); there is no `/giveweapon` (nothing persists).

**Carrying the run into a swing (owner 2026-12-22).** An entry attack with `Movement.CarryIn = true` (needs `Face`) begun while
moving keeps `Locomotion.GlideShare` of that speed and bleeds it off into its step, turning onto the aim
(`LocomotionCore.lockGlide`). Speed going against the aim is dropped; chained hits never glide. The clip fades in over
`CharacterAnimation.CombatCarryInFadeSeconds` so the legs run on under the lifting weapon. Set on both grips' sword L1 and H1.
The step grows with the entry speed (`GlideLungeShare`, capped by `GlideLungeMaxSpeed`). `Presentation.OnTheRun` names an optional
clip with the same timings and running footwork, played from `LungeMinSpeed` toward the aim (the sword's L1 and H1, both grips: `tools/run_lunge.py`).

**Walking out of a recovery (owner 2026-12-22).** `Cancels.MOVE` is the one window that does not end the attack: held movement takes
the body back and the clip fades, while `Combo` / `Next` stay open, so the string continues on the move. It opens after the strike and
no earlier than `Combo.TransitionAt`. Client-side feel only; the server's timing and damage are unchanged.

**Moving sideways or backward (owner 2026-12-22).** A stance may ship a `Strafe` clip for it; without one the `Run` carry is used, which
twists the body because those legs turn the hips differently. Its phase follows whichever sideways loop is strongest.

**Relaxed carry (owner 2026-12-22).** A stance with `RelaxedIdle = true` (the one-hand sword) rests with the arm as it hangs
unarmed; drawing plays no arm clip and the weapon forms in that hand. The `Idle` carry rises for an attack or lock-on and lowers
over `CharacterAnimation.CarryRelaxSeconds` once `CombatReadySeconds` has passed. Put away from rest, no clip plays either.

**Sheathing (build spec §7.10, 2026-10-09).** `setSheathed(player, sheathed)` (Result) holsters or draws the held weapon; refused
when unarmed, holster-less (`Weapon.Holster` absent), dead or attacking. The same `LuckboundGrip` Motor6D is re-seated on the
holster's body part `Holster.SheatheSwapSeconds` into the sheathe (back to the hand `DrawSwapSeconds` into the draw); a respawn
keeps it sheathed; an equip or unequip clears it. `isSheathed(player)` stays true until `DrawSeconds` after a draw, and
`CombatSystem` rejects attacks with `"sheathed"` meanwhile. Replication: Player attribute `EquipmentSheathed` (published before
the revision; no revision bump, so combat state is untouched). Client: H (`Combat.Inputs.SHEATHE`; D-pad up on gamepad; X/C/V are
reserved for ability slots) toggles; sheathed, the character uses the unarmed animation set, the stance's `Unequip` clip plays on
sheathe and `Equip` on draw; an attack press while sheathed requests the draw and fires the attack `DrawSeconds` later.
Remote `Equipment_RequestSheath { Sheathed }` (exact shape, `Combat.SheatheCooldownSeconds`).

## 9. Boundaries deliberately deferred

* **Inventory:** `Inventory_RequestEquip` (reserved) will validate ownership and call `EquipmentSystem.equipWeapon` with an owned-instance resolver.
* **Loot:** `LootSystem.grantDrops` → future inventory award → explicit equip; loot never auto-equips; combat never sees the source.
* **Persistence:** `Profile.Inventory`/`EquippedSlots` stay unread (listed in `RESERVED.md`); nothing weapon-related is saved.
* **Fate / persistent attributes:** plug into `EquipmentCore.resolveWeapon` and `DamageCore`'s modifier hook only.
* **Enemy/boss:** implement `receive(event)`; stagger/phase/armour are theirs.
* **Parry (owner direction, 2026-10-07):** weapons need their own parry animation. The defensive action must be resolved
  from weapon content, rather than a zero-damage attack or a Class branch. [COMBAT_DEFENSE.md](COMBAT_DEFENSE.md)
  records settled eligibility, tap/hold, physical/projectile outcomes, input and attack exclusion, with a proposed
  facing rule for owner testing. Owner chose contracts/animations first, then shared server stamina authority before
  combat finalization. Amend §7.9 and §4 before defensive runtime. Existing code has no parry logic. Future shields and parry daggers may supply the same resolved
  defensive action through equipment. The PRIMARY weapon always provides its own parry with no offhand required.
  A future second inventory equip slot may optionally hold a shield, parry dagger or other defensive item; an empty
  offhand slot never disables primary-weapon parry. Neither those items nor the second slot/offhand system is
  implemented in this round (explicit owner clarification, 2026-10-07).
* **Player as damage target / i-frames:** `LocomotionCore.isInvulnerable` stays reserved until enemies deal damage.

## 9b. Fixture clips and references

Round 3 replaces authored `STANCE_*` ids in place using `tools/motion_specs/<weapon>.py` and the shared
`motion_solver.py` through `gen_player_anims.py`. Solved attacks are full-body; carries remain upper-body-only.
The current content PreviewKeys define the count. Staff's underscore-prefixed draft is excluded and its remaining
clips still use the legacy fallback; it is not a finished moveset. The strict offline gate and owner acceptance
procedure are in `docs/TESTING.md` Test U and `docs/design/combat_motion/PIPELINE.md`.

The retained legacy fixture pipeline is: `tools/stance_specs.py` (what each
key must achieve) -> `tools/stance_fit.py` (numerically fits arm and torso angles against the REAL grip transform in
`tools/grip_fk.py`) -> `tools/stance_poses.py` (generated poses) -> `tools/stance_clips.py` -> `tools/gen_player_anims.py`, which writes
`assets/rbxm/animations/STANCE_*.rbxmx` (53 clips, masked to the torso and arms so legs and root keep the shared locomotion). They play
unuploaded in Studio; published play needs group uploads like every other clip. `tools/grip_table.py` fails if its Python grip table drifts
from the `Grip` data in `Content/Weapons/Sword|Greatsword|Spear|Staff.luau`. `tools/render_stance_refs.py` draws pose references (the weapon is drawn from the
true grip transform) into `docs/design/stance_refs/`; `probe_stance.py` / `probe_attacks.py` verify floor clearance, hand contact and the
configured-versus-measured sweep arcs. Real weapons replace these with authored clips; nothing else changes.

### Grip geometry (settled; verified against a live R15 rig)

`RightGripAttachment` sits at the hand (0, -0.158, 0) rotated (-90, 0, 0): its +Y is the hand's -Z (the thumb side). The weapon root is
`A * R * T(-g)` with `A = hand * RightGripAttachment`, `R = CFrame.Angles(Grip.Rotation)` and `g = Grip.Offset`, the weapon-local point in the
fist. Rotation is authored per grip in `Content/Weapons/*` and verified by `tools/grip_table.py`; the current sword ONE
row is `(-45, 40, 0)`, with compound tilt and edge roll. A simple `(-phi, 0, 0)` hold is only an initial authoring example.
The first build used `-90`, which stacked on the attachment's own -90 and pointed the weapon
down the forearm (the dagger hold). Tune live in Studio with `/griptune`, then paste the printed `Grip = {...}` into the weapon file.

## 10. How to add a weapon (after this foundation)

1. Add attacks + moveset + definition to a file in `Content/Weapons/` (copy the nearest `FIXTURE_*`).
2. If it needs a new carry, add a `StanceSet` in `Content/Animations/Stances/`; omit any slot it does not override.
3. Use existing delivery kinds; a new *kind* is a `HitDeliveryCore` strategy plus a validator row (no System change).
4. Numbers that a designer tunes live in the weapon file; shared thresholds in `GameConfig.Combat`.
5. Boot validation (`Schema.validateWeapons`) and `/equipweapon <ID>` are the whole test loop.

## Weapon carry phase sync (2026-10-09)

Walk / Run / Sprint carry clips ride on gait clips of other lengths. `CharacterAnimator` sets each carry's rate to cover
its cycle in the gait's time and re-snaps its TimePosition to the gait's phase (+ `CharacterAnimation.CarryPhaseOffset`,
a cycle fraction per slot) when it drifts more than `CarryPhaseToleranceSeconds` (`AnimationCore.carrySync`). Carry
phase 0 = the weapon arm forward, matching the generated gait clips (right arm forward at t = 0); if a gait clip uses
the other phase, set that slot's offset to 0.5.

