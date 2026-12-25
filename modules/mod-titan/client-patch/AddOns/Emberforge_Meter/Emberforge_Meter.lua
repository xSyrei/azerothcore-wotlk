-- Emberforge Meter: the numbers. Reads the combat log and adds up, per fight, what you, your group and the enemies
-- you fight do: damage, healing, absorbs, resources, kills, interrupts, dispels, deaths, cooldowns and aura uptime,
-- per ability and per target. Pets, guardians and totems count for their owner (from the summon in the combat log,
-- and the pet units of the group). Modes.lua says what each mode shows; Window.lua and Breakdown.lua draw it.
--
-- Fights: one starts when you or someone in your group deals or takes hostile damage (or you enter combat), and ends
-- once nobody in the group is in combat (UnitAffectingCombat, polled). Each is named after the enemy that took the
-- most damage. The meter keeps the current fight, the last few (a setting, 10 at first) and Overall.
--
-- Every Hero is the same hidden class, so there are no class colours: your own bar is ember gold, everyone else's a
-- colour picked from their name, and abilities are coloured by their school.
--
-- 3.3.5a combat log: (timestamp, event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags, ...), no hideCaster
-- and no raid flags. SPELL_* events add spellId, spellName, spellSchool before the rest. Nothing here allocates per
-- event once an actor, an ability and a target have been seen (the death recap reuses a ring of 10 slots per Hero).
local M = {}
EmberforgeMeter = M

local FIGHT_GRACE = 2       -- sec after the last hostile hit before an out-of-combat group ends the fight
local POLL = 0.5            -- sec between combat checks while a fight is on
local IDLE_GAP = 3.5        -- a longer pause between someone's hits does not count as their active time
local RECAP = 10            -- events kept before a death

-- Combat log unit flags (3.3.5a COMBATLOG_OBJECT_*).
local MINE, GROUP = 0x1, 0x7                -- affiliation mine; mine, party or raid
local HOSTILE = 0x60                         -- reaction hostile or neutral
local TYPE_PLAYER = 0x400
local TYPE_GUARDIAN, TYPE_OBJECT = 0x2000, 0x4000
local band = bit.band

-- Settings the numbers read (Settings.lua points this at the saved General page).
M.opts = { segments = 10, timeMeasure = "active", numbers = "short" }

-- Spell schools (bit mask), and anything mixed.
M.SCHOOLS = {
    [1] = { "Physical", 0.80, 0.70, 0.55 },
    [2] = { "Holy", 1.00, 0.88, 0.45 },
    [4] = { "Fire", 1.00, 0.42, 0.14 },
    [8] = { "Nature", 0.42, 0.85, 0.30 },
    [16] = { "Frost", 0.45, 0.75, 1.00 },
    [32] = { "Shadow", 0.62, 0.40, 0.95 },
    [64] = { "Arcane", 0.98, 0.52, 0.92 },
}
M.MIXED = { "Mixed", 0.30, 0.85, 0.78 }

function M.SchoolColor(school)
    local entry = M.SCHOOLS[school or 1] or M.MIXED
    return entry[2], entry[3], entry[4], entry[1]
end

-- Your bar (the Bars page can change it), and a fixed palette everyone else's name picks from: clear, mid-bright
-- colours that keep white text readable on top.
M.SELF_COLOR = { 0.98, 0.72, 0.24 }
M.PALETTE = {
    { 0.24, 0.58, 0.86 }, { 0.22, 0.68, 0.46 }, { 0.58, 0.40, 0.86 }, { 0.84, 0.32, 0.40 },
    { 0.48, 0.68, 0.22 }, { 0.16, 0.62, 0.66 }, { 0.78, 0.42, 0.68 }, { 0.40, 0.50, 0.88 },
    { 0.74, 0.58, 0.28 }, { 0.30, 0.58, 0.36 }, { 0.88, 0.48, 0.26 }, { 0.42, 0.62, 0.78 },
}

local nameColors = {}
function M.NameColor(name, mine)
    if mine then
        return M.SELF_COLOR
    end
    local color = nameColors[name or ""]
    if not color then
        local hash = 7
        for i = 1, #(name or "") do
            hash = (hash * 31 + name:byte(i)) % 2147483647
        end
        color = M.PALETTE[hash % #M.PALETTE + 1]
        nameColors[name or ""] = color
    end
    return color
end

-- 12,345,678 (the Full number format).
local function Grouped(value)
    local text = string.format("%d", value)
    local sign, digits = text:match("^(-?)(%d+)$")
    digits = digits:reverse():gsub("(%d%d%d)", "%1,"):reverse():gsub("^,", "")
    return sign .. digits
end

-- Short: 950, 1.5K, 12.3K, 1.31M, 2.05B; Precise: 1.52K, 12.35K, 1.312M; Full: 12,345.
function M.Abbrev(value)
    value = value or 0
    local format = M.opts.numbers
    if format == "full" then
        return Grouped(math.floor(value + 0.5))
    end
    local precise = format == "precise"
    local size = math.abs(value)
    if size >= 1e9 then
        return string.format(precise and "%.3fB" or "%.2fB", value / 1e9)
    elseif size >= 1e6 then
        return string.format(precise and "%.3fM" or "%.2fM", value / 1e6)
    elseif size >= 1e3 then
        return string.format(precise and "%.2fK" or "%.1fK", value / 1e3)
    end
    return string.format("%d", value)
end

function M.Clock(seconds)
    seconds = math.max(0, math.floor(seconds or 0))
    local h, m, s = math.floor(seconds / 3600), math.floor(seconds / 60) % 60, seconds % 60
    if h > 0 then
        return string.format("%d:%02d:%02d", h, m, s)
    end
    return string.format("%d:%02d", m, s)
end

function M.Percent(part, whole)
    return string.format("%.1f%%", (whole or 0) > 0 and (part or 0) / whole * 100 or 0)
end

-- Segments --------------------------------------------------------------------------------------------------------

-- actors: the group by GUID; foes: enemies by name; spells and zones: what hit the group, by spell.
local function NewSegment(name)
    return { name = name, start = GetTime(), last = GetTime(), count = 0, actors = {}, foes = {}, spells = {},
        zones = {} }
end

local function NewOverall()
    local overall = NewSegment("Overall")
    overall.overall, overall.time = true, 0
    return overall
end

M.history = {}              -- finished fights, newest first
M.current = nil             -- the fight going on, or the last one
M.overall = NewOverall()
M.serial = 0                -- goes up on every change: a window redraws when it has not drawn this one

function M.Touch()
    M.serial = M.serial + 1
end

local playerGUID, playerName
local owners, ownerNames = {}, {}           -- pet GUID -> owner GUID; owner GUID -> name
local unitOf = {}                           -- group GUID -> unit id (for health in the death recap)
local shields = {}                          -- GUID -> who last put a known absorb on them
local buffs, debuffs = {}, {}               -- uptime state: aura holder / caster GUID -> spell id -> state
local rings = {}                            -- group player GUID -> their last RECAP events

function M.Live()
    return M.current ~= nil and M.current.live == true
end

-- 0: the current (or last) fight; -1: Overall; 1..n: the fights before, newest first.
function M.Segment(index)
    if index == -1 then
        return M.overall
    elseif index == 0 or not index then
        return M.current or M.history[1]
    end
    return M.history[index]
end

function M.Duration(segment)
    if not segment then
        return 0
    end
    if segment.overall then
        return segment.time + (M.Live() and (GetTime() - M.current.start) or 0)
    end
    return (segment.finish or GetTime()) - segment.start
end

function M.SegmentName(index)
    local segment = M.Segment(index)
    if index == -1 then
        return "Overall"
    elseif index == 0 then
        return (segment and not segment.live) and segment.name or "Current fight"
    end
    return segment and segment.name or "Fight"
end

local SeedAuras, FoldAuras, ClearDebuffs        -- below

local function Begin()
    if not M.Live() then
        M.current = NewSegment("Fight")
        M.current.live = true
        M.Touch()
        SeedAuras()
    end
    M.current.last = GetTime()
end
M.Begin = Begin

function M.EndFight()
    local fight = M.current
    if not fight or not fight.live then
        return
    end
    fight.finish = math.max(fight.last, fight.start)
    FoldAuras(fight.finish)
    ClearDebuffs()
    fight.live = false
    M.overall.time = M.overall.time + (fight.finish - fight.start)
    if fight.count == 0 then
        M.current = nil                     -- nothing happened: not kept
        M.Touch()
        return
    end
    local best, most = nil, 0
    for name, foe in pairs(fight.foes) do
        if (foe.taken or 0) > most then
            best, most = name, foe.taken
        end
    end
    fight.name = best or "Fight"
    table.insert(M.history, 1, fight)
    M.Trim()
    M.Touch()
end

-- Keeps only as many past fights as the General page says.
function M.Trim()
    local keep = math.max(1, M.opts.segments or 10)
    while #M.history > keep do
        table.remove(M.history)
    end
end

-- Clears every fight at once (no question asked).
function M.Reset()
    M.history = {}
    M.current = nil
    M.overall = NewOverall()
    owners, ownerNames, shields = {}, {}, {}
    M.ScanGroup()
    M.Touch()
end

-- Actors, abilities and targets -------------------------------------------------------------------------------------

local function Actor(segment, guid, name)
    local actor = segment.actors[guid]
    if not actor then
        actor = { guid = guid, name = name or "?", mine = guid == playerGUID }
        segment.actors[guid] = actor
    end
    return actor
end
M.Actor = Actor

-- An enemy, or a spell that hit the group: keyed by name or spell id.
local function Item(pool, key, name, school, icon)
    local item = pool[key]
    if not item then
        item = { guid = key, name = name or "?", school = school, icon = icon }
        if not icon and type(key) == "number" and key > 0 and GetSpellInfo then
            item.icon = select(3, GetSpellInfo(key))
        end
        pool[key] = item
    end
    return item
end

local function Add(item, field, amount)
    item[field] = (item[field] or 0) + amount
end

local function Sub(item, key)
    local list = item[key]
    if not list then
        list = {}
        item[key] = list
    end
    return list
end

-- name -> amount, under item[key] (who was hit, who healed, what was interrupted).
local function Tally(item, key, name, amount)
    local list = Sub(item, key)
    name = name or "Unknown"
    list[name] = (list[name] or 0) + amount
end

-- An ability's tally under item[key][from][id]: `from` is "" for the item's own, a pet's name, or who hit them.
local function Ability(item, key, from, id, name, school, icon)
    local list = Sub(item, key)
    local group = list[from]
    if not group then
        group = {}
        list[from] = group
    end
    local entry = group[id]
    if not entry then
        if not icon and type(id) == "number" and id > 0 and GetSpellInfo then
            icon = select(3, GetSpellInfo(id))
        end
        entry = { id = id, name = name or "?", school = school, from = from, icon = icon, total = 0, hits = 0,
            crits = 0, max = 0, nTotal = 0, nMax = 0, cTotal = 0, cMax = 0, ticks = 0, overheal = 0, absorbed = 0,
            glancing = 0, crushing = 0, label = from ~= "" and ((name or "?") .. " (" .. from .. ")") or name or "?" }
        group[id] = entry
    end
    return entry
end
M.Ability = Ability

local periodic = false                      -- the event being read is a periodic tick

local function Hit(entry, amount, critical)
    entry.total = entry.total + amount
    entry.hits = entry.hits + 1
    if periodic then
        entry.ticks = entry.ticks + 1
    end
    if critical then
        entry.crits = entry.crits + 1
        entry.cTotal = entry.cTotal + amount
        if not entry.cMin or amount < entry.cMin then
            entry.cMin = amount
        end
        if amount > entry.cMax then
            entry.cMax = amount
        end
    else
        entry.nTotal = entry.nTotal + amount
        if not entry.nMin or amount < entry.nMin then
            entry.nMin = amount
        end
        if amount > entry.nMax then
            entry.nMax = amount
        end
    end
    if not entry.min or amount < entry.min then
        entry.min = amount
    end
    if amount > entry.max then
        entry.max = amount
    end
end

local function Count(entry)
    entry.total = entry.total + 1
    entry.hits = entry.hits + 1
end

local function Miss(entry, missType)
    local missed = entry.missed
    if not missed then
        missed = {}
        entry.missed = missed
    end
    missed[missType or "MISS"] = (missed[missType or "MISS"] or 0) + 1
end

-- Time spent acting: the gaps between someone's hits, each up to IDLE_GAP.
local function Active(actor, field, now)
    local lastField = field == "dAct" and "dLast" or "hLast"
    local last = actor[lastField]
    if last and now - last <= IDLE_GAP then
        actor[field] = (actor[field] or 0) + (now - last)
    end
    actor[lastField] = now
end

-- Who a source counts for: a group player themselves, a pet its owner (with the pet's name).
local function Owner(guid, name, flags)
    if not flags or band(flags, GROUP) == 0 then
        return nil
    end
    if band(flags, TYPE_PLAYER) ~= 0 then
        return guid, name, nil
    end
    local owner = owners[guid]
    if owner then
        return owner, ownerNames[owner] or "?", name or "Pet"
    end
    if band(flags, MINE) ~= 0 and playerGUID then
        return playerGUID, playerName, name or "Pet"
    end
    return nil
end
M.Owner = Owner

local function GroupPlayer(flags)
    return flags ~= nil and band(flags, GROUP) ~= 0 and band(flags, TYPE_PLAYER) ~= 0
end

local function Foe(flags)
    return flags ~= nil and band(flags, GROUP) == 0 and band(flags, HOSTILE) ~= 0
end

-- Records into the live fight and Overall: fn(segment, ...) for each.
local function Both(fn, ...)
    M.current.count = M.current.count + 1
    fn(M.current, ...)
    fn(M.overall, ...)
    M.Touch()
end

-- Damage -------------------------------------------------------------------------------------------------------------

local function AddDamage(segment, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical, missType,
        now)
    local actor = Actor(segment, ownerGUID, ownerName)
    local entry = Ability(actor, "spells", pet or "", id, name, school)
    Active(actor, "dAct", now)
    local foe = Item(segment.foes, dstName or "Unknown", dstName)
    local against = Ability(foe, "takenFrom", ownerName or "?", id, name, school)
    if missType then
        Miss(entry, missType)
        Miss(against, missType)
        return
    end
    Hit(entry, amount, critical)
    Hit(against, amount, critical)
    Add(actor, "damage", amount)
    Tally(actor, "dTargets", dstName, amount)
    Add(foe, "taken", amount)
    Tally(foe, "from", ownerName, amount)
end

local function AddFriendly(segment, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical)
    local actor = Actor(segment, ownerGUID, ownerName)
    Hit(Ability(actor, "ffSpells", pet or "", id, name, school), amount, critical)
    Add(actor, "friendly", amount)
    Tally(actor, "ffTargets", dstName, amount)
end

-- What hit a group player: on them (by source), and by spell (all of it, and periodic or ground damage apart).
local function AddTaken(segment, dstGUID, dstName, srcName, id, name, school, amount, critical, missType, zone)
    local actor = Actor(segment, dstGUID, dstName)
    local entry = Ability(actor, "takenFrom", srcName or "Unknown", id, name, school)
    local spell = Item(segment.spells, id, name, school, id == 0 and "Interface\\Icons\\INV_Sword_04" or nil)
    local bySource = Ability(spell, "bySource", srcName or "Unknown", id, name, school)
    if missType then
        Miss(entry, missType)
        Miss(bySource, missType)
        return
    end
    Hit(entry, amount, critical)
    Add(actor, "taken", amount)
    Tally(actor, "tSources", srcName, amount)
    Hit(bySource, amount, critical)
    Add(spell, "taken", amount)
    Tally(spell, "hit", dstName, amount)
    if zone then
        local area = Item(segment.zones, id, name, school)
        Hit(Ability(area, "bySource", srcName or "Unknown", id, name, school), amount, critical)
        Add(area, "taken", amount)
        Tally(area, "hit", dstName, amount)
    end
end

-- An absorb on a group player: to whoever last shielded them, else to them as "Absorbs".
local function AddPrevented(segment, dstGUID, dstName, amount)
    local shield = shields[dstGUID]
    local actor, entry
    if shield and shield.guid then
        actor = Actor(segment, shield.guid, shield.name)
        entry = Ability(actor, "prevSpells", "", shield.id, shield.spell, shield.school)
    else
        actor = Actor(segment, dstGUID, dstName)
        entry = Ability(actor, "prevSpells", "", "absorb", "Absorbs", 2, "Interface\\Icons\\Spell_Holy_PowerWordShield")
    end
    Hit(entry, amount, false)
    Add(actor, "prevented", amount)
    Tally(actor, "prevTargets", dstName, amount)
end

-- The death recap: the last RECAP hits and heals on each group player, in a ring of reused slots.
local function Recap(guid, now, amount, id, name, school, source, critical)
    local ring = rings[guid]
    if not ring then
        ring = { pos = 0, n = 0 }
        for i = 1, RECAP do
            ring[i] = {}
        end
        rings[guid] = ring
    end
    ring.pos = ring.pos % RECAP + 1
    ring.n = math.min(ring.n + 1, RECAP)
    local slot = ring[ring.pos]
    slot.time, slot.amount, slot.id, slot.name, slot.school, slot.source, slot.critical =
        now, amount, id, name, school, source, critical
    local unit = unitOf[guid]
    local max = unit and UnitHealthMax and UnitHealthMax(unit) or 0
    slot.hp = max > 0 and UnitHealth(unit) / max or nil
end

-- How each event's arguments are laid out after the 8 common ones.
local SWING, SPELL, SWING_MISS, SPELL_MISS, ENVIRONMENT = 1, 2, 3, 4, 5
local DAMAGE = {
    SWING_DAMAGE = SWING,
    RANGE_DAMAGE = SPELL, SPELL_DAMAGE = SPELL, SPELL_PERIODIC_DAMAGE = SPELL, SPELL_BUILDING_DAMAGE = SPELL,
    DAMAGE_SHIELD = SPELL, DAMAGE_SPLIT = SPELL,
    SWING_MISSED = SWING_MISS,
    RANGE_MISSED = SPELL_MISS, SPELL_MISSED = SPELL_MISS, SPELL_PERIODIC_MISSED = SPELL_MISS,
    DAMAGE_SHIELD_MISSED = SPELL_MISS,
    ENVIRONMENTAL_DAMAGE = ENVIRONMENT,
}
local ENVIRONMENT_NAMES = { FALLING = "Falling", DROWNING = "Drowning", FATIGUE = "Fatigue", FIRE = "Fire",
    LAVA = "Lava", SLIME = "Slime" }

local function Damage(event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags,
        a1, a2, a3, a4, a5, a6, a7, a8, a9, a10)
    local kind = DAMAGE[event]
    local id, name, school, amount, critical, absorbed, missType
    if kind == SWING then
        id, name, school, amount, absorbed, critical = 0, "Melee", 1, a1, a6, a7
    elseif kind == SPELL then
        id, name, school, amount, absorbed, critical = a1, a2, a3, a4, a9, a10
    elseif kind == SWING_MISS then
        id, name, school, missType, absorbed = 0, "Melee", 1, a1, a2
    elseif kind == SPELL_MISS then
        id, name, school, missType, absorbed = a1, a2, a3, a4, a5
    else
        id, name, school, amount, absorbed = a1 or "?", ENVIRONMENT_NAMES[a1] or "Environment", 1, a2, a7
        srcName, srcFlags = "Environment", 0
    end
    amount = amount or 0
    if missType and missType ~= "ABSORB" then
        absorbed = nil                                  -- a resist's or a block's amount is not an absorb
    end
    absorbed = tonumber(absorbed) or 0
    periodic = event == "SPELL_PERIODIC_DAMAGE" or event == "SPELL_PERIODIC_MISSED"

    local ownerGUID, ownerName, pet = Owner(srcGUID, srcName, srcFlags)
    local dstGroup = band(dstFlags, GROUP) ~= 0
    local taken = GroupPlayer(dstFlags)
    if taken and not missType then
        Recap(dstGUID, GetTime(), -amount, id, name, school, srcName, critical)
    end
    local hostile = (ownerGUID and not dstGroup) or (taken and kind ~= ENVIRONMENT and band(srcFlags, GROUP) == 0)
    if hostile then
        Begin()                                         -- hostile damage starts (or keeps) a fight
    elseif not M.Live() then
        return
    end
    local now = GetTime()
    if ownerGUID and not dstGroup then
        Both(AddDamage, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical, missType, now)
    elseif ownerGUID and dstGroup and srcGUID ~= dstGUID and not missType and ownerGUID ~= dstGUID then
        Both(AddFriendly, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical)
    end
    if taken then
        -- Auras and void zones: ticks from outside the group, and hits from objects and unowned guardians.
        local zone = kind ~= ENVIRONMENT and band(srcFlags, GROUP) == 0 and (periodic
            or band(srcFlags, TYPE_OBJECT + TYPE_GUARDIAN) ~= 0 or srcName == nil)
        Both(AddTaken, dstGUID, dstName, srcName, id, name, school, amount, critical, missType, zone)
        if absorbed > 0 then
            Both(AddPrevented, dstGUID, dstName, absorbed)
        end
    end
    periodic = false
end

-- Healing ------------------------------------------------------------------------------------------------------------

local function AddHeal(segment, ownerGUID, ownerName, pet, dstName, id, name, school, amount, overheal, absorbed,
        critical, now)
    local actor = Actor(segment, ownerGUID, ownerName)
    local entry = Ability(actor, "heals", pet or "", id, name, school)
    local effective = math.max(0, amount - overheal)
    Active(actor, "hAct", now)
    Hit(entry, effective, critical)
    entry.overheal = entry.overheal + overheal
    Add(actor, "healing", effective)
    Add(actor, "overheal", overheal)
    if effective > 0 then
        Tally(actor, "hTargets", dstName, effective)
    end
    if overheal > 0 then
        Tally(actor, "ohTargets", dstName, overheal)
    end
    if absorbed > 0 then
        Hit(Ability(actor, "haSpells", pet or "", id, name, school), absorbed, false)
        Add(actor, "healAbsorbed", absorbed)
        Tally(actor, "haTargets", dstName, absorbed)
    end
end

local function AddHealTaken(segment, dstGUID, dstName, srcName, id, name, school, amount, critical)
    local actor = Actor(segment, dstGUID, dstName)
    Hit(Ability(actor, "htSpells", srcName or "Unknown", id, name, school), amount, critical)
    Add(actor, "healTaken", amount)
    Tally(actor, "htSources", srcName, amount)
end

local function AddEnemyHeal(segment, srcName, dstName, id, name, school, amount, overheal, critical)
    local foe = Item(segment.foes, srcName or "Unknown", srcName)
    local entry = Ability(foe, "heals", "", id, name, school)
    Hit(entry, amount, critical)
    entry.overheal = entry.overheal + overheal
    Add(foe, "healing", amount)
    Tally(foe, "hTargets", dstName, amount)
end

local function Heal(event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags, a1, a2, a3, a4, a5, a6, a7)
    local id, name, school, amount, overheal, absorbed, critical = a1, a2, a3, a4 or 0, a5 or 0, a6 or 0, a7
    local effective = math.max(0, amount - overheal)
    local onGroup = GroupPlayer(dstFlags)
    if onGroup and effective > 0 then
        Recap(dstGUID, GetTime(), effective, id, name, school, srcName, critical)
    end
    if not M.Live() then
        return                                          -- healing counts in fights only
    end
    periodic = event == "SPELL_PERIODIC_HEAL"
    local ownerGUID, ownerName, pet = Owner(srcGUID, srcName, srcFlags)
    if ownerGUID then
        Both(AddHeal, ownerGUID, ownerName, pet, dstName, id, name, school, amount, overheal, absorbed, critical,
            GetTime())
    elseif Foe(srcFlags) then
        Both(AddEnemyHeal, srcName, dstName, id, name, school, effective, overheal, critical)
    end
    if onGroup and effective > 0 then
        Both(AddHealTaken, dstGUID, dstName, srcName, id, name, school, effective, critical)
    end
    periodic = false
end

-- Resources ----------------------------------------------------------------------------------------------------------

M.POWERS = { [0] = "mana", [1] = "rage", [3] = "energy", [6] = "runic" }

local function AddEnergize(segment, dstGUID, dstName, srcName, key, id, name, school, amount, own)
    local actor = Actor(segment, dstGUID, dstName)
    Hit(Ability(actor, key .. "Spells", own and "" or (srcName or "Unknown"), id, name, school), amount, false)
    Add(actor, key, amount)
    Tally(actor, key .. "From", srcName, amount)
end

local function Energize(_, srcGUID, srcName, _, dstGUID, dstName, dstFlags, a1, a2, a3, a4, a5)
    local key = M.POWERS[a5 or -1]
    if not key or not M.Live() or not GroupPlayer(dstFlags) or (a4 or 0) <= 0 then
        return
    end
    Both(AddEnergize, dstGUID, dstName, srcName, key, a1, a2, a3, a4, srcGUID == dstGUID)
end

-- Counted actions: interrupts, dispels, CC breaks, resurrections, killing blows, cooldowns -------------------------

-- field: the actor's count; list: abilities (from, id, name, school); targets: name -> count.
local function AddCount(segment, ownerGUID, ownerName, field, list, from, id, name, school, targets, target, icon)
    local actor = Actor(segment, ownerGUID, ownerName)
    Count(Ability(actor, list, from or "", id, name, school, icon))
    Add(actor, field, 1)
    if targets then
        Tally(actor, targets, target, 1)
    end
end

local SKULL = "Interface\\Icons\\INV_Misc_Bone_HumanSkull_01"

-- Defensive and raid cooldowns counted by the Cooldowns mode (by name, every rank; rune spells by id below).
M.COOLDOWNS = {}
for _, name in ipairs({ "Shield Wall", "Last Stand", "Enraged Regeneration", "Spell Reflection", "Divine Shield",
    "Divine Protection", "Hand of Protection", "Hand of Sacrifice", "Hand of Salvation", "Lay on Hands",
    "Aura Mastery", "Divine Sacrifice", "Divine Guardian", "Ice Block", "Icebound Fortitude", "Anti-Magic Shell",
    "Anti-Magic Zone", "Vampiric Blood", "Unbreakable Armor", "Lichborne", "Barkskin", "Survival Instincts",
    "Frenzied Regeneration", "Tranquility", "Innervate", "Evasion", "Cloak of Shadows", "Pain Suppression",
    "Guardian Spirit", "Divine Hymn", "Hymn of Hope", "Dispersion", "Power Infusion", "Shamanistic Rage",
    "Mana Tide Totem", "Heroism", "Bloodlust", "Deterrence", "Tricks of the Trade", "Misdirection" }) do
    M.COOLDOWNS[name] = true
end
M.COOLDOWN_IDS = {}                         -- [spellId] = true, for custom rune cooldowns

-- Auras whose absorbs Damage Prevented credits to whoever cast them (by name, every rank).
M.ABSORBS = {}
for _, name in ipairs({ "Power Word: Shield", "Divine Aegis", "Sacred Shield", "Ice Barrier", "Mana Shield",
    "Fire Ward", "Frost Ward", "Shadow Ward", "Anti-Magic Shell", "Anti-Magic Zone", "Sacrifice",
    "Savage Defense", "Protection of Ancient Kings", "Spirit Shell", "Shield of the Avatar" }) do
    M.ABSORBS[name] = true
end
M.ABSORB_IDS = {}

local function Counted(event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags, a1, a2, a3, a4, a5, a6)
    local ownerGUID, ownerName, pet = Owner(srcGUID, srcName, srcFlags)
    if not ownerGUID then
        return
    end
    if event == "SPELL_RESURRECT" then
        if not M.current then
            return
        end
        -- Rezzes mostly come after the fight: they go to the current (or last) fight.
        M.current.count = M.current.count + 1
        AddCount(M.current, ownerGUID, ownerName, "ress", "ressSpells", pet, a1, a2, a3, "ressTargets", dstName)
        AddCount(M.overall, ownerGUID, ownerName, "ress", "ressSpells", pet, a1, a2, a3, "ressTargets", dstName)
        M.Touch()
        return
    end
    if not M.Live() then
        return
    end
    if event == "SPELL_INTERRUPT" then
        Both(AddCount, ownerGUID, ownerName, "interrupts", "intSpells", pet, a1, a2, a3, "intWhat", a5)
    elseif event == "SPELL_DISPEL" or event == "SPELL_STOLEN" then
        Both(AddCount, ownerGUID, ownerName, "dispels", "dispelSpells", pet, a1, a2, a3, "dispelWhat", a5)
    elseif event == "PARTY_KILL" then
        if not GroupPlayer(dstFlags) then
            Both(AddCount, ownerGUID, ownerName, "frags", "fragList", pet, dstName or "?", dstName, 1, nil, nil,
                SKULL)
        end
    elseif event == "SPELL_CAST_SUCCESS" then
        if M.COOLDOWNS[a2 or ""] or M.COOLDOWN_IDS[a1 or 0] then
            Both(AddCount, ownerGUID, ownerName, "cooldowns", "cdSpells", pet, a1, a2, a3, "cdTargets",
                dstName or ownerName)
        end
    end
end

-- Auras: absorb shields, buff and debuff uptime, CC breaks ---------------------------------------------------------

-- Uptime state: { on, since, id, name, school } per aura on a group player (buffs), and per aura a group member
-- keeps on enemies ({ count, since, targets }: up while on at least one). FoldAuras moves the time since `since`
-- (inside the live fight) into the fight's and Overall's entries.
local function FoldOne(state, guid, name, field, list, now)
    if not M.Live() then
        state.since = now
        return
    end
    local from = math.max(state.since or now, M.current.start)
    if now > from then
        local dt = now - from
        for i = 1, 2 do
            local segment = i == 1 and M.current or M.overall
            local actor = Actor(segment, guid, name)
            local entry = Ability(actor, list, "", state.id, state.name, state.school)
            entry.total = entry.total + dt
            Add(actor, field, dt)
        end
    end
    state.since = now
end

function FoldAuras(now)
    now = now or GetTime()
    for guid, list in pairs(buffs) do
        for _, state in pairs(list) do
            if type(state) == "table" and state.on then
                FoldOne(state, guid, list.owner, "buffUp", "buffList", now)
            end
        end
    end
    for guid, list in pairs(debuffs) do
        for _, state in pairs(list) do
            if type(state) == "table" and state.count > 0 then
                FoldOne(state, guid, list.owner, "debuffUp", "debuffList", now)
            end
        end
    end
end
M.FoldAuras = FoldAuras

function ClearDebuffs()
    for _, list in pairs(debuffs) do
        for _, state in pairs(list) do
            if type(state) == "table" then
                state.count = 0
                for target in pairs(state.targets) do
                    state.targets[target] = nil
                end
            end
        end
    end
end

local function AuraState(store, guid, owner, id, name, school)
    local list = store[guid]
    if not list then
        list = { owner = owner }
        store[guid] = list
    end
    list.owner = owner or list.owner
    local state = list[id]
    if not state then
        state = { id = id, name = name, school = school, count = 0, targets = {} }
        list[id] = state
    end
    return state
end

-- An aura going up during the fight: one more application on its entry, in the fight and Overall. (Auras alone do
-- not make a fight worth keeping.)
local function AddApplication(guid, owner, list, id, name, school)
    for i = 1, 2 do
        local entry = Ability(Actor(i == 1 and M.current or M.overall, guid, owner), list, "", id, name, school)
        entry.hits = entry.hits + 1
    end
    M.Touch()
end

local function BuffOn(guid, owner, id, name, school)
    local state = AuraState(buffs, guid, owner, id, name, school)
    if not state.on then
        state.on, state.since = true, GetTime()
        if M.Live() then
            AddApplication(guid, owner, "buffList", id, name, school)
        end
    end
end

local function BuffOff(guid, id)
    local state = buffs[guid] and buffs[guid][id]
    if state and state.on then
        FoldOne(state, guid, buffs[guid].owner, "buffUp", "buffList", GetTime())
        state.on = false
    end
end

local function DebuffOn(casterGUID, owner, target, id, name, school)
    local state = AuraState(debuffs, casterGUID, owner, id, name, school)
    if not state.targets[target] then
        if state.count == 0 then
            state.since = GetTime()
        end
        state.targets[target] = true
        state.count = state.count + 1
        if M.Live() then
            AddApplication(casterGUID, owner, "debuffList", id, name, school)
        end
    end
end

local function DebuffOff(casterGUID, target, id)
    local state = debuffs[casterGUID] and debuffs[casterGUID][id]
    if state and state.targets[target] then
        state.targets[target] = nil
        state.count = state.count - 1
        if state.count == 0 then
            FoldOne(state, casterGUID, debuffs[casterGUID].owner, "debuffUp", "debuffList", GetTime())
        end
    end
end

-- At a fight's start, the buffs the group already has (cast before the fight, out of combat log range), and none
-- of those they no longer have (a removal missed out of range).
local present = {}
function SeedAuras()
    if not UnitBuff then
        return
    end
    for guid, unit in pairs(unitOf) do
        for id in pairs(present) do
            present[id] = nil
        end
        for i = 1, 40 do
            local name, _, _, _, _, _, _, _, _, _, id = UnitBuff(unit, i)
            if not name then
                break
            end
            present[id or name] = true
            BuffOn(guid, UnitName(unit), id or name, name, nil)
        end
        for id, state in pairs(buffs[guid] or present) do
            if type(state) == "table" and state.on and not present[id] then
                state.on = false
            end
        end
    end
end

local function Aura(event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags, a1, a2, a3, a4, a5, a6, a7)
    local id, name, school, auraType = a1, a2, a3, a4
    if event == "SPELL_AURA_BROKEN_SPELL" then
        auraType = a7
    end
    local ownerGUID, ownerName = Owner(srcGUID, srcName, srcFlags)
    local on = event == "SPELL_AURA_APPLIED" or event == "SPELL_AURA_REFRESH"
    if event == "SPELL_AURA_BROKEN" or event == "SPELL_AURA_BROKEN_SPELL" then
        if ownerGUID and band(dstFlags, GROUP) == 0 and M.Live() then
            local breaker = event == "SPELL_AURA_BROKEN_SPELL" and a5 or "Melee"
            Both(AddCount, ownerGUID, ownerName, "ccBreaks", "ccSpells", breaker, id, name, school, "ccTargets",
                dstName)
        end
    end
    if auraType == "BUFF" and ownerGUID and (M.ABSORBS[name or ""] or M.ABSORB_IDS[id or 0]) then
        local shield = shields[dstGUID]
        if on then
            if not shield then
                shield = {}
                shields[dstGUID] = shield
            end
            shield.guid, shield.name, shield.id, shield.spell, shield.school = ownerGUID, ownerName, id, name, school
        elseif shield and shield.id == id and shield.guid == ownerGUID then
            shield.guid = nil
        end
    end
    if auraType == "BUFF" and GroupPlayer(dstFlags) then
        if on then
            BuffOn(dstGUID, dstName, id, name, school)
        else
            BuffOff(dstGUID, id)
        end
    elseif auraType == "DEBUFF" and ownerGUID and band(dstFlags, GROUP) == 0 then
        if on then
            DebuffOn(ownerGUID, ownerName, dstGUID, id, name, school)
        else
            DebuffOff(ownerGUID, dstGUID, id)
        end
    end
end

-- Deaths --------------------------------------------------------------------------------------------------------------

-- A death: when, the killing blow, and the last events (oldest first) as entries the breakdown lists.
local function DeathRecord(guid, name, now)
    local ring = rings[guid]
    local death = { name = name, at = now, time = now - M.current.start, events = {} }
    if ring then
        for i = ring.n - 1, 0, -1 do
            local slot = ring[(ring.pos - i - 1) % RECAP + 1]
            local amount = slot.amount or 0
            local icon
            if type(slot.id) == "number" and slot.id > 0 and GetSpellInfo then
                icon = select(3, GetSpellInfo(slot.id))
            end
            local label = (slot.name or "?") .. (slot.source and (" (" .. slot.source .. ")") or "")
            death.events[#death.events + 1] = { id = slot.id, name = slot.name, school = slot.school, label = label,
                total = math.abs(amount), amount = amount, heal = amount > 0, hp = slot.hp, ago = now - slot.time,
                critical = slot.critical, icon = icon or (slot.id == 0 and "Interface\\Icons\\INV_Sword_04" or nil),
                from = slot.source or "", hits = 1, crits = 0, max = 0, overheal = 0, ticks = 0 }
            if amount < 0 then
                death.killer = label
            end
        end
        ring.n = 0
    end
    return death
end

local function AddDeath(segment, guid, name, death)
    local actor = Actor(segment, guid, name)
    Add(actor, "deaths", 1)
    local list = Sub(actor, "deathList")
    list[#list + 1] = death
    actor.firstDeath = actor.firstDeath or death.time
end

local function Died(_, _, _, _, dstGUID, dstName, dstFlags)
    if GroupPlayer(dstFlags) then
        if M.Live() then
            Both(AddDeath, dstGUID, dstName, DeathRecord(dstGUID, dstName, GetTime()))
        end
        local list = buffs[dstGUID]
        if list then
            for id, state in pairs(list) do
                if type(state) == "table" and state.on then
                    BuffOff(dstGUID, id)
                end
            end
        end
    elseif dstGUID then
        for casterGUID, list in pairs(debuffs) do
            for id, state in pairs(list) do
                if type(state) == "table" and state.targets[dstGUID] then
                    DebuffOff(casterGUID, dstGUID, id)
                end
            end
        end
    end
end

-- The combat log ------------------------------------------------------------------------------------------------------

local function Summon(_, srcGUID, srcName, srcFlags, dstGUID)
    if not srcGUID or not dstGUID then
        return
    end
    local owner = owners[srcGUID]
    if owner then
        owners[dstGUID] = owner                         -- a pet's or totem's own summon
    elseif GroupPlayer(srcFlags) then
        owners[dstGUID] = srcGUID
        ownerNames[srcGUID] = srcName
    end
end

local HANDLERS = {
    SPELL_HEAL = Heal, SPELL_PERIODIC_HEAL = Heal,
    SPELL_ENERGIZE = Energize, SPELL_PERIODIC_ENERGIZE = Energize,
    SPELL_INTERRUPT = Counted, SPELL_DISPEL = Counted, SPELL_STOLEN = Counted, SPELL_RESURRECT = Counted,
    PARTY_KILL = Counted, SPELL_CAST_SUCCESS = Counted,
    SPELL_AURA_APPLIED = Aura, SPELL_AURA_REFRESH = Aura, SPELL_AURA_REMOVED = Aura, SPELL_AURA_BROKEN = Aura,
    SPELL_AURA_BROKEN_SPELL = Aura,
    UNIT_DIED = Died, SPELL_SUMMON = Summon,
}
for event in pairs(DAMAGE) do
    HANDLERS[event] = Damage
end

function M.CombatLog(_, event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags,
        a1, a2, a3, a4, a5, a6, a7, a8, a9, a10)
    local handler = HANDLERS[event]
    if handler then
        handler(event, srcGUID, srcName, srcFlags or 0, dstGUID, dstName, dstFlags or 0,
            a1, a2, a3, a4, a5, a6, a7, a8, a9, a10)
    end
end

-- The group ---------------------------------------------------------------------------------------------------------

local function GroupUnits()
    local raid = GetNumRaidMembers and GetNumRaidMembers() or 0
    if raid > 0 then
        return "raid", raid
    end
    return "party", GetNumPartyMembers and GetNumPartyMembers() or 0
end

local function Remember(unit, petUnit)
    local guid = UnitGUID(unit)
    if not guid then
        return
    end
    ownerNames[guid] = UnitName(unit)
    unitOf[guid] = unit
    local pet = UnitGUID(petUnit)
    if pet then
        owners[pet] = guid
    end
end

-- Who is who: the player's GUID, each group member's unit, and each group pet's owner.
function M.ScanGroup()
    playerGUID, playerName = UnitGUID("player"), UnitName("player")
    for guid in pairs(unitOf) do
        unitOf[guid] = nil
    end
    Remember("player", "pet")
    local prefix, count = GroupUnits()
    for i = 1, count do
        Remember(prefix .. i, prefix .. "pet" .. i)
    end
end

-- A group member's unit id (for portraits), or nil.
function M.UnitOf(guid)
    return unitOf[guid]
end

function M.GroupInCombat()
    if UnitAffectingCombat("player") or UnitAffectingCombat("pet") then
        return true
    end
    local prefix, count = GroupUnits()
    for i = 1, count do
        if UnitAffectingCombat(prefix .. i) or UnitAffectingCombat(prefix .. "pet" .. i) then
            return true
        end
    end
    return false
end

-- Events --------------------------------------------------------------------------------------------------------------

local events = CreateFrame("Frame")
M.events = events
events:RegisterEvent("COMBAT_LOG_EVENT_UNFILTERED")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("PARTY_MEMBERS_CHANGED")
events:RegisterEvent("RAID_ROSTER_UPDATE")
events:RegisterEvent("UNIT_PET")
events:RegisterEvent("PLAYER_REGEN_DISABLED")
events:RegisterEvent("PLAYER_REGEN_ENABLED")
events:SetScript("OnEvent", function(_, event, ...)
    if event == "COMBAT_LOG_EVENT_UNFILTERED" then
        M.CombatLog(...)
    elseif event == "PLAYER_REGEN_DISABLED" then
        Begin()
        if M.OnCombat then
            M.OnCombat(true)
        end
    elseif event == "PLAYER_REGEN_ENABLED" then
        if M.OnCombat then
            M.OnCombat(false)
        end
    else
        M.ScanGroup()
        if event == "PLAYER_ENTERING_WORLD" and M.OnZone then
            M.OnZone()
        end
    end
end)

local poll = 0
events:SetScript("OnUpdate", function(_, elapsed)
    if not M.Live() then
        return
    end
    poll = poll + elapsed
    if poll < POLL then
        return
    end
    poll = 0
    if GetTime() - M.current.last >= FIGHT_GRACE and not M.GroupInCombat() then
        M.EndFight()
    end
end)
