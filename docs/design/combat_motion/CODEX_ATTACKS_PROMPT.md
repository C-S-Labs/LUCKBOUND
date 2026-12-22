# Prompt to paste after `$orchestrate`

LUCKBOUND combat — author the ATTACKS for the greatsword, spear and staff, plus a charged heavy for every weapon.

Branch: continue on `claude/luckbound-combat-weapon-foundation-b80071` (the stances are seated and owner-reviewed
there; commit `main` is NOT up to date with them). Do not push, open a PR, merge main or publish the place unless the
owner says so in this conversation.

Read, in order: `INDEX.md`; the top entry of `docs/WORKLOG.md`; `docs/design/combat_motion/ATTACK_HANDOFF.md` (the
full brief: attack counts, the seamless-chaining rule, the charged-heavy design and its §7.11 spec amendment, tools,
checks, pitfalls); then `FIXTURE_HANDOFF.md` §3, §4, §8 and the frame study for the class you are on.

Deliver in the order of ATTACK_HANDOFF §6: the §7.11 amendment first for owner approval, then per class
(greatsword -> spear -> staff) 2H lights, 2H heavies, 1H lights, 1H heavies, the jump set, the charged heavy. Copy the
sword's construction (`tools/rig_clips/sword.py`, `Content/Weapons/Sword.luau`): every clip starts on the frame it is
entered from and ends on the frame it hands to. After each step send the owner labelled inline images / GIFs and wait
for the Studio verdict. Keep the seated stances unchanged unless an attack cannot start or end on them — ask first.
