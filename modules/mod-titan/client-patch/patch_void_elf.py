#!/usr/bin/env python3
"""The Void Elf, a playable Alliance race in the Goblin's place (race 9: a ChrRaces row the client and the core
already know, never playable; the core's race masks and arrays already reach it, RaceMgr reads it from ChrRaces).

Client DBCs (written to the output folder) and, with --sql, the server's rows of the same (the *_dbc tables the
world server reads over its DBC files):
- ChrRaces.dbc: race 9 is the Void Elf: playable, Alliance (Common), Human's faction template, file name VoidElf
  (the character creation screen's icon and texts, interface/GlueXML).
- Faction, SkillRaceClassInfo and SkillLineAbility: wherever the Human's bit is in a race mask, the Void Elf's is too
  (Alliance and all-race masks are the Human's and more: starting reputations, weapon and armor skills, Common), but
  for the Human's own racials (skill line 754). Thalassian (skill 137, its spell) the Blood Elf's way.
- The look: retail's HD Void Elf models (models/characters_hd/voidelf_*, patch_creatures.py's displays 90214 and
  90215). CharHairGeosets: a style for each hair piece the converter kept (HAIR); CharacterFacialHairStyles: none and
  the man's beards or the woman's earrings (FEATURES); CharSections: the Blood Elf's rows (as many hair and feature
  styles as those), the skin the model's own (character_gltf_to_m2.py's Skin.blp).
- Names (NameGen) and voice (EmotesTextSound, VocalUISounds): the Blood Elf's rows, copied to race 9 (VOICE_OF).
The world data (quests', items' and the rest's race masks; creation; racials): data/sql/db-world/titan_void_elf.sql.

Runs after patch_characters.py (it copies that script's CharSections / CharHairGeosets rows from the output folder;
the other tables from the originals).
Usage: python3 patch_void_elf.py <dir with original DBCs> <output dir> [--sql <out.sql>]
"""

import re
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE_SQL = HERE.parents[2] / 'data' / 'sql' / 'base' / 'db_world'

VOID_ELF = 9
VOID_BIT = 1 << (VOID_ELF - 1)
HUMAN_BIT = 1                           # race 1
BLOOD_ELF = 10
BLOOD_ELF_BIT = 1 << (BLOOD_ELF - 1)
LOOK_OF = BLOOD_ELF                     # CharSections: its skin colors, hair colors and underwear rows
VOICE_OF = BLOOD_ELF                    # names, emote voices and error voices
HUMAN_RACIALS = 754                     # SkillLine "Racial - Human": never the Void Elf's
THALASSIAN = 137                        # SkillLine "Language: Thalassian"

# ChrRaces.dbc (69 fields): its fields by name, the 17 locale strings of a name from NAME (enUS first).
CHR_RACES = {'Flags': 1, 'FactionID': 2, 'ExplorationSound': 3, 'MaleDisplay': 4, 'FemaleDisplay': 5,
             'ClientPrefix': 6, 'BaseLanguage': 7, 'ClientFilestring': 11, 'Cinematic': 12, 'Alliance': 13,
             'Expansion': 68}
NAME, FACIAL_HAIR = 14, (65, 66, 67)
VOID_ELF_ROW = {
    'Flags': 0xC,                       # playable, as every player race
    'FactionID': 1,                     # the Human's faction template (Alliance, PLAYER Human)
    'ExplorationSound': 4142,           # the Blood Elf's
    'MaleDisplay': 90214,               # the HD Void Elf (patch_creatures.py)
    'FemaleDisplay': 90215,
    'BaseLanguage': 7,                  # Common: an Alliance race
    'Cinematic': 0,                     # no intro cinematic
    'Alliance': 0,
    'Expansion': 1,
}
# The prefix names the race's helm models (Helm_Plate_D_01_BeM): the Blood Elf's, as retail's Void Elf wears them
# (there are no Void Elf helms in 3.3.5a: another prefix drew none). The file name keys the creation screen's icon.
STRINGS = {'ClientPrefix': 'Be', 'ClientFilestring': 'VoidElf'}
NAME_TEXT = 'Void Elf'
FACIAL_HAIR_TEXT = ('FEATURES', 'FEATURES', 'NORMAL')   # the features slider: the ponytail with beards or earrings

# The tables copied from the voice's race: (file, fields, race field, has an ID first)
COPIED = [('NameGen.dbc', 4, 2, True, VOICE_OF), ('EmotesTextSound.dbc', 5, 2, True, VOICE_OF),
          ('VocalUISounds.dbc', 7, 2, True, VOICE_OF)]
# The styles (by sex, 0 the man): every hair style of the export (character_gltf_to_m2.py decimates them to fit), a
# style each; and the features, 3.3.5a's one slider for what retail splits in two: the tentacle ponytail (retail's
# FacialB6, the one tentacle kept: none or it, the second facial group, CharacterFacialHairStyles' third geoset) with
# the man's beards (FacialA, none and 2-8: the first group, its first geoset) or the woman's earrings (Piercings,
# none and 1-4: the third group, its second). Each beard or earring with and without it. Ears: 702.
HAIR = {0: list(range(1, 14)), 1: list(range(1, 12))}
TENTACLES = [0, 6]
FEATURES = {0: (0, [0, 2, 3, 4, 5, 6, 7, 8]), 1: (1, [0, 1, 2, 3, 4])}
TENTACLE_FIELD = 2
EARS = 2
SECTION_SKIN, SECTION_FACIAL, SECTION_HAIR, SECTION_UNDERWEAR = 0, 2, 3, 4
SKIN = 'Character\\VoidElf\\{0}\\HD\\VoidElf{0}Skin.blp'
# The underwear's two textures (pelvis, torso): the Blood Elf's cloth on the Void Elf's skin (make_void_underwear.py)
UNDERWEAR = ('Character\\VoidElf\\{0}\\HD\\VoidElf{0}NakedPelvisSkin.blp',
             'Character\\VoidElf\\{0}\\HD\\VoidElf{0}NakedTorsoSkin.blp')
# The race-masked tables: (file, fields, mask fields, skill line field or None, server table)
MASKED = [('Faction.dbc', 57, (2, 3, 4, 5), None, 'faction_dbc'),
          ('SkillRaceClassInfo.dbc', 8, (2,), 1, 'skillraceclassinfo_dbc'),
          ('SkillLineAbility.dbc', 14, (3, 5), 1, 'skilllineability_dbc')]


class Dbc:
    """A WDBC file as rows of uint32 (any field: a string offset, a float's bits)."""

    def __init__(self, path, fields):
        data = Path(path).read_bytes()
        magic, count, n_fields, record_size, string_size = struct.unpack_from('<4s4I', data)
        if magic != b'WDBC' or n_fields != fields or record_size != fields * 4:
            raise ValueError(f'{path}: unexpected layout ({n_fields} fields). Is this a 3.3.5a file?')
        self.fields = fields
        self.rows = [list(struct.unpack_from(f'<{fields}I', data, 20 + i * record_size)) for i in range(count)]
        self.strings = bytearray(data[20 + count * record_size:][:string_size])

    def string(self, offset):
        return self.strings[offset:self.strings.index(b'\0', offset)].decode('utf-8')

    def add_string(self, text):
        if not text:
            return 0
        encoded = text.encode('utf-8') + b'\0'
        found = self.strings.find(b'\0' + encoded)
        if found != -1:
            return found + 1
        offset = len(self.strings)
        self.strings += encoded
        return offset

    def save(self, path):
        body = b''.join(struct.pack(f'<{self.fields}I', *row) for row in self.rows)
        header = struct.pack('<4s4I', b'WDBC', len(self.rows), self.fields, self.fields * 4, len(self.strings))
        Path(path).write_bytes(header + body + self.strings)


def chr_races(dbc):
    row = next(r for r in dbc.rows if r[0] == VOID_ELF)
    for field, value in VOID_ELF_ROW.items():
        row[CHR_RACES[field]] = value
    for field, text in STRINGS.items():
        row[CHR_RACES[field]] = dbc.add_string(text)
    row[NAME] = dbc.add_string(NAME_TEXT)
    for field, text in zip(FACIAL_HAIR, FACIAL_HAIR_TEXT):
        row[field] = dbc.add_string(text)
    return [row]


def masked(dbc, mask_fields, skill_field):
    """The rows whose masks gained the Void Elf's bit (changed in place)."""
    changed = []
    for row in dbc.rows:
        skill = row[skill_field] if skill_field is not None else None
        if skill == HUMAN_RACIALS:
            continue
        before = list(row)
        for field in mask_fields:
            mask = row[field]
            if mask in (0, 0xFFFFFFFF):             # every race already
                continue
            if mask & HUMAN_BIT or (skill == THALASSIAN and mask & BLOOD_ELF_BIT):
                row[field] = mask | VOID_BIT
        if row != before:
            changed.append(row)
    return changed


def copied(dbc, race_field, has_id, source_race):
    """The source race's rows, copied to the Void Elf (new IDs), after any the Void Elf had."""
    dbc.rows = [r for r in dbc.rows if r[race_field] != VOID_ELF]
    next_id = max(r[0] for r in dbc.rows) + 1 if has_id else 0
    for row in [r for r in dbc.rows if r[race_field] == source_race]:
        new = list(row)
        new[race_field] = VOID_ELF
        if has_id:
            new[0] = next_id
            next_id += 1
        dbc.rows.append(new)


def look(source, out):
    """CharSections, CharHairGeosets and CharacterFacialHairStyles for the Void Elf."""
    def read(name, fields):
        return Dbc(out / name if (out / name).exists() else source / name, fields)

    sections = read('CharSections.dbc', 10)
    copied(sections, 1, True, LOOK_OF)
    keep = []
    for row in sections.rows:
        if row[1] != VOID_ELF:
            keep.append(row)
            continue
        sex, section, variation = row[2], row[3], row[8]
        if section == SECTION_HAIR and variation >= len(HAIR[sex]):
            continue
        if section == SECTION_FACIAL and variation >= len(FEATURES[sex][1]) * len(TENTACLES):
            continue
        gender = 'Male' if sex == 0 else 'Female'
        if section == SECTION_SKIN:
            row[4] = sections.add_string(SKIN.format(gender))
        if section == SECTION_UNDERWEAR:
            row[4], row[5] = (sections.add_string(t.format(gender)) for t in UNDERWEAR)
        keep.append(row)
    # The client indexes CharSections in file order (Wow.exe 0x4F3DD0): each race, sex, section and variation's
    # rows must be together, or its tables keep pointers to memory never written (a crash: ERROR #132 at 0x4E7DC1).
    # patch_characters.py's save sorted the rows by ID, which scatters them: write them grouped.
    sections.rows = sorted(keep, key=lambda r: (r[1], r[2], r[3], r[8], r[9], r[0]))
    sections.save(out / 'CharSections.dbc')

    hair = read('CharHairGeosets.dbc', 6)
    hair.rows = [r for r in hair.rows if r[1] != VOID_ELF]
    next_id = max(r[0] for r in hair.rows) + 1
    for sex, geosets in HAIR.items():
        for variation, geoset in enumerate(geosets):
            hair.rows.append([next_id, VOID_ELF, sex, variation, geoset, 0])
            next_id += 1
    hair.save(out / 'CharHairGeosets.dbc')

    facial = read('CharacterFacialHairStyles.dbc', 8)
    facial.rows = [r for r in facial.rows if r[0] != VOID_ELF]
    for sex, (field, pieces) in FEATURES.items():
        variation = 0
        for tentacle in TENTACLES:
            for piece in pieces:
                geosets = [0, 0, 0, 0, EARS]
                geosets[field] = piece
                geosets[TENTACLE_FIELD] = tentacle
                facial.rows.append([VOID_ELF, sex, variation, *geosets])
                variation += 1
    facial.save(out / 'CharacterFacialHairStyles.dbc')


def columns(table):
    """(name, kind) of a *_dbc table's columns, in order: kind 's' text, 'f' float, 'i' integer."""
    text = (BASE_SQL / f'{table}.sql').read_text()
    body = text[text.index('CREATE TABLE'):]
    body = body[:body.index('PRIMARY KEY')]
    out = []
    for name, kind in re.findall(r'^\s+`([^`]+)` (\w+)', body, re.M):
        out.append((name, 's' if kind in ('varchar', 'text') else 'f' if kind == 'float' else 'i'))
    return out


def sql_rows(dbc, table, rows):
    cols = columns(table)
    if len(cols) != dbc.fields:
        raise ValueError(f'{table}: {len(cols)} columns for {dbc.fields} fields')
    values = []
    for row in rows:
        out = []
        for value, (_, kind) in zip(row, cols):
            if kind == 's':
                out.append("'" + dbc.string(value).replace("'", "''") + "'" if value else "''")
            elif kind == 'f':
                out.append(repr(round(struct.unpack('<f', struct.pack('<I', value))[0], 6)))
            else:
                out.append(str(struct.unpack('<i', struct.pack('<I', value))[0]))
        values.append('(' + ','.join(out) + ')')
    names = ','.join(f'`{n}`' for n, _ in cols)
    ids = ','.join(str(r[0]) for r in rows)
    return (f'DELETE FROM `{table}` WHERE `ID` IN ({ids});\nINSERT INTO `{table}` ({names}) VALUES\n'
            + ',\n'.join(values) + ';\n')


def main():
    args = sys.argv[1:]
    sql_path = None
    if '--sql' in args:
        sql_path = Path(args[args.index('--sql') + 1])
        del args[args.index('--sql'):args.index('--sql') + 2]
    if len(args) != 2:
        sys.exit(__doc__)
    source, out = Path(args[0]), Path(args[1])
    out.mkdir(parents=True, exist_ok=True)

    def read(name, fields):                         # an earlier script's output first
        return Dbc(out / name if (out / name).exists() else source / name, fields)

    sql = ['-- Generated by modules/mod-titan/client-patch/patch_void_elf.py: the Void Elf (race 9) in the server\'s',
           '-- copies of the DBC rows the client patch changes. Do not edit by hand.', '']
    races = Dbc(source / 'ChrRaces.dbc', 69)       # the originals: no other script changes them (and the
    # changed rows are told from them)
    row = chr_races(races)
    races.save(out / 'ChrRaces.dbc')
    sql.append(sql_rows(races, 'chrraces_dbc', row))
    print(f'Wrote {out / "ChrRaces.dbc"} (race {VOID_ELF}: {NAME_TEXT})')

    for name, fields, mask_fields, skill_field, table in MASKED:
        dbc = Dbc(source / name, fields)
        rows = masked(dbc, mask_fields, skill_field)
        dbc.save(out / name)
        for start in range(0, len(rows), 500):
            sql.append(sql_rows(dbc, table, rows[start:start + 500]))
        print(f'Wrote {out / name} ({len(rows)} rows with the {NAME_TEXT}\'s bit)')

    look(source, out)
    print(f'Wrote the {NAME_TEXT}\'s look: {len(HAIR[0])} and {len(HAIR[1])} hair styles, '
          f'{len(FEATURES[0][1]) * len(TENTACLES)} and {len(FEATURES[1][1]) * len(TENTACLES)} features')
    for name, fields, race_field, has_id, source_race in COPIED:
        dbc = read(name, fields)
        copied(dbc, race_field, has_id, source_race)
        dbc.save(out / name)
        print(f'Wrote {out / name} (race {source_race}\'s rows for the {NAME_TEXT})')

    if sql_path:
        sql_path.write_text('\n'.join(sql))
        print(f'Wrote {sql_path}')


if __name__ == '__main__':
    main()
