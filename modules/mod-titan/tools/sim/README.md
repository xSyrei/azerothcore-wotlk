# Legendary Rune simulator

A deterministic, expected-value combat simulator for level 60 Heroes (Emberforge's cap; `data.LEVEL`): each rune module plays its rotation on `engine.Sim` for 180 sec,
without the rune (its class kit alone) and with every combination of its options, against 1 enemy and a pack of 5.
Hits are expected values (land chance x crit x armor), procs their chance times what they do: a run is exact.

```
TITAN_SIM_DBC=<patched Spell.dbc folder> TITAN_SIM_STOCK_DBC=<stock DBC folder> python3 run.py [module ...]
```

`TITAN_SIM_OUT=<file>` writes `out/<file>` instead of `out/results.json`. Tanks use the pack model
(`engine.TANK_PACK_GROWTH`: each enemy past the first adds 10% of a lone enemy's damage, a pack of 5 dealing 1.4x,
and reductions are scored at that incoming, `Sim.tank_incoming`); `TITAN_SIM_PACK=0` turns it off.
`TITAN_SIM_PROFILE=<profile>` plays every damage rune on that profile (`equal`: Dixecups at the healer's gear budget;
`striker`: that budget as attack power), to compare them on one Hero.

`TITAN_SIM_CONTROL=1` is the controlled test: every rune of a role on one fixed sheet (`profiles.control_profile`):
melee 3500 attack power, ranged 3000 spell power, healer 3000 spell power (no healer cut), tank 30,000 armor and 25%
dodge, parry and block (`Profile.dodge` / `parry` / `block`, read by the tank modules that model avoidance). The hybrid
runes (their damage reads attack power and spell power) are played on a one-stat sheet, as a Hero plays them
(`profiles.HYBRID_PLAYED_AS`): melee, 3500 attack power and 450 spell power (`CONTROL_HYBRID_MELEE`); caster, the
ranged sheet; a rune played either way (the Stormbound Conduit, the Spellblade) on both, scored on their mean (each
combo's own under `sheets`, the baselines under `baseline_sheets`). Before 2026-12-25 they had both stats at once
(`CONTROL_HYBRID`), which made them look up to twice as strong.

A healer's score (`run.py` `metric`, from 2026-12-28) is what the game counts: their heals `engine.HEALER_HEALING`
(0.42, `rune_power.cpp` `HEALER_HEALING_POWER`) times, their absorbs whole; `hps` and `aps` in the results stay raw.

`TITAN_SIM_EFFECTIVE=1` scores the healers on effective healing instead of raw: the group (5 allies, 12,000 health
each) takes `TITAN_SIM_DTPS` damage a second (default 8,000; the tank 40%, the other four 15% each), and a heal fills
only what its ally is missing. `sim.heal(..., ally=)` names the ally (0 is the tank, 1-4 the others, or a list); a
heal without one goes to the most injured. Absorbs count whole. Every result carries `ehps` and `effective` either way.

## Files

- `engine.py`: `Sim` (time, casts, cooldowns, buffs, resources, hits, heals, shields, reductions, autos) and
  `Profile` / `Target`.
- `data.py`: Spell.dbc (the patched one, our spells in it), cast times, durations, `spell_bonus_data` (base database,
  then mod-titan's rows), `spell_ranks`: `rank_at`, `effect`, `cast_time`, `cooldown`, `duration`, `coefficient`.
- `profiles.py`: the Heroes (from character sheets): `dixecups` (melee damage; stands in for tanks too) and `healer`.
- `run.py`: runs the modules, writes `out/results.json`.
- `runes/<rune>.py`: one rune each. `runes/scarlet_benediction.py` is the reference.
- `plan.py`: the balancing plan (each rune's rune scale, amplify and kit bonus) solved from a controlled run.
  Amplify is at least 1.0 (`AMPLIFY_LEAST`): a rune never makes the abilities it names weaker than no rune does.
  `PINNED`: hand-tuned entries (rune scale, amplify, kit bonus) a re-solve keeps as they are, marked `"pinned": true`
  in the plan (the Stormbound Conduit's since 2026-12-26: amplify 1.0, its total held by its scale).
- `plan_to_server.py`: the plan for the server (`src/rune_plan.h`) and the Runes window (`Plan.lua`). A rune's own
  spells go by id (a name several runes share, "Eruption", to each rune its own); it warns on any amplify under 1.0.
  One ability's own tuning (`amplify_by` / `own_by`) goes into the header's `TUNES` by its Spell.dbc name (it warns
  on a name Spell.dbc lacks).
- `band.py`: the balance pass (2026-12-28): `python3 band.py <a controlled run of plan.json> <plan.json> <out>`
  sets each rune's three levers to put its best build in its kind's band (single target, both, pack, by its pack
  to single ratio; healers on healing; tanks as `plan.py` does), its own share and its largest line in bounds;
  pinned runes kept. Run it, simulate its plan, run it again (`BAND_DAMP=1` takes half steps) until it settles.

## A rune module

```python
RUNE, NAME, ROLE, PROFILE = 52, 'Scarlet Benediction', 'heal', 'healer'   # ROLE: damage, heal or tank
SLOTS = [[5 names], [5 names], [5 names]]     # the options, in the rune's own order (Catalog.lua, the enum)

def simulate(sim, picks):                     # picks None: no rune (the class kit alone); else (i, j, k)
    ...                                       # set up, then sim.run(rotation)
```

- `rotation(sim)` returns `None` or a callable that acts: `sim.use(name, effect, cast=, cooldown=, gcd=)` (effect
  lands as the cast ends), `sim.channel(...)`, or anything that moves `sim.busy_until`.
- Damage: `sim.hit(source, amount, school, kind, targets=, rune=)`. `amount` is per target, before armor and crits.
  kind: `melee` (a special), `auto`, `ranged`, `spell`, `dot` (never misses or crits). `rune=True` for the rune's own
  spells that rune power doubles: those in `src/rune_power.h`'s damage list (check); everything else the Hero deals
  takes PLAYER_DAMAGE (1.3) instead, as on the server (the engine applies both).
- Healing: `sim.heal(source, amount, targets=, rune=, modifiers=)`. `modifiers=False` for a rune spell with
  SPELL_ATTR3_IGNORE_CASTER_MODIFIERS (most rune heals); core heals keep the Healer's -30% (`modifiers=True`).
  `rune=True` triples it (rune power's healing list).
- Shields: `sim.shield(source, amount, rune=)`. Damage taken reduced: `sim.reduce(source, fraction, seconds)`.
- Buffs: `sim.apply / aura / stacks / remove`. Cooldowns: `sim.ready / start_cooldown / reduce_cooldown`.
  Resources: `sim.resource / has / spend / gain`. Later things: `sim.at(delay, fn)` (fn(sim)), `sim.every(...)`.
- Autos: `sim.start_autos()`; `sim.on_swing.append(fn)` for procs on swings.
- Weapon strikes: `sim.weapon()` (the sheet's average main-hand hit, attack power in it), `sim.normalized()`.

## Rules for a module

- Translate from the code (`src/runes.cpp`, `src/tank_runes.cpp`, `src/rune_effects.cpp`, ...), not the tooltip:
  cite file:line for every constant in a comment. Use the code's real numbers: most runes store the share the
  tooltip shows and rune power then triples (healing, shields) or doubles (damage) it; Scarlet Benediction's are
  stored as thirds (`RUNE_THIRD`). Model what the code does, bugs included, and list bugs you find.
- The class kit's own spells from the game data (`data.py`): the rank at 80, its base and coefficient. Check
  `src/hero_resources.cpp` (`titan_hero_damage_tuning`) and `client-patch/patch_spells.py` (`hero_tuning`) for
  Emberforge's changes to them.
- The baseline (`picks is None`) is the same Hero with the rune's abilities' bases, no rune: replacements cast as
  the spell they replace.
- A sensible rotation a good player would use; resources (rage, energy, combo points, runes, focus) where they limit
  it; mana is not modelled.
- Approximations (enemy positions, beam widths, proc timing) go in the module's docstring.
- Damage runes: Dixecups for melee and physical ranged; for casters, Dixecups' spell power is low, so also fine to
  use `healer` (2681 spell power) for spell damage runes. Tanks: Dixecups (score: `mitigated_pct`).
