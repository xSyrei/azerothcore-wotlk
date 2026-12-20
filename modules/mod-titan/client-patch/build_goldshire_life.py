#!/usr/bin/env python3
"""Goldshire: hand placements, villagers who go about the town, and more guards on patrol.

Writes ../data/sql/db-world/titan_goldshire.sql:
- hand placements (UPDATE by GUID) the spawn audit got wrong or could not judge: Remy back from the fence,
  Tharynn back by his wagon, Marshal Dughan turned to the road, a guard at the smithy, the wolves that grazed in
  the new town moved out to the fields with a shorter leash. Spawns set from a titan_ file are left alone by
  audit_spawns.py, so the audit does not move them again.
- titan_townsfolk_spot: where villagers go (src/townsfolk.cpp): the inn's chairs, the bar, the smithy, the
  market wagons, around the fountain and open places in the streets, each with how long they stay.
- Goldshire Villager / Traveler templates (npc_titan_townsfolk) and their spawns at street spots.
- three more Stormwind Guards walking loops (waypoint_data paths).

Heights and open ground come from the edited tile (audit_spawns.Tile.open: no building, doodad or slope in the
way); villagers and guards walk with the server's pathfinding, so rebuild mmaps after a tile change
(tools/rebuild-server-maps.sh). Run from client-patch: python3 build_goldshire_life.py
"""
import math
import re
import sys
from pathlib import Path

sys.argv = sys.argv[:1]
import audit_spawns as audit  # noqa: E402

HERE = Path(__file__).resolve().parent
OUTPUT = audit.MODULE_SQL / 'titan_goldshire.sql'
TILE = HERE / 'maps' / 'World' / 'Maps' / 'Azeroth' / 'Azeroth_31_49.adt'

VILLAGER, TRAVELER = 911033, 911034
GUID = 9102000                          # villagers from here, guards from GUID + 50
VILLAGERS, TRAVELERS = 10, 3
FOUNTAIN = (-9432.33, 63.63)
STREETS = 50                            # stroll spots this far from the fountain
SNAP = 8                                # an anchor moves this far at most to stand on open ground

STROLL, SEAT, BAR, SMITHY, MARKET, FOUNTAIN_KIND = range(6)
STAND, SIT_CHAIR = 0, 5                 # UNIT_STAND_STATE_SIT_MEDIUM_CHAIR

# guid: (x, y, orientation, why); z from the ground, the NPC's own if None is given as x
PLACED = {
    80326: (-9498.8, 72.8, 6.23, 'Remy "Two Times": back by his stall, clear of the fence'),
    80327: (-9495.8, 83.8, 5.97, 'Tharynn Bouden: back by his wagon'),
    80334: (None, None, 5.60, 'Marshal Dughan: turned toward the road'),
    80335: (-9444.0, 89.0, 4.71, 'Stormwind Guard: at the smithy, facing the road'),
    79648: (-9371.9, 15.36, 3.1, 'Wolf: out of the new houses, in the field'),
    80341: (-9374.62, 15.23, 1.2, 'Wolf: out of the new houses, in the field'),
    80342: (-9368.9, 29.29, 4.4, 'Mangy Wolf: out of the new houses, in the field'),
}
WOLF_LEASH = {79648: 5, 80341: 5, 80342: 5}

CHAIRS = (26246, 26249, 26255, 26259, 26806, 26807,        # inn, main floor
          26243, 26250, 26251, 26252, 26256, 26792,        # upstairs
          26800, 26801, 26802, 26803, 26804, 26805)        # outside
FARLEY, ARGUS, ANDREW = 80346, 80336, 80339

# guard loops through the town (anchors; each is snapped to open ground), walking, a pause on some corners
PATROLS = [
    ('square', [(-9420, 70, 0), (-9440, 82, 0), (-9466, 80, 4000), (-9476, 60, 0), (-9446, 44, 0),
                (-9420, 50, 4000)]),
    ('north road', [(-9395, 62, 0), (-9370, 68, 6000), (-9395, 62, 0), (-9425, 74, 6000)]),
    ('west road', [(-9505, 78, 0), (-9510, 110, 0), (-9518, 145, 6000), (-9510, 110, 0),
                   (-9480, 72, 6000)]),
]

VILLAGER_MODELS = (87, 341, 13, 213)            # creature_template_model: four looks a creature at most (Idx 0-3)
TRAVELER_MODELS = (16920, 22, 310, 17330)
assert len(VILLAGER_MODELS) <= 4 and len(TRAVELER_MODELS) <= 4

TEMPLATE_COLUMNS = """`entry`, `difficulty_entry_1`, `difficulty_entry_2`, `difficulty_entry_3`,
    `KillCredit1`, `KillCredit2`, `name`, `subname`, `IconName`, `gossip_menu_id`, `minlevel`, `maxlevel`, `exp`,
    `faction`, `npcflag`, `speed_walk`, `speed_run`, `speed_swim`, `speed_flight`, `detection_range`, `rank`,
    `dmgschool`, `DamageModifier`, `BaseAttackTime`, `RangeAttackTime`, `BaseVariance`, `RangeVariance`,
    `unit_class`, `unit_flags`, `unit_flags2`, `dynamicflags`, `family`, `type`, `type_flags`, `lootid`,
    `pickpocketloot`, `skinloot`, `PetSpellDataId`, `VehicleId`, `mingold`, `maxgold`, `AIName`, `MovementType`,
    `HoverHeight`, `HealthModifier`, `ManaModifier`, `ArmorModifier`, `ExperienceModifier`, `RacialLeader`,
    `movementId`, `RegenHealth`, `CreatureImmunitiesId`, `flags_extra`, `ScriptName`, `VerifiedBuild`"""


def template(entry, name, subname):
    return (f"({entry}, 0, 0, 0, 0, 0, '{name}', '{subname}', '', 0, 5, 8, 0, 12, 0, 1, 1.14286, 1, 1, 20, 0, 0, 1,"
            f"\n    2000, 2000, 1, 1, 1, 0, 2048, 0, 0, 7, 0, 0, 0, 0, 0, 0, 0, 0, '', 0, 1, 1, 1, 1, 1, 0, 0, 1,"
            f"\n    0, 0, 'npc_titan_townsfolk', 0)")


def positions(table):
    """{guid: [x, y, z, o]} as the server has them once titan_terrain_spawns.sql has run."""
    rows = {k: [float(r['position_x']), float(r['position_y']), float(r['position_z']), float(r['orientation'])]
            for k, r in audit.load(table).items() if isinstance(k, int)}
    text = audit.OUTPUT.read_text()
    for sets, guid in re.findall(r'UPDATE `' + table + r'` SET ([^;]*?) WHERE `guid` = (\d+);', text):
        for col, v in re.findall(r'`position_([xyz])` = ([-\d.]+)', sets):
            rows[int(guid)]['xyz'.index(col)] = float(v)
    return rows


def snap(t, x, y):
    """The nearest open ground to (x, y), within SNAP yards."""
    for r in range(0, SNAP * 2 + 1):
        ring = [(x, y)] if r == 0 else [(x + r / 2 * math.cos(a / 12 * math.pi), y + r / 2 * math.sin(a / 12 * math.pi))
                                        for a in range(24)]
        for px, py in ring:
            z = t.open(px, py)
            if z is not None:
                return round(px, 2), round(py, 2), round(z, 2)
    raise SystemExit(f'no open ground within {SNAP} yd of ({x}, {y})')


def facing(a, b):
    return round(math.atan2(b[1] - a[1], b[0] - a[0]) % (2 * math.pi), 2)


def before(npc, reach, side=0.0):
    """A spot `reach` yards in front of an NPC (`side` yards to its left), facing it, at its height."""
    x, y, z, o = npc
    px = x + reach * math.cos(o) - side * math.sin(o)
    py = y + reach * math.sin(o) + side * math.cos(o)
    return (round(px, 2), round(py, 2), round(z, 2)), facing((px, py), (x, y))


def stroll_spots(t, count):
    """Open street spots spread out (farthest-point sampling) within STREETS yards of the fountain."""
    cand = []
    for i in range(-STREETS, STREETS + 1, 3):
        for j in range(-STREETS, STREETS + 1, 3):
            x, y = FOUNTAIN[0] + i, FOUNTAIN[1] + j
            if math.hypot(i, j) <= STREETS and math.hypot(i, j) > 9:
                z = t.open(x, y)
                if z is not None and t.open(x + 2, y) is not None and t.open(x, y + 2) is not None:
                    cand.append((round(x, 2), round(y, 2), round(z, 2)))
    chosen = [min(cand, key=lambda c: math.hypot(c[0] - FOUNTAIN[0], c[1] - FOUNTAIN[1]))]
    while len(chosen) < count:
        chosen.append(max(cand, key=lambda c: min(math.hypot(c[0] - p[0], c[1] - p[1]) for p in chosen)))
    return chosen


def main():
    t = audit.Tile(TILE)
    creatures, objects = positions('creature'), positions('gameobject')
    out = ['-- Goldshire: hand placements, townsfolk (src/townsfolk.cpp) and guard patrols.',
           '-- Generated by client-patch/build_goldshire_life.py; edit that and run it again.', '']

    # --- hand placements
    out.append('-- Hand placements (the spawn audit leaves spawns set from a titan_ file alone)')
    for guid, (x, y, o, why) in PLACED.items():
        if x is None:
            out.append(f'UPDATE `creature` SET `orientation` = {o} WHERE `guid` = {guid};')
        else:
            z = t.new(x, y)
            if guid == 80335:                       # the smithy's floor, not the ground under it
                z = creatures[ARGUS][2]
            leash = f', `wander_distance` = {WOLF_LEASH[guid]}' if guid in WOLF_LEASH else ''
            out.append(f'UPDATE `creature` SET `position_x` = {x}, `position_y` = {y}, `position_z` = {z:.2f},\n'
                       f'    `orientation` = {o}{leash} WHERE `guid` = {guid};')
        out.append(f'    -- {why}')
        if x is not None:
            creatures[guid] = [x, y, z, o]
    out.append('')

    # --- spots
    spots = []                                       # (kind, (x, y, z), o, stand, lingerMin, lingerMax, comment)
    for guid in CHAIRS:
        x, y, z, o = objects[guid]
        spots.append((SEAT, (round(x, 2), round(y, 2), round(z, 2)), round(o % (2 * math.pi), 2), SIT_CHAIR,
                      40, 120, f'chair {guid}'))
    for side in (-1.3, 0, 1.3):
        pos, o = before(creatures[FARLEY], 3.0, side)
        spots.append((BAR, pos, o, STAND, 25, 60, 'the bar, Innkeeper Farley'))
    for npc, name in ((ARGUS, 'Smith Argus'), (ANDREW, 'Andrew Krighton')):
        for side in (-1.0, 1.0):
            pos, o = before(creatures[npc], 2.8, side)
            spots.append((SMITHY, pos, o, STAND, 20, 45, name))
    for npc, name in ((80327, 'Tharynn Bouden'), (80326, 'Remy "Two Times"')):
        for side in (-1.0, 1.0):
            x, y, z, o = creatures[npc]
            px = x + 2.8 * math.cos(o) - side * math.sin(o)
            py = y + 2.8 * math.sin(o) + side * math.cos(o)
            sx, sy, sz = snap(t, px, py)
            spots.append((MARKET, (sx, sy, sz), facing((sx, sy), (x, y)), STAND, 20, 45, name))
    for k in range(8):
        a = k / 8 * 2 * math.pi
        x, y = FOUNTAIN[0] + 7.5 * math.cos(a), FOUNTAIN[1] + 7.5 * math.sin(a)
        z = t.open(x, y)
        if z is not None:
            spots.append((FOUNTAIN_KIND, (round(x, 2), round(y, 2), round(z, 2)), facing((x, y), FOUNTAIN), STAND,
                          15, 40, 'the fountain'))
    kept = []                                        # two NPCs' spots this close are one (Argus and Andrew)
    for spot in spots:
        if all(math.dist(spot[1][:2], k[1][:2]) > 1.5 for k in kept):
            kept.append(spot)
    spots = kept
    streets = stroll_spots(t, 16)
    for x, y, z in streets:
        spots.append((STROLL, (x, y, z), round((x * 7 + y * 3) % (2 * math.pi), 2), STAND, 5, 20, 'the streets'))

    out += ['-- Where townsfolk go (kind: 0 stroll, 1 seat, 2 bar, 3 smithy, 4 market, 5 fountain; stand: 5 sits',
            '-- on a chair; linger in seconds)',
            'CREATE TABLE IF NOT EXISTS `titan_townsfolk_spot` (`id` INT UNSIGNED NOT NULL, `map` SMALLINT UNSIGNED'
            ' NOT NULL,',
            '    `kind` TINYINT UNSIGNED NOT NULL, `x` FLOAT NOT NULL, `y` FLOAT NOT NULL, `z` FLOAT NOT NULL,'
            ' `o` FLOAT NOT NULL,',
            '    `stand` TINYINT UNSIGNED NOT NULL DEFAULT 0, `linger_min` INT UNSIGNED NOT NULL DEFAULT 10,',
            '    `linger_max` INT UNSIGNED NOT NULL DEFAULT 30, `comment` VARCHAR(64) NOT NULL DEFAULT \'\','
            ' PRIMARY KEY (`id`))',
            '    ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;',
            'DELETE FROM `titan_townsfolk_spot` WHERE `id` BETWEEN 1 AND 999;',
            'INSERT INTO `titan_townsfolk_spot` (`id`, `map`, `kind`, `x`, `y`, `z`, `o`, `stand`, `linger_min`,'
            ' `linger_max`,',
            '    `comment`) VALUES']
    rows = [f"({i}, 0, {k}, {p[0]}, {p[1]}, {p[2]}, {o}, {s}, {lo}, {hi}, '{c.replace(chr(39), chr(39) * 2)}')"
            for i, (k, p, o, s, lo, hi, c) in enumerate(spots, 1)]
    out.append(',\n'.join(rows) + ';')
    out.append('')

    # --- townsfolk
    out += ['-- Townsfolk: Stormwind faction, walk between the spots above (npc_titan_townsfolk)',
            f'DELETE FROM `creature_template` WHERE `entry` IN ({VILLAGER}, {TRAVELER});',
            f'INSERT INTO `creature_template` ({TEMPLATE_COLUMNS}) VALUES',
            template(VILLAGER, 'Goldshire Villager', '') + ',',
            template(TRAVELER, 'Weary Traveler', '') + ';',
            f'DELETE FROM `creature_template_model` WHERE `CreatureID` IN ({VILLAGER}, {TRAVELER});',
            'INSERT INTO `creature_template_model` (`CreatureID`, `Idx`, `CreatureDisplayID`, `DisplayScale`,'
            ' `Probability`,',
            '    `VerifiedBuild`) VALUES']
    models = [(VILLAGER, i, m) for i, m in enumerate(VILLAGER_MODELS)] + \
             [(TRAVELER, i, m) for i, m in enumerate(TRAVELER_MODELS)]
    out.append(',\n'.join(f'({e}, {i}, {m}, 1, 1, 0)' for e, i, m in models) + ';')
    out += [f'DELETE FROM `creature` WHERE `guid` BETWEEN {GUID} AND {GUID + 99};',
            f'DELETE FROM `creature_addon` WHERE `guid` BETWEEN {GUID} AND {GUID + 99};',
            'INSERT INTO `creature` (`guid`, `id`, `map`, `spawnMask`, `phaseMask`, `position_x`, `position_y`,'
            ' `position_z`,',
            '    `orientation`, `spawntimesecs`, `wander_distance`, `MovementType`, `Comment`) VALUES']
    spawns = []
    for n in range(VILLAGERS + TRAVELERS):
        x, y, z = streets[(n * 5) % len(streets)] if n < len(streets) else streets[n % len(streets)]
        entry = VILLAGER if n < VILLAGERS else TRAVELER
        spawns.append(f"({GUID + n}, {entry}, 0, 1, 1, {x}, {y}, {z}, {round(n * 0.7 % 6.28, 2)}, 120, 0, 0,"
                      f" 'Goldshire townsfolk')")

    # --- guard patrols
    paths = []
    for n, (name, anchors) in enumerate(PATROLS):
        guid = GUID + 50 + n
        points = [snap(t, x, y) + (delay,) for x, y, delay in anchors]
        x, y, z, _ = points[0]
        spawns.append(f"({guid}, 1423, 0, 1, 1, {x}, {y}, {z}, {facing(points[0], points[1])}, 300, 0, 2,"
                      f" 'Goldshire guard patrol: {name}')")
        paths.append((guid, guid * 10, name, points))
    out.append(',\n'.join(spawns) + ';')
    out.append('INSERT INTO `creature_addon` (`guid`, `path_id`, `bytes1`, `bytes2`) VALUES')
    out.append(',\n'.join(f'({g}, {p}, 0, 1)' for g, p, _, _ in paths) + ';')
    ids = ', '.join(str(p) for _, p, _, _ in paths)
    out += [f'DELETE FROM `waypoint_data` WHERE `id` IN ({ids});',
            'INSERT INTO `waypoint_data` (`id`, `point`, `position_x`, `position_y`, `position_z`, `orientation`,'
            ' `velocity`,',
            '    `delay`, `smoothTransition`, `move_type`, `action`, `action_chance`, `wpguid`) VALUES']
    wps = []
    for _, path, name, points in paths:
        for i, (x, y, z, delay) in enumerate(points, 1):
            wps.append(f'({path}, {i}, {x}, {y}, {z}, NULL, 0, {delay}, 0, 0, 0, 100, 0)')
    out.append(',\n'.join(wps) + ';')

    OUTPUT.write_text('\n'.join(out) + '\n')
    print(f'{len(spots)} spots, {len(spawns)} spawns, {len(wps)} waypoints -> {OUTPUT}')


if __name__ == '__main__':
    main()
