-- Emberforge Meter: the modes. What each mode ranks (the group, the enemies or the spells that hit the group), how a
-- row reads, what its breakdown lists (abilities, events or targets) and the detail of one ability. The windows only
-- draw what these return.
--
-- A mode: key (saved), name, icon, pool ("actors": the group; "foes": enemies by name; "spells" and "zones": what
-- hit the group, by spell), field (the number ranked), list (its abilities, item[list][from][id]), entry (the
-- ability field shown; total at first), targets (name -> amount) and targetsLabel, act (active time field) and
-- perSecond, unit ("amount", "count", "uptime" or "deaths").
local M = EmberforgeMeter

local ICONS = "Interface\\Icons\\"

local function Mode(key, name, icon, spec)
    spec.key, spec.name, spec.icon = key, name, ICONS .. icon
    spec.pool = spec.pool or "actors"
    spec.unit = spec.unit or "amount"
    spec.targetsLabel = spec.targetsLabel or "Targets"
    return spec
end

M.CATEGORIES = {
    { key = "damage", name = "Damage", icon = ICONS .. "Spell_Fire_FlameBolt", modes = {
        Mode("damage", "Damage Done", "Spell_Fire_FlameBolt",
            { field = "damage", list = "spells", act = "dAct", targets = "dTargets" }),
        Mode("dps", "DPS", "Ability_DualWield",
            { field = "damage", list = "spells", act = "dAct", targets = "dTargets", perSecond = true }),
        Mode("taken", "Damage Taken", "Ability_Warrior_DefensiveStance",
            { field = "taken", list = "takenFrom", targets = "tSources", targetsLabel = "Damage from" }),
        Mode("friendly", "Friendly Fire", "Spell_Shadow_ShadowWordPain",
            { field = "friendly", list = "ffSpells", targets = "ffTargets", targetsLabel = "Group members hit" }),
        Mode("frags", "Frags", "INV_Misc_Bone_HumanSkull_01",
            { field = "frags", list = "fragList", unit = "count" }),
        Mode("enemies", "Enemy Damage Taken", "Ability_Hunter_SniperShot",
            { pool = "foes", field = "taken", list = "takenFrom", targets = "from", targetsLabel = "Damage from" }),
        Mode("zones", "Auras & Void Zones", "Spell_Shadow_AntiShadow",
            { pool = "zones", field = "taken", list = "bySource", targets = "hit", targetsLabel = "Players hit" }),
        Mode("spellsTaken", "Damage Taken By Spell", "Spell_Fire_SelfDestruct",
            { pool = "spells", field = "taken", list = "bySource", targets = "hit", targetsLabel = "Players hit" }),
    } },
    { key = "heal", name = "Heal", icon = ICONS .. "Spell_Holy_FlashHeal", modes = {
        Mode("healing", "Healing Done", "Spell_Holy_FlashHeal",
            { field = "healing", list = "heals", act = "hAct", targets = "hTargets", targetsLabel = "Healed" }),
        Mode("hps", "HPS", "Spell_Holy_Renew", { field = "healing", list = "heals", act = "hAct",
            targets = "hTargets", targetsLabel = "Healed", perSecond = true }),
        Mode("overheal", "Overhealing", "Spell_Holy_GreaterHeal", { field = "overheal", list = "heals",
            entry = "overheal", targets = "ohTargets", targetsLabel = "Overhealed" }),
        Mode("healTaken", "Healing Taken", "Spell_Nature_HealingTouch",
            { field = "healTaken", list = "htSpells", targets = "htSources", targetsLabel = "Healed by" }),
        Mode("enemyHeal", "Enemy Healing Done", "Spell_Shadow_LifeDrain02",
            { pool = "foes", field = "healing", list = "heals", targets = "hTargets", targetsLabel = "Healed" }),
        Mode("prevented", "Damage Prevented", "Spell_Holy_PowerWordShield",
            { field = "prevented", list = "prevSpells", targets = "prevTargets", targetsLabel = "Shielded" }),
        Mode("healAbsorbed", "Heal Absorbed", "Spell_Shadow_AntiMagicShell",
            { field = "healAbsorbed", list = "haSpells", targets = "haTargets", targetsLabel = "Healed" }),
    } },
    { key = "resources", name = "Resources", icon = ICONS .. "INV_Elemental_Mote_Mana", modes = {
        Mode("mana", "Mana Restored", "INV_Elemental_Mote_Mana",
            { field = "mana", list = "manaSpells", targets = "manaFrom", targetsLabel = "From" }),
        Mode("rage", "Rage Generated", "Ability_Racial_BloodRage",
            { field = "rage", list = "rageSpells", targets = "rageFrom", targetsLabel = "From" }),
        Mode("energy", "Energy Generated", "Ability_Rogue_Sprint",
            { field = "energy", list = "energySpells", targets = "energyFrom", targetsLabel = "From" }),
        Mode("runic", "Runic Power Generated", "Spell_DeathKnight_FrostPresence",
            { field = "runic", list = "runicSpells", targets = "runicFrom", targetsLabel = "From" }),
    } },
    { key = "misc", name = "Miscellaneous", icon = ICONS .. "INV_Misc_Gear_01", modes = {
        Mode("ccBreaks", "CC Breaks", "Spell_Nature_Polymorph", { field = "ccBreaks", list = "ccSpells",
            targets = "ccTargets", unit = "count" }),
        Mode("ress", "Ress", "Spell_Holy_Resurrection", { field = "ress", list = "ressSpells",
            targets = "ressTargets", targetsLabel = "Raised", unit = "count" }),
        Mode("interrupts", "Interrupts", "Ability_Kick", { field = "interrupts", list = "intSpells",
            targets = "intWhat", targetsLabel = "Interrupted", unit = "count" }),
        Mode("dispels", "Dispels", "Spell_Holy_DispelMagic", { field = "dispels", list = "dispelSpells",
            targets = "dispelWhat", targetsLabel = "Removed", unit = "count" }),
        Mode("deaths", "Deaths", "Spell_Shadow_DeathScream", { field = "deaths", unit = "deaths" }),
        Mode("cooldowns", "Cooldowns", "Ability_Warrior_ShieldWall", { field = "cooldowns", list = "cdSpells",
            targets = "cdTargets", targetsLabel = "Used on", unit = "count" }),
        Mode("buffs", "Buff Uptime", "Spell_Holy_WordFortitude",
            { field = "buffUp", list = "buffList", unit = "uptime" }),
        Mode("debuffs", "Debuff Uptime", "Spell_Shadow_CurseOfTounges",
            { field = "debuffUp", list = "debuffList", unit = "uptime" }),
    } },
}

M.MODES, M.MODE_BY_KEY = {}, {}
for _, category in ipairs(M.CATEGORIES) do
    for _, mode in ipairs(category.modes) do
        mode.category = category.key
        M.MODES[#M.MODES + 1] = mode
        M.MODE_BY_KEY[mode.key] = mode
    end
end

function M.Mode(key)
    return M.MODE_BY_KEY[key] or M.MODES[1]
end

-- Ranking -------------------------------------------------------------------------------------------------------------

local function ByValue(a, b)
    if a.sortValue ~= b.sortValue then
        return a.sortValue > b.sortValue
    end
    return a.name < b.name
end

-- Per second: by the Hero's active time (damage, healing) when the General page says so, else the fight's. At least
-- 1 sec.
function M.PerSecond(segment, item, mode, value)
    local time
    if mode.act and M.opts.timeMeasure ~= "fight" then
        time = item[mode.act]
    else
        time = M.Duration(segment)
    end
    return (value or item[mode.field] or 0) / math.max(time or 0, 1)
end

local function Clear(out)
    for i = #out, 1, -1 do
        out[i] = nil
    end
end

-- Fills `out` (kept and reused) with the segment's items with something in this mode, best first. Returns the sum.
function M.Rank(segment, mode, out)
    Clear(out)
    if not segment then
        return 0
    end
    if mode.unit == "uptime" and M.Live() then
        M.FoldAuras()
    end
    local sum, field = 0, mode.field
    for _, item in pairs(segment[mode.pool]) do
        local value = item[field] or 0
        if value > 0 then
            sum = sum + value
            if mode.perSecond then
                item.sortValue = M.PerSecond(segment, item, mode, value)
            elseif mode.unit == "deaths" then
                item.sortValue = value * 100000 - (item.firstDeath or 0)  -- the first to fall first
            else
                item.sortValue = value
            end
            out[#out + 1] = item
        end
    end
    table.sort(out, ByValue)
    return sum
end

local function EntryValue(entry, mode)
    return entry[mode.entry or "total"] or 0
end
M.EntryValue = EntryValue

local sortField = "total"
local function ByEntry(a, b)
    local x, y = a[sortField] or 0, b[sortField] or 0
    if x ~= y then
        return x > y
    end
    return a.label < b.label
end

-- Fills `out` with an item's abilities in this mode (theirs and their pets', or what hit them), biggest first; for
-- Deaths, the events before their last death, oldest first.
function M.Abilities(item, mode, out)
    Clear(out)
    if not item then
        return out
    end
    if mode.unit == "deaths" then
        local deaths = item.deathList
        local death = deaths and deaths[#deaths]
        if death then
            for i, event in ipairs(death.events) do
                out[i] = event
            end
        end
        return out
    end
    local list = mode.list and item[mode.list]
    if not list then
        return out
    end
    for _, group in pairs(list) do
        for _, entry in pairs(group) do
            if EntryValue(entry, mode) > 0 or entry.missed then
                out[#out + 1] = entry
            end
        end
    end
    sortField = mode.entry or "total"
    table.sort(out, ByEntry)
    return out
end

local DEATH_ICON = { icon = "Interface\\Icons\\Spell_Shadow_DeathScream" }

-- The biggest ability, for the row's icon.
function M.TopAbility(item, mode)
    if mode.pool == "spells" or mode.pool == "zones" then
        return item
    end
    if mode.unit == "deaths" then
        return DEATH_ICON
    end
    local best
    local list = mode.list and item[mode.list]
    for _, group in pairs(list or {}) do
        for _, entry in pairs(group) do
            if not best or EntryValue(entry, mode) > EntryValue(best, mode) then
                best = entry
            end
        end
    end
    return best
end

local function ByTotal(a, b)
    if a.total ~= b.total then
        return a.total > b.total
    end
    return a.name < b.name
end

-- Fills `out` with { name, total } pairs (reused tables) from item[mode.targets], biggest first. Returns the sum.
function M.Targets(item, mode, out, key)
    local n, sum = 0, 0
    local list = item and item[key or mode.targets]
    if list then
        for name, amount in pairs(list) do
            n = n + 1
            local pair = out[n] or {}
            out[n] = pair
            pair.name, pair.total = name, amount
            sum = sum + amount
        end
    end
    for i = #out, n + 1, -1 do
        out[i] = nil
    end
    table.sort(out, ByTotal)
    return sum
end

-- How many auras an item has an uptime for, and their average share of the fight.
local function Uptimes(segment, item, mode)
    local count, sum = 0, 0
    for _, group in pairs(item[mode.list] or {}) do
        for _, entry in pairs(group) do
            if entry.total > 0 then
                count, sum = count + 1, sum + entry.total
            end
        end
    end
    local duration = math.max(M.Duration(segment), 1)
    return count, count > 0 and math.min(100, sum / count / duration * 100) or 0
end

local PARTS, ORDER = {}, {}

-- A row's text: main and the bracket ("1.31M", "(5.2K, 34.1%)"). `show` (the Bars page) picks total, per second and
-- percent; per second leads in a per-second mode. The bracket is "" when nothing is left for it.
function M.ValueParts(segment, item, mode, sum, show)
    local value = item[mode.field] or 0
    local showTotal, showRate, showPercent = true, true, true
    if show then
        showTotal, showRate, showPercent = show.total ~= false, show.perSecond ~= false, show.percent ~= false
    end
    local percent = M.Percent(value, sum)
    if mode.unit == "deaths" then
        local deaths = item.deathList
        local last = deaths and deaths[#deaths]
        local main = value > 1 and (value .. " deaths") or M.Clock(last and last.time or 0)
        return main, last and last.killer and ("(" .. last.killer .. ")") or ""
    elseif mode.unit == "uptime" then
        local count, average = Uptimes(segment, item, mode)
        return count .. (count == 1 and " aura" or " auras"), string.format("(%.0f%% avg)", average)
    end
    local parts, order, n = PARTS, ORDER, 0
    local total = mode.unit == "count" and tostring(value) or M.Abbrev(value)
    local rate = mode.unit == "amount" and M.Abbrev(M.PerSecond(segment, item, mode, value)) or nil
    if mode.perSecond then
        order[1], order[2], order[3] = showRate and rate, showTotal and total, showPercent and percent
    else
        order[1], order[2], order[3] = showTotal and total, showRate and rate, showPercent and percent
    end
    for i = 1, 3 do
        if order[i] then
            n = n + 1
            parts[n] = order[i]
        end
    end
    if n == 0 then
        return mode.perSecond and rate or total, ""
    end
    if n == 1 then
        return parts[1], ""
    end
    return parts[1], "(" .. table.concat(parts, ", ", 2, n) .. ")"
end

-- "1.31M (5.2K, 34.1%)".
function M.ValueText(segment, item, mode, sum, show)
    local main, extra = M.ValueParts(segment, item, mode, sum, show)
    return extra ~= "" and (main .. " " .. extra) or main
end

-- An ability's value as a breakdown row shows it.
function M.EntryText(segment, item, mode, entry, total)
    local value = EntryValue(entry, mode)
    if mode.unit == "deaths" then
        return (entry.heal and "+" or "-") .. M.Abbrev(value), entry.hp and string.format("(%d%%)", entry.hp * 100)
            or ""
    elseif mode.unit == "uptime" then
        return M.Percent(value, M.Duration(segment)), "(" .. M.Clock(value) .. ")"
    elseif mode.unit == "count" then
        return tostring(value), "(" .. M.Percent(value, total) .. ")"
    end
    return M.Abbrev(value), "(" .. M.Percent(value, total) .. ")"
end

local MISS_NAMES = { { "MISS", "Misses" }, { "DODGE", "Dodges" }, { "PARRY", "Parries" }, { "BLOCK", "Blocks" },
    { "RESIST", "Resists" }, { "ABSORB", "Absorbed" }, { "IMMUNE", "Immune" }, { "DEFLECT", "Deflects" },
    { "EVADE", "Evades" }, { "REFLECT", "Reflects" } }
M.MISS_NAMES = MISS_NAMES

-- The detail panel of one ability: { header = "..." } and { label, value[, r, g, b] } lines into `out`.
function M.DetailLines(segment, item, mode, entry, out)
    Clear(out)
    if not entry then
        return out
    end
    local function Line(label, value, r, g, b)
        out[#out + 1] = { label = label, value = value, r = r, g = g, b = b }
    end
    local function Header(text)
        out[#out + 1] = { header = text }
    end
    local value = EntryValue(entry, mode)
    local whole = item and (item[mode.field] or 0) or 0
    if mode.unit == "deaths" then
        Header(entry.heal and "Heal" or "Hit")
        Line("Amount", (entry.heal and "+" or "-") .. M.Abbrev(value))
        Line("Before death", string.format("%.1f sec", entry.ago or 0))
        Line("From", entry.from ~= "" and entry.from or "?")
        if entry.hp then
            Line("Health after", string.format("%d%%", entry.hp * 100))
        end
        if entry.critical then
            Line("Critical", "yes")
        end
        return out
    elseif mode.unit == "uptime" then
        Header("Uptime")
        Line("Uptime", M.Percent(value, M.Duration(segment)) .. " (" .. M.Clock(value) .. ")")
        Line("Applications", entry.hits)
        Line("Fight", M.Clock(M.Duration(segment)))
        return out
    elseif mode.unit == "count" then
        Header("Overview")
        Line("Count", value .. " (" .. M.Percent(value, whole) .. ")")
        return out
    end
    Header("Overview")
    Line("Total", M.Abbrev(value) .. " (" .. M.Percent(value, whole) .. ")")
    if item then
        Line("Per second", M.Abbrev(M.PerSecond(segment, item, mode, value)))
    end
    if mode.entry == "overheal" then
        Line("Effective", M.Abbrev(entry.total))
        return out
    end
    local misses = 0
    for _, count in pairs(entry.missed or {}) do
        misses = misses + count
    end
    local attempts = entry.hits + misses
    Line("Hits", entry.hits .. (misses > 0 and (" of " .. attempts) or ""))
    if entry.ticks > 0 then
        Line("Periodic ticks", entry.ticks .. " (" .. M.Percent(entry.ticks, entry.hits) .. ")")
    end
    if entry.overheal > 0 then
        Line("Overhealing", M.Abbrev(entry.overheal) .. " (" .. M.Percent(entry.overheal, entry.overheal
            + entry.total) .. ")")
    end
    local normal = entry.hits - entry.crits
    if normal > 0 then
        Header("Normal hits")
        Line("Count", normal .. " (" .. M.Percent(normal, entry.hits) .. ")")
        Line("Average", M.Abbrev(entry.nTotal / normal))
        Line("Min / Max", M.Abbrev(entry.nMin or 0) .. " / " .. M.Abbrev(entry.nMax))
        Line("Total", M.Abbrev(entry.nTotal) .. " (" .. M.Percent(entry.nTotal, entry.total) .. ")")
    end
    if entry.crits > 0 then
        Header("Critical hits")
        Line("Count", entry.crits .. " (" .. M.Percent(entry.crits, entry.hits) .. ")", 1, 0.82, 0.4)
        Line("Average", M.Abbrev(entry.cTotal / entry.crits))
        Line("Min / Max", M.Abbrev(entry.cMin or 0) .. " / " .. M.Abbrev(entry.cMax))
        Line("Total", M.Abbrev(entry.cTotal) .. " (" .. M.Percent(entry.cTotal, entry.total) .. ")")
    end
    if misses > 0 then
        Header("Misses")
        for _, miss in ipairs(MISS_NAMES) do
            local count = entry.missed[miss[1]]
            if count then
                Line(miss[2], count .. " (" .. M.Percent(count, attempts) .. ")", 0.92, 0.62, 0.52)
            end
        end
    end
    return out
end

-- The report: a heading and the top `count` as short lines.
function M.ReportLines(index, modeKey, count)
    local mode = M.Mode(modeKey)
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
        local item = ranked[rank]
        lines[#lines + 1] = rank .. ". " .. item.name .. " " .. M.ValueText(segment, item, mode, sum)
    end
    return lines
end
