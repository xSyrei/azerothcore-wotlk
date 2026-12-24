-- Emberforge Meter: the numbers. Reads the combat log and adds up, per fight, what you and your group do: damage
-- done, healing done (overhealing kept apart) and damage taken, per ability. Pets, guardians and totems count for
-- their owner (from the summon in the combat log, and the pet units of the group). Window.lua draws it.
--
-- Fights: one starts when you or someone in your group deals or takes hostile damage (or you enter combat), and ends
-- once nobody in the group is in combat (UnitAffectingCombat, polled). Each is named after the enemy that took the
-- most damage. The meter keeps the current fight, the last 10 and Overall (everything since the last reset).
--
-- Every Hero is the same hidden class, so there are no class colours: your own bar is ember gold, everyone else's a
-- colour picked from their name, and abilities are coloured by their school.
--
-- 3.3.5a combat log: (timestamp, event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags, ...), no hideCaster
-- and no raid flags. SPELL_* events add spellId, spellName, spellSchool before the rest.
local M = {}
EmberforgeMeter = M

local MAX_HISTORY = 10
local FIGHT_GRACE = 2       -- sec after the last hostile hit before an out-of-combat group ends the fight
local POLL = 0.5            -- sec between combat checks while a fight is on
local IDLE_GAP = 3.5        -- a longer pause between someone's hits does not count as their active time

-- Combat log unit flags (3.3.5a COMBATLOG_OBJECT_*).
local MINE, GROUP = 0x1, 0x7                -- affiliation mine; mine, party or raid
local TYPE_PLAYER, TYPE_PETS = 0x400, 0x3000 -- player; pet or guardian (totems are guardians)
local band = bit.band

M.MODES = {
    { name = "Damage Done", field = "damage", spells = "spells", act = "dAct" },
    { name = "DPS", field = "damage", spells = "spells", act = "dAct", perSecond = true },
    { name = "Healing Done", field = "healing", spells = "heals", act = "hAct" },
    { name = "Damage Taken", field = "taken", spells = "takenFrom" },
}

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

-- Your bar, and a fixed palette everyone else's name picks from (readable under white text).
M.SELF_COLOR = { 0.96, 0.62, 0.16 }
M.PALETTE = {
    { 0.26, 0.62, 0.86 }, { 0.30, 0.72, 0.52 }, { 0.62, 0.44, 0.86 }, { 0.84, 0.36, 0.44 },
    { 0.52, 0.72, 0.28 }, { 0.20, 0.66, 0.68 }, { 0.80, 0.48, 0.70 }, { 0.44, 0.54, 0.88 },
    { 0.74, 0.62, 0.34 }, { 0.36, 0.60, 0.40 }, { 0.86, 0.50, 0.32 }, { 0.50, 0.66, 0.78 },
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

-- 950, 1.5K, 12.3K, 1.31M, 2.05B.
function M.Abbrev(value)
    value = value or 0
    local size = math.abs(value)
    if size >= 1e9 then
        return string.format("%.2fB", value / 1e9)
    elseif size >= 1e6 then
        return string.format("%.2fM", value / 1e6)
    elseif size >= 1e3 then
        return string.format("%.1fK", value / 1e3)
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

-- Segments --------------------------------------------------------------------------------------------------------

local function NewSegment(name)
    return { name = name, start = GetTime(), last = GetTime(), actors = {}, enemies = {},
        total = { damage = 0, healing = 0, taken = 0 } }
end

M.history = {}              -- finished fights, newest first
M.current = nil             -- the fight going on, or the last one
M.overall = NewSegment("Overall")
M.overall.overall, M.overall.time = true, 0
M.dirty = true

local playerGUID, playerName
local owners, ownerNames = {}, {}           -- pet GUID -> owner GUID; owner GUID -> name

function M.Live()
    return M.current ~= nil and M.current.live == true
end

-- 0: the current (or last) fight; -1: Overall; 1..10: the fights before, newest first.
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
        return "Current fight"
    end
    return segment and segment.name or "Fight"
end

local function Begin()
    if not M.Live() then
        M.current = NewSegment("Fight")
        M.current.live = true
        M.dirty = true
    end
    M.current.last = GetTime()
end
M.Begin = Begin

function M.EndFight()
    local fight = M.current
    if not fight or not fight.live then
        return
    end
    fight.live = false
    fight.finish = math.max(fight.last, fight.start)
    M.overall.time = M.overall.time + (fight.finish - fight.start)
    local total = fight.total
    if total.damage + total.healing + total.taken == 0 then
        M.current = nil                     -- nothing happened: not kept
        M.dirty = true
        return
    end
    local best, most = nil, 0
    for name, damage in pairs(fight.enemies) do
        if damage > most then
            best, most = name, damage
        end
    end
    fight.name = best or "Fight"
    table.insert(M.history, 1, fight)
    while #M.history > MAX_HISTORY do
        table.remove(M.history)
    end
    M.dirty = true
end

function M.Reset()
    M.history = {}
    M.current = nil
    M.overall = NewSegment("Overall")
    M.overall.overall, M.overall.time = true, 0
    owners, ownerNames = {}, {}
    M.ScanGroup()
    M.dirty = true
end

-- Actors and abilities ----------------------------------------------------------------------------------------------

local function Actor(segment, guid, name)
    local actor = segment.actors[guid]
    if not actor then
        actor = { guid = guid, name = name, mine = guid == playerGUID, damage = 0, healing = 0, overheal = 0,
            taken = 0, dAct = 0, hAct = 0, spells = {}, heals = {}, takenFrom = {} }
        segment.actors[guid] = actor
    end
    return actor
end

-- An ability's tally, under `from`: "" for the actor's own, a pet's name, or (damage taken) who hit them.
local function Ability(list, from, id, name, school)
    local group = list[from]
    if not group then
        group = {}
        list[from] = group
    end
    local entry = group[id]
    if not entry then
        local icon
        if type(id) == "number" and id > 0 and GetSpellInfo then
            icon = select(3, GetSpellInfo(id))
        end
        entry = { id = id, name = name, school = school, from = from, icon = icon, total = 0, hits = 0, crits = 0,
            max = 0, overheal = 0, label = from ~= "" and (name .. " (" .. from .. ")") or name }
        group[id] = entry
    end
    return entry
end

local function Hit(entry, amount, critical)
    entry.total = entry.total + amount
    entry.hits = entry.hits + 1
    if critical then
        entry.crits = entry.crits + 1
    end
    if not entry.min or amount < entry.min then
        entry.min = amount
    end
    if amount > entry.max then
        entry.max = amount
    end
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
        actor[field] = actor[field] + (now - last)
    end
    actor[lastField] = now
end

-- Who a source counts for: a group player themselves, a pet its owner (with the pet's name).
local function Owner(guid, name, flags)
    if band(flags, GROUP) == 0 then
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

local function AddDamage(segment, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical, missType,
        now)
    local actor = Actor(segment, ownerGUID, ownerName)
    local entry = Ability(actor.spells, pet or "", id, name, school)
    Active(actor, "dAct", now)
    if missType then
        Miss(entry, missType)
        return
    end
    Hit(entry, amount, critical)
    actor.damage = actor.damage + amount
    segment.total.damage = segment.total.damage + amount
    if not segment.overall then
        local enemy = dstName or "Unknown"
        segment.enemies[enemy] = (segment.enemies[enemy] or 0) + amount
    end
end

local function AddTaken(segment, dstGUID, dstName, srcName, id, name, school, amount, critical, missType)
    local actor = Actor(segment, dstGUID, dstName)
    local entry = Ability(actor.takenFrom, srcName or "Unknown", id, name, school)
    if missType then
        Miss(entry, missType)
        return
    end
    Hit(entry, amount, critical)
    actor.taken = actor.taken + amount
    segment.total.taken = segment.total.taken + amount
end

local function AddHeal(segment, ownerGUID, ownerName, pet, id, name, school, amount, overheal, critical, now)
    local actor = Actor(segment, ownerGUID, ownerName)
    local entry = Ability(actor.heals, pet or "", id, name, school)
    local effective = math.max(0, amount - overheal)
    Active(actor, "hAct", now)
    Hit(entry, effective, critical)
    entry.overheal = entry.overheal + overheal
    actor.healing = actor.healing + effective
    actor.overheal = actor.overheal + overheal
    segment.total.healing = segment.total.healing + effective
end

-- The combat log ------------------------------------------------------------------------------------------------------

-- How each event's arguments are laid out after the 8 common ones.
local SWING, SPELL, SWING_MISS, SPELL_MISS, HEAL, ENVIRONMENT = 1, 2, 3, 4, 5, 6
local KINDS = {
    SWING_DAMAGE = SWING,
    RANGE_DAMAGE = SPELL, SPELL_DAMAGE = SPELL, SPELL_PERIODIC_DAMAGE = SPELL, SPELL_BUILDING_DAMAGE = SPELL,
    DAMAGE_SHIELD = SPELL, DAMAGE_SPLIT = SPELL,
    SWING_MISSED = SWING_MISS,
    RANGE_MISSED = SPELL_MISS, SPELL_MISSED = SPELL_MISS, SPELL_PERIODIC_MISSED = SPELL_MISS,
    DAMAGE_SHIELD_MISSED = SPELL_MISS,
    SPELL_HEAL = HEAL, SPELL_PERIODIC_HEAL = HEAL,
    ENVIRONMENTAL_DAMAGE = ENVIRONMENT,
}
local ENVIRONMENT_NAMES = { FALLING = "Falling", DROWNING = "Drowning", FATIGUE = "Fatigue", FIRE = "Fire",
    LAVA = "Lava", SLIME = "Slime" }

function M.CombatLog(_, event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags,
        a1, a2, a3, a4, a5, a6, a7, a8, a9, a10)
    local kind = KINDS[event]
    if not kind then
        if event == "SPELL_SUMMON" and srcGUID and dstGUID then
            local owner = owners[srcGUID]
            if owner then
                owners[dstGUID] = owner                         -- a pet's or totem's own summon
            elseif band(srcFlags or 0, GROUP) ~= 0 and band(srcFlags, TYPE_PLAYER) ~= 0 then
                owners[dstGUID] = srcGUID
                ownerNames[srcGUID] = srcName
            end
        end
        return
    end
    srcFlags, dstFlags = srcFlags or 0, dstFlags or 0

    local id, name, school, amount, overheal, critical, missType
    if kind == SWING then
        id, name, school, amount, critical = 0, "Melee", 1, a1, a7
    elseif kind == SPELL then
        id, name, school, amount, critical = a1, a2, a3, a4, a10
    elseif kind == SWING_MISS then
        id, name, school, missType = 0, "Melee", 1, a1
    elseif kind == SPELL_MISS then
        id, name, school, missType = a1, a2, a3, a4
    elseif kind == HEAL then
        id, name, school, amount, overheal, critical = a1, a2, a3, a4, a5, a7
    else
        id, name, school, amount = a1 or "?", ENVIRONMENT_NAMES[a1] or "Environment", 1, a2
        srcName = "Environment"
    end
    amount = amount or 0

    if kind == HEAL then
        if not M.Live() then
            return                                              -- healing counts in fights only
        end
        local ownerGUID, ownerName, pet = Owner(srcGUID, srcName, srcFlags)
        if ownerGUID then
            local now = GetTime()
            AddHeal(M.current, ownerGUID, ownerName, pet, id, name, school, amount, overheal or 0, critical, now)
            AddHeal(M.overall, ownerGUID, ownerName, pet, id, name, school, amount, overheal or 0, critical, now)
            M.dirty = true
        end
        return
    end

    local ownerGUID, ownerName, pet
    if band(dstFlags, GROUP) == 0 and kind ~= ENVIRONMENT then
        ownerGUID, ownerName, pet = Owner(srcGUID, srcName, srcFlags)
    end
    local taken = band(dstFlags, GROUP) ~= 0 and band(dstFlags, TYPE_PLAYER) ~= 0
    if not ownerGUID and not taken then
        return
    end
    if ownerGUID or (kind ~= ENVIRONMENT and band(srcFlags, GROUP) == 0) then
        Begin()                                                 -- hostile damage starts (or keeps) a fight
    elseif not M.Live() then
        return
    end
    local now = GetTime()
    if ownerGUID then
        AddDamage(M.current, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical, missType, now)
        AddDamage(M.overall, ownerGUID, ownerName, pet, dstName, id, name, school, amount, critical, missType, now)
    end
    if taken then
        AddTaken(M.current, dstGUID, dstName, srcName, id, name, school, amount, critical, missType)
        AddTaken(M.overall, dstGUID, dstName, srcName, id, name, school, amount, critical, missType)
    end
    M.dirty = true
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
    local pet = UnitGUID(petUnit)
    if pet then
        owners[pet] = guid
    end
end

-- Who is who: the player's GUID, and each group pet's owner.
function M.ScanGroup()
    playerGUID, playerName = UnitGUID("player"), UnitName("player")
    Remember("player", "pet")
    local prefix, count = GroupUnits()
    for i = 1, count do
        Remember(prefix .. i, prefix .. "pet" .. i)
    end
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

-- Ranking -------------------------------------------------------------------------------------------------------------

local function ByValue(a, b)
    if a.sortValue ~= b.sortValue then
        return a.sortValue > b.sortValue
    end
    return a.name < b.name
end

-- Per second: by the actor's active time (damage, healing), or the fight's (damage taken). At least 1 sec.
function M.PerSecond(segment, actor, mode, value)
    local time = mode.act and actor[mode.act] or M.Duration(segment)
    return (value or actor[mode.field]) / math.max(time or 0, 1)
end

-- Fills `out` (kept and reused) with the segment's actors with something in this mode, best first. Returns the sum.
function M.Rank(segment, mode, out)
    for i = #out, 1, -1 do
        out[i] = nil
    end
    if not segment then
        return 0
    end
    local sum, field = 0, mode.field
    for _, actor in pairs(segment.actors) do
        local value = actor[field]
        if value > 0 then
            sum = sum + value
            actor.sortValue = mode.perSecond and M.PerSecond(segment, actor, mode, value) or value
            out[#out + 1] = actor
        end
    end
    table.sort(out, ByValue)
    return sum
end

local function ByTotal(a, b)
    if a.total ~= b.total then
        return a.total > b.total
    end
    return a.label < b.label
end

-- Fills `out` with an actor's abilities in this mode (theirs and their pets', or what hit them), biggest first.
function M.Abilities(actor, mode, out)
    for i = #out, 1, -1 do
        out[i] = nil
    end
    if not actor then
        return out
    end
    for _, group in pairs(actor[mode.spells]) do
        for _, entry in pairs(group) do
            if entry.total > 0 or entry.missed then
                out[#out + 1] = entry
            end
        end
    end
    table.sort(out, ByTotal)
    return out
end

-- The biggest ability, for the row's icon.
function M.TopAbility(actor, mode)
    local best
    for _, group in pairs(actor[mode.spells]) do
        for _, entry in pairs(group) do
            if not best or entry.total > best.total then
                best = entry
            end
        end
    end
    return best
end

-- "1.31M", "(5.2K, 34.1%)"; per second first in a per-second mode.
function M.ValueParts(segment, actor, mode, sum)
    local value = actor[mode.field]
    local perSecond = M.Abbrev(M.PerSecond(segment, actor, mode, value))
    local percent = string.format("%.1f%%", sum > 0 and value / sum * 100 or 0)
    if mode.perSecond then
        return perSecond, "(" .. M.Abbrev(value) .. ", " .. percent .. ")"
    end
    return M.Abbrev(value), "(" .. perSecond .. ", " .. percent .. ")"
end

-- "1.31M (5.2K, 34.1%)".
function M.ValueText(segment, actor, mode, sum)
    local main, extra = M.ValueParts(segment, actor, mode, sum)
    return main .. " " .. extra
end

-- The report: a heading and the top `count` as short lines.
function M.ReportLines(index, modeIndex, count)
    local mode = M.MODES[modeIndex] or M.MODES[1]
    local segment = M.Segment(index)
    local ranked = {}
    local sum = M.Rank(segment, mode, ranked)
    local lines = {}
    if not segment or #ranked == 0 then
        return lines
    end
    local label = index == -1 and "Overall" or segment.name
    lines[1] = "Emberforge Meter: " .. mode.name .. ", " .. label .. " (" .. M.Clock(M.Duration(segment)) .. ")"
    for rank = 1, math.min(count or 10, #ranked) do
        local actor = ranked[rank]
        lines[#lines + 1] = rank .. ". " .. actor.name .. " " .. M.ValueText(segment, actor, mode, sum)
    end
    return lines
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
events:SetScript("OnEvent", function(_, event, ...)
    if event == "COMBAT_LOG_EVENT_UNFILTERED" then
        M.CombatLog(...)
    elseif event == "PLAYER_REGEN_DISABLED" then
        Begin()
    else
        M.ScanGroup()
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
