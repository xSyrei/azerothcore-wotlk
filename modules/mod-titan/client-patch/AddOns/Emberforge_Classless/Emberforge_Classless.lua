-- Emberforge Classless: every class's abilities and talent trees by spec, the Hero's own abilities
-- and talents, choosing the starting kit after a Titan Tome of Selection, and Wildcard roll reveals.
-- Open with N (the game's Talents key and button too), the minimap button, /classless or /cl.
--
-- Layout: the class row on top, the role row under it; spec tabs over the ability grid (left), the spec's talent
-- tree with its prerequisite arrows (middle), and your spells, talents and specs with a search box (right).
--
-- The server (mod-titan, src/classless.cpp) sends the data as addon whispers to the player, prefix
-- EFCL, and the window answers the same way:
--   to server     LIST, PICK,<spell id>, ROLE,<role> (1 Melee, 2 Ranged, 3 Healer, 4 Tank), CANCEL,<spell id> (leave a
--                 stance, presence or form)
--   from server   B / T,<class>,<skill line>,<name> / A,<class>.<skill line>.<level>.<spell id>[.<needs>];...
--                   (needs: groups by '+', each one of its spell ids by '/': a form, stealth or pet first; a group
--                   c<class>: any other ability of that class, Poisons' any Rogue ability)
--                 U,<class>,<tree order>,<tab id>
--                 N,<tab>.<talent>.<row>.<col>.<rank1>+<rank2>....<requires talent>.<its rank>;...
--                 Q,<ability>.<talent>.<capstone roles>;... (talents learned as abilities; capstones: level 60, the
--                 roles' RoleMask bits) / E
--                 K0 / K,<spell id>,...   R0 / R,<talent id>:<rank>,...   S,<picks left>,<locked>,<lock level>,<role>
--                 G,<spell id>,<first rank id>,<level>   H,<talent id>,<spell id>,<rank>,<level>   O
--                 I,<0|1>   spell ids on tooltips (GMs, .spellids)
-- Specializations (src/specs.cpp), prefix EFSP: the Specs tab lists the Hero's fourteen; right-click a spell or
-- talent to reroll it (an Eye of Unlearning) or lock it, a spec to activate or lock it; click a spec's icon to rename
-- it and choose its icon.
--   to server     LIST, ACTIVATE,<spec>, LOCK,<spec>,<0|1>, NAME,<spec>,<name>, ICON,<spec>,<icon>,
--                 LOCKENTRY,<kind>,<id>,<0|1>, REROLL,<kind>,<id>   (kind: 0 ability by first rank, 1 talent),
--                 UNLEARN,<ability>   (free before the kit locks: the pick comes back)
--   from server   P,<active>,<eyes>   S,<spec>,<owned>,<locked>,<used>,<price>,<icon>,<name>   L0 / L,<kind>.<id>;...
--                 PE

local PREFIX = "EFCL"
local ART = "Interface\\AddOns\\Emberforge_Classless\\Art\\"
local WIDTH, HEIGHT = 1220, 756
local PANEL_TOP, PANEL_HEIGHT = -218, 478
local GRID_X, GRID_WIDTH, TREE_X, TREE_WIDTH, LIST_X, LIST_WIDTH = 20, 600, 628, 300, 936, 264
local CELL_WIDTH, CELL_HEIGHT, CELL_STEP_X, CELL_STEP_Y, COLUMNS, ROWS = 182, 48, 188, 56, 3, 8
local LIST_ROW_HEIGHT, LIST_ROWS = 42, 10
local TALENT_ROWS, TALENT_COLUMNS, TALENT_SIZE = 11, 4, 32
local TALENT_X, TALENT_Y, TALENT_STEP_X, TALENT_STEP_Y = 41, 14, 62, 41
local EMBER = "|cffff8a1e"
local YOUR_ABILITIES = 0
local GENERAL = 4                   -- the spec tab for abilities outside the class's three trees
local SPELLS, TALENTS, SPECS = 1, 2, 3

-- Server class ids, alphabetical like the class row in game. Names are spelled out because the
-- client's own class list calls the Paladin "Hero" on Emberforge. The client knows nothing of the
-- Demon Hunter and Monk (their retail ids, 12 and 10): they bring their own portrait and color.
local CLASSES = {
    { id = 6, token = "DEATHKNIGHT", name = "Death Knight" },
    { id = 12, token = "DEMONHUNTER", name = "Demon Hunter", portrait = "ClassDemonHunter",
        color = { 0.64, 0.19, 0.79 } },
    { id = 11, token = "DRUID", name = "Druid" },
    { id = 3, token = "HUNTER", name = "Hunter" },
    { id = 8, token = "MAGE", name = "Mage" },
    { id = 10, token = "MONK", name = "Monk", portrait = "ClassMonk", color = { 0, 1, 0.6 } },
    { id = 2, token = "PALADIN", name = "Paladin" },
    { id = 5, token = "PRIEST", name = "Priest" },
    { id = 4, token = "ROGUE", name = "Rogue" },
    { id = 7, token = "SHAMAN", name = "Shaman" },
    { id = 9, token = "WARLOCK", name = "Warlock" },
    { id = 1, token = "WARRIOR", name = "Warrior" },
}
local CLASS_NAMES, CLASS_TOKENS, CLASS_INFO = {}, {}, {}
for _, class in ipairs(CLASSES) do
    CLASS_NAMES[class.id] = class.name
    CLASS_TOKENS[class.id] = class.token
    CLASS_INFO[class.id] = class
end

-- Puts a class's round portrait on a texture: the client's class circles, or the class's own art.
local function SetClassPortrait(texture, class, inset)
    local info = CLASS_INFO[class]
    inset = inset or 0
    if info and info.portrait then
        texture:SetTexture("Interface\\AddOns\\Emberforge_Classless\\Art\\" .. info.portrait)
        texture:SetTexCoord(0, 1, 0, 1)
    else
        local coords = CLASS_ICON_TCOORDS[CLASS_TOKENS[class] or ""] or { 0, 1, 0, 1 }
        texture:SetTexture("Interface\\TargetingFrame\\UI-Classes-Circles")
        texture:SetTexCoord(coords[1] + inset, coords[2] - inset, coords[3] + inset, coords[4] - inset)
    end
end

-- Each class's talent trees in the client's order: name and Interface\TalentFrame background.
local TREES = {
    [1] = { { "Arms", "WarriorArms" }, { "Fury", "WarriorFury" }, { "Protection", "WarriorProtection" } },
    [2] = { { "Holy", "PaladinHoly" }, { "Protection", "PaladinProtection" }, { "Retribution", "PaladinCombat" } },
    [3] = { { "Beast Mastery", "HunterBeastMastery" }, { "Marksmanship", "HunterMarksmanship" },
        { "Survival", "HunterSurvival" } },
    [4] = { { "Assassination", "RogueAssassination" }, { "Combat", "RogueCombat" }, { "Subtlety", "RogueSubtlety" } },
    [5] = { { "Discipline", "PriestDiscipline" }, { "Holy", "PriestHoly" }, { "Shadow", "PriestShadow" } },
    [6] = { { "Blood", "DeathKnightBlood" }, { "Frost", "DeathKnightFrost" }, { "Unholy", "DeathKnightUnholy" } },
    [7] = { { "Elemental", "ShamanElementalCombat" }, { "Enhancement", "ShamanEnhancement" },
        { "Restoration", "ShamanRestoration" } },
    [8] = { { "Arcane", "MageArcane" }, { "Fire", "MageFire" }, { "Frost", "MageFrost" } },
    [9] = { { "Affliction", "WarlockCurses" }, { "Demonology", "WarlockSummoning" },
        { "Destruction", "WarlockDestruction" } },
    [11] = { { "Balance", "DruidBalance" }, { "Feral Combat", "DruidFeralCombat" },
             { "Restoration", "DruidRestoration" } },
    -- Not in the client: trees of our own, on the client's art (the Demon Hunter's on the warlock's demon and fel
    -- art, the Monk's Mistweaver on the druid's restoration, Windwalker on the shaman's enhancement); Brewmaster's
    -- tree is still to come.
    [10] = { { "Brewmaster" }, { "Mistweaver", "DruidRestoration" }, { "Windwalker", "ShamanEnhancement" } },
    [12] = { { "Havoc", "WarlockSummoning" }, { "Vengeance", "WarlockDestruction" } },
}
-- Skill lines whose name differs from their talent tree.
local SKILL_TO_TREE = { ["Elemental Combat"] = "Elemental", ["Shadow Magic"] = "Shadow" }

local data = {
    abilities = {},     -- spell id -> { id, class, skill, level }
    skillNames = {},    -- skill line -> name
    trees = {},         -- class -> order (1-3) -> tab id
    talents = {},       -- tab id -> { { id, tab, row, col, ranks = { spell ids }, requires, requiresRank }, ... }
    talentById = {},    -- talent id -> its entry in talents
    talentRanks = {},   -- talent id -> owned rank
    known = {},         -- spell id -> true
    talentAbilities = {},   -- talent id -> the ability (first rank id) it is learned as
    capstones = {},     -- ability (first rank id) -> roles (Wildcard::RoleMask bits): rolled at level 60 only, for them
    picks = 0,
    locked = false,
    lockLevel = 8,
    role = 0,           -- Wildcard::Role: 0 none yet
    loaded = false,
    loading = false,
}
-- The Hero's specializations (index 0-3) and the active one's locks ("<kind>.<id>": kind 0 an ability, 1 a talent).
data.specs = { active = 0, eyes = 0, loaded = false }
local NO_EYES = "You don't have any Eyes of Unlearning. Visit Silas Darkmoon in any of the Main Cities."
data.locks = {}
local SPEC_PREFIX = "EFSP"
local SPEC_NUMERALS = { [0] = "I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV" }
local LOCK_ICON = "Interface\\LFGFrame\\UI-LFG-ICON-LOCK"
-- What the right panel's rows do on a right-click, and a spec's icon on a click (the block after the list).
local SpecUI = {}
-- spec: the spec tab (1-3, or GENERAL); tree: the talent tree shown (follows the last spec tab).
local view = { class = nil, spec = 1, tree = 1, search = "", learnable = false, list = SPELLS,
    gridOffset = 0, listOffset = 0 }
-- A capstone's roles (Wildcard::RoleMask bits: 2 Melee, 4 Ranged, 8 Healer, 16 Tank).
local ROLE_NAMES = { "Melee", "Ranged", "Healer", "Tank" }
local function HasRole(roles, role)
    local bit = 2 ^ role
    return roles % (bit * 2) >= bit
end
local function CapstoneRoles(id)
    local names = {}
    for role, name in ipairs(ROLE_NAMES) do
        if HasRole(data.capstones[id] or 0, role) then
            names[#names + 1] = name
        end
    end
    return table.concat(names, " and ")
end

local reveals = {}      -- queued Wildcard rolls: { spell, firstRank } or { talent, spell, rank }
local frame, Refresh, ShowNextReveal
local rolePicker = {}  -- the role picker, built with the window (Update, frame)

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function SpellName(id)
    return GetSpellInfo(id) or ("Spell " .. id)
end

local function SpellIcon(id)
    local _, _, icon = GetSpellInfo(id)
    return icon or "Interface\\Icons\\INV_Misc_QuestionMark"
end

local function Picking()
    return data.picks > 0 and not data.locked
end

-- A known ability (first rank) or spell: abilities in the list, talents and the rest by the client. Not a spell
-- id (0: a finisher's need group marker) is never known: IsSpellKnown throws on 0, which stopped the window's refresh.
local function Knows(id)
    if not id or id <= 0 then
        return false
    end
    return data.known[id] or IsSpellKnown(id)
end

-- A group of needs met: one of its abilities known, or (a class's group) any other ability of that class.
local function NeedMet(givers, ability)
    if givers.class then
        for id in pairs(data.known) do
            local other = data.abilities[id]
            if other and other.class == givers.class and id ~= ability.id then
                return true
            end
        end
        return false
    end
    local met = false
    for _, giver in ipairs(givers) do
        met = met or Knows(giver)
    end
    return met
end

-- The first group of an ability's needs with nothing known, or nil when all are met.
local function MissingNeed(ability)
    for _, givers in ipairs(ability.requires or {}) do
        local met = NeedMet(givers, ability)
        if not met then
            return givers
        end
    end
end

local function CanPick(ability)
    return Picking() and not data.known[ability.id] and ability.level <= UnitLevel("player")
        and not MissingNeed(ability)
end

-- The talent tree an ability's skill line belongs to (1-3), or GENERAL when it is none of them.
local function AbilityTree(ability)
    local name = data.skillNames[ability.skill]
    name = name and (SKILL_TO_TREE[name] or name)
    for index, info in ipairs(TREES[ability.class] or {}) do
        if info[1] == name then
            return index
        end
    end
    return GENERAL
end

-- A spec tab with something in it: abilities of that tree, or a talent tree (Brewmaster has neither yet).
local function SpecHasContent(class, index)
    if data.trees[class] and data.trees[class][index] then
        return true
    end
    for _, ability in pairs(data.abilities) do
        if ability.class == class and AbilityTree(ability) == index then
            return true
        end
    end
    return false
end

local HasGeneral

-- The first spec of a class worth opening on (the first tree with content, else General, else the first).
local function FirstSpec(class)
    for index in ipairs(TREES[class] or {}) do
        if SpecHasContent(class, index) then
            return index
        end
    end
    return HasGeneral(class) and GENERAL or 1
end

function HasGeneral(class)
    for _, ability in pairs(data.abilities) do
        if ability.class == class and AbilityTree(ability) == GENERAL then
            return true
        end
    end
    return false
end

local function ByLevelThenName(a, b)
    if a.level ~= b.level then
        return a.level < b.level
    end
    return SpellName(a.id) < SpellName(b.id)
end

-- A table's contents replaced by another's (the table kept: others hold it).
local function Replace(into, from)
    if not from then
        return
    end
    wipe(into)
    for key, value in pairs(from) do
        into[key] = value
    end
end

-- By name: a talent's first rank's (its id is the talent's, not a spell's), an ability's own.
local function ByName(a, b)
    return SpellName(a.ranks and a.ranks[1] or a.id) < SpellName(b.ranks and b.ranks[1] or b.id)
end

-- Hidden while Hide locked is on: an entry the Hero locked (kind "0" an ability, "1" a talent).
local function HiddenLocked(kind, id)
    return EmberforgeClasslessDB and EmberforgeClasslessDB.hideLocked and data.locks[kind .. "." .. id]
end

-- What the ability grid shows for the current view, search and filter.
local function GridAbilities()
    local list, search, level = {}, view.search:lower(), UnitLevel("player")
    for id, ability in pairs(data.abilities) do
        local show
        if search ~= "" then
            show = SpellName(id):lower():find(search, 1, true) ~= nil
        elseif view.class == YOUR_ABILITIES then
            show = data.known[id]
        else
            show = ability.class == view.class and AbilityTree(ability) == view.spec
        end
        if show and view.learnable then
            show = not data.known[id] and ability.level <= level and not MissingNeed(ability)
        end
        if show then
            list[#list + 1] = ability
        end
    end
    table.sort(list, ByLevelThenName)
    return list
end

local function KnownAbilities()
    local list = {}
    for id in pairs(data.known) do
        if data.abilities[id] and not HiddenLocked("0", id) then
            list[#list + 1] = data.abilities[id]
        end
    end
    table.sort(list, ByName)
    return list
end

-- The talents the Hero owns: not the talents learned as abilities (Crusader Strike, Mortal Strike...), which the
-- server lights on their tree but are abilities (the Spells list).
-- Talents you hold; with search, only those whose name holds the search text.
local function OwnedTalents(search)
    local list = {}
    for _, talents in pairs(data.talents) do
        for _, talent in ipairs(talents) do
            if (data.talentRanks[talent.id] or 0) > 0 and not data.talentAbilities[talent.id]
                    and not HiddenLocked("1", talent.id)
                    and (not search or SpellName(talent.ranks[1]):lower():find(search, 1, true)) then
                list[#list + 1] = talent
            end
        end
    end
    table.sort(list, ByName)
    return list
end

-- Every class's talents whose name holds the search text (held or not).
local function SearchTalents(search)
    local list = {}
    for _, talents in pairs(data.talents) do
        for _, talent in ipairs(talents) do
            if not data.talentAbilities[talent.id]
                    and SpellName(talent.ranks[1]):lower():find(search, 1, true) then
                list[#list + 1] = talent
            end
        end
    end
    table.sort(list, ByName)
    return list
end

-- Talents held in a tree: Wildcard grants a talent whole, so each counts once, whatever its ranks.
local function TreePoints(tab)
    local points = 0
    for _, talent in ipairs(data.talents[tab] or {}) do
        if not data.talentAbilities[talent.id] and (data.talentRanks[talent.id] or 0) > 0 then
            points = points + 1                         -- (an ability lit on the tree is not a talent)
        end
    end
    return points
end

-- Messages from the server --------------------------------------------------------------------------

local function OnServerMessage(message)
    local kind = message:sub(1, 1)
    if message == "B" then
        wipe(data.abilities)
        wipe(data.skillNames)
        wipe(data.trees)
        wipe(data.talents)
        wipe(data.talentById)
        wipe(data.talentAbilities)
        wipe(data.capstones)
    elseif kind == "T" then
        local _, _, skill, name = strsplit(",", message, 4)
        data.skillNames[tonumber(skill)] = name
    elseif kind == "A" then
        for entry in message:sub(3):gmatch("[^;]+") do
            local class, skill, level, id, needs = strsplit(".", entry)
            id = tonumber(id)
            local requires
            if needs then
                requires = {}
                for group in needs:gmatch("[^+]+") do
                    local givers = {}
                    if group:sub(1, 1) == "c" then
                        givers.class = tonumber(group:sub(2))
                    else
                        for giver in group:gmatch("%d+") do
                            givers[#givers + 1] = tonumber(giver)
                        end
                    end
                    requires[#requires + 1] = givers
                end
            end
            data.abilities[id] = { id = id, class = tonumber(class), skill = tonumber(skill), level = tonumber(level),
                requires = requires }
        end
    elseif kind == "U" then
        local _, class, order, tab = strsplit(",", message)
        class = tonumber(class)
        data.trees[class] = data.trees[class] or {}
        data.trees[class][tonumber(order) + 1] = tonumber(tab)
    elseif kind == "N" then
        for entry in message:sub(3):gmatch("[^;]+") do
            local tab, id, row, col, ranks, requires, requiresRank = strsplit(".", entry)
            local talent = { id = tonumber(id), row = tonumber(row), col = tonumber(col), ranks = {},
                requires = tonumber(requires) or 0, requiresRank = tonumber(requiresRank) or 0 }
            for rank in ranks:gmatch("%d+") do
                talent.ranks[#talent.ranks + 1] = tonumber(rank)
            end
            tab = tonumber(tab)
            talent.tab = tab
            data.talents[tab] = data.talents[tab] or {}
            tinsert(data.talents[tab], talent)
            data.talentById[talent.id] = talent
        end
    elseif kind == "Q" then
        for entry in message:sub(3):gmatch("[^;]+") do
            local ability, talent, capstone = strsplit(".", entry)
            ability, talent = tonumber(ability), tonumber(talent)
            if talent and talent > 0 then
                data.talentAbilities[talent] = ability
            end
            local roles = tonumber(capstone) or 0
            data.capstones[ability] = roles > 0 and roles or nil
        end
    elseif message == "E" then
        data.loaded, data.loading = true, false
        Refresh()
    -- The known abilities and the talents' ranks come in batches (K0 or R0, then K or R, then KE or RE): gathered
    -- aside and shown once whole, so a reroll's list does not empty and refill (its rows jumping about).
    elseif message == "K0" then
        data.knownNext = {}
    elseif message == "KE" then
        Replace(data.known, data.knownNext)
        data.knownNext = nil
        Refresh()
    elseif kind == "K" then
        local into = data.knownNext or data.known
        for id in message:sub(3):gmatch("%d+") do
            into[tonumber(id)] = true
        end
        if not data.knownNext then
            Refresh()                   -- one more on its own: shown at once
        end
    elseif message == "R0" then
        data.ranksNext = {}
    elseif message == "RE" then
        Replace(data.talentRanks, data.ranksNext)
        data.ranksNext = nil
        Refresh()
    elseif kind == "R" then
        local into = data.ranksNext or data.talentRanks
        for id, rank in message:sub(3):gmatch("(%d+):(%d+)") do
            into[tonumber(id)] = tonumber(rank)
        end
        if not data.ranksNext then
            Refresh()
        end
    elseif kind == "S" then
        local _, picks, locked, lockLevel, role = strsplit(",", message)
        data.picks, data.locked, data.lockLevel = tonumber(picks) or 0, locked == "1", tonumber(lockLevel) or 8
        data.role = tonumber(role) or 0
        rolePicker.Update()
        Refresh()
    elseif kind == "G" then
        local _, spell, firstRank, level = strsplit(",", message)
        tinsert(reveals, { spell = tonumber(spell), firstRank = tonumber(firstRank), level = tonumber(level) })
        ShowNextReveal()
    elseif kind == "H" then
        local _, talent, spell, rank, level = strsplit(",", message)
        tinsert(reveals, { talent = tonumber(talent), spell = tonumber(spell), rank = tonumber(rank),
            level = tonumber(level) })
        ShowNextReveal()
    elseif kind == "I" then
        data.spellIds = message == "I,1"
    elseif message == "O" then
        frame:Show()
    end
end

-- Window --------------------------------------------------------------------------------------------
-- The character creation screen's look: rounded near-black panels with a thin gold edge, gold
-- portrait rings that glow ember when selected, a Morpheus title over a gem divider.

-- A rounded box drawn on target: fill and edge pieces (Art\FillCorner, LineCorner, LineEdge) tinted
-- by BoxColor. Small boxes (cells, tabs, rows) use 8 px corners, panels 16 px.
local FLIPS = { { 0, 1, 0, 1 }, { 1, 0, 0, 1 }, { 0, 1, 1, 0 }, { 1, 0, 1, 0 } }
local CORNERS = { "TOPLEFT", "TOPRIGHT", "BOTTOMLEFT", "BOTTOMRIGHT" }

local function BoxColor(target, fill, edge)
    for _, piece in ipairs(target.boxFill) do
        if piece.solid then
            piece:SetTexture(unpack(fill))
        else
            piece:SetVertexColor(unpack(fill))
        end
    end
    for _, piece in ipairs(target.boxEdge) do
        piece:SetVertexColor(unpack(edge))
    end
end

local function Box(target, fill, edge, small)
    local size, suffix = small and 8 or 16, small and "Small" or ""
    target.boxFill, target.boxEdge = {}, {}
    local function Piece(list, layer, file, flip)
        local texture = target:CreateTexture(nil, layer)
        if file then
            texture:SetTexture(ART .. file .. suffix)
            texture:SetTexCoord(unpack(flip or FLIPS[1]))
        else
            texture.solid = true
        end
        list[#list + 1] = texture
        return texture
    end
    for index, corner in ipairs(CORNERS) do
        for _, piece in ipairs({ Piece(target.boxFill, "BACKGROUND", "FillCorner", FLIPS[index]),
            Piece(target.boxEdge, "BORDER", "LineCorner", FLIPS[index]) }) do
            piece:SetWidth(size)
            piece:SetHeight(size)
            piece:SetPoint(corner)
        end
    end
    -- The flat fill stops half a pixel in, where the corner pieces' fill starts.
    local middle = Piece(target.boxFill, "BACKGROUND")
    middle:SetPoint("TOPLEFT", size, -0.5)
    middle:SetPoint("BOTTOMRIGHT", -size, 0.5)
    local left = Piece(target.boxFill, "BACKGROUND")
    left:SetPoint("TOPLEFT", 0.5, -size)
    left:SetPoint("BOTTOMRIGHT", target, "BOTTOMLEFT", size, size)
    local right = Piece(target.boxFill, "BACKGROUND")
    right:SetPoint("TOPLEFT", target, "TOPRIGHT", -size, -size)
    right:SetPoint("BOTTOMRIGHT", -0.5, size)
    local top = Piece(target.boxEdge, "BORDER", "LineEdge")
    top:SetPoint("TOPLEFT", size, 0)
    top:SetPoint("BOTTOMRIGHT", target, "TOPRIGHT", -size, -size)
    local bottom = Piece(target.boxEdge, "BORDER", "LineEdge", FLIPS[3])
    bottom:SetPoint("TOPLEFT", target, "BOTTOMLEFT", size, size)
    bottom:SetPoint("BOTTOMRIGHT", -size, 0)
    local leftEdge = Piece(target.boxEdge, "BORDER", "LineEdgeV")
    leftEdge:SetPoint("TOPLEFT", 0, -size)
    leftEdge:SetPoint("BOTTOMRIGHT", target, "BOTTOMLEFT", size, size)
    local rightEdge = Piece(target.boxEdge, "BORDER", "LineEdgeV", FLIPS[2])
    rightEdge:SetPoint("TOPLEFT", target, "TOPRIGHT", -size, -size)
    rightEdge:SetPoint("BOTTOMRIGHT", 0, size)
    BoxColor(target, fill, edge)
end

-- Colors (the creation screen's panel fill and gold edge).
local GOLD = { 1, 0.82, 0 }
local WINDOW_FILL, WINDOW_EDGE = { 0.045, 0.032, 0.026, 0.97 }, { 0.86, 0.64, 0.32, 1 }
local PANEL_FILL, PANEL_EDGE = { 0.02, 0.014, 0.011, 0.85 }, { 0.55, 0.41, 0.2, 1 }
local CELL_FILL, CELL_EDGE = { 0.075, 0.055, 0.043, 0.96 }, { 0.38, 0.29, 0.16, 1 }
local KNOWN_EDGE = { 0.95, 0.72, 0.35, 1 }
local TAB_ON_FILL, TAB_ON_EDGE = { 0.3, 0.13, 0.03, 0.96 }, { 1, 0.72, 0.32, 1 }
local SUBTEXT = { 0.86, 0.64, 0.32 }

-- What Odds.lua (the roll odds panel beside the window) draws and reads with.
EmberforgeClasslessUI = { Box = Box, ART = ART, GOLD = GOLD, SUBTEXT = SUBTEXT, WINDOW_FILL = WINDOW_FILL,
    WINDOW_EDGE = WINDOW_EDGE, PANEL_FILL = PANEL_FILL, PANEL_EDGE = PANEL_EDGE, data = data, CLASS_INFO = CLASS_INFO,
    ROLE_NAMES = ROLE_NAMES, Send = Send, view = view, TREES = TREES }

local function Panel(parent, x, width)
    local panel = CreateFrame("Frame", nil, parent)
    panel:SetWidth(width)
    panel:SetHeight(PANEL_HEIGHT)
    panel:SetPoint("TOPLEFT", x, PANEL_TOP)
    Box(panel, PANEL_FILL, PANEL_EDGE)
    return panel
end

-- A square icon inside a rounded gold frame, with an ember glow behind it when lit.
local function FramedIcon(parent, size)
    local icon = parent:CreateTexture(nil, "ARTWORK")
    icon:SetWidth(size)
    icon:SetHeight(size)
    icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    icon.frame = parent:CreateTexture(nil, "OVERLAY")
    icon.frame:SetTexture(ART .. "IconFrame")
    icon.frame:SetWidth(size * 1.14)
    icon.frame:SetHeight(size * 1.14)
    icon.frame:SetPoint("CENTER", icon, "CENTER", 0, 0)
    icon.glow = parent:CreateTexture(nil, "BORDER")
    icon.glow:SetTexture(ART .. "IconGlow")
    icon.glow:SetBlendMode("ADD")
    icon.glow:SetWidth(size * 1.7)
    icon.glow:SetHeight(size * 1.7)
    icon.glow:SetPoint("CENTER", icon, "CENTER", 0, 0)
    icon.glow:Hide()
    return icon
end

local function LightIcon(icon, lit, frameColor)
    icon:SetDesaturated(not lit)
    if lit then
        icon:SetVertexColor(1, 1, 1)
        icon.glow:Show()
    else
        icon:SetVertexColor(0.7, 0.7, 0.7)
        icon.glow:Hide()
    end
    icon.frame:SetVertexColor(unpack(frameColor or (lit and KNOWN_EDGE or { 0.45, 0.42, 0.38, 1 })))
end

-- Scrolling: the mouse wheel over a panel moves its list; a thin gold thumb shows where you are.
local function Scrollbar(panel, top, height, key)
    local bar = { height = height, key = key }
    bar.track = panel:CreateTexture(nil, "ARTWORK")
    bar.track:SetTexture(0, 0, 0, 0.5)
    bar.track:SetWidth(4)
    bar.track:SetHeight(height)
    bar.track:SetPoint("TOPRIGHT", -9, top)
    bar.thumb = panel:CreateTexture(nil, "OVERLAY")
    bar.thumb:SetTexture(0.86, 0.64, 0.32, 0.9)
    bar.thumb:SetWidth(4)
    bar.top = top
    panel:EnableMouseWheel(true)
    panel:SetScript("OnMouseWheel", function(_, delta)
        local offset = math.max(0, math.min(view[key] - delta, bar.max or 0))
        if offset ~= view[key] then
            view[key] = offset
            Refresh()
        end
    end)
    return bar
end

-- Clamps the view's offset to the list, places the thumb and returns the offset.
local function UpdateScrollbar(bar, total, visible)
    bar.max = math.max(0, total - visible)
    view[bar.key] = math.min(view[bar.key], bar.max)
    if bar.max == 0 then
        bar.track:Hide()
        bar.thumb:Hide()
    else
        local thumb = math.max(24, bar.height * visible / total)
        bar.thumb:SetHeight(thumb)
        bar.thumb:ClearAllPoints()
        bar.thumb:SetPoint("TOP", bar.track, "TOP", 0, -(bar.height - thumb) * view[bar.key] / bar.max)
        bar.track:Show()
        bar.thumb:Show()
    end
    return view[bar.key]
end

frame = CreateFrame("Frame", "EmberforgeClassless", UIParent)
frame:SetWidth(WIDTH)
frame:SetHeight(HEIGHT)
frame:SetPoint("CENTER")
frame:SetFrameStrata("HIGH")
frame:SetToplevel(true)
frame:EnableMouse(true)
frame:SetMovable(true)
frame:SetClampedToScreen(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", frame.StartMoving)
frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
Box(frame, WINDOW_FILL, WINDOW_EDGE)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeClassless")     -- Escape closes it

-- Its size: smaller than its art by default (SCALE_DEFAULT), and the grip in the bottom right corner scales it
-- (dragged right or left; kept per character). The top left corner stays where it is.
local SCALE_MIN, SCALE_MAX, SCALE_DEFAULT = 0.5, 1.15, 0.78
local function SetWindowScale(scale, save)
    scale = math.max(SCALE_MIN, math.min(SCALE_MAX, scale))
    local old, left, top = frame:GetScale(), frame:GetLeft(), frame:GetTop()
    frame:SetScale(scale)
    if left and top then
        frame:ClearAllPoints()
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", left * old / scale, top * old / scale)
    end
    if save and EmberforgeClasslessDB then
        EmberforgeClasslessDB.scale = scale
    end
end
frame:SetScale(SCALE_DEFAULT)
local grip = CreateFrame("Button", nil, frame)
grip:SetWidth(18)
grip:SetHeight(18)
grip:SetPoint("BOTTOMRIGHT", -6, 6)
grip:SetFrameLevel(frame:GetFrameLevel() + 20)
grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
grip:SetHighlightTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Highlight")
grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
grip:SetScript("OnMouseDown", function(self)
    self.from, self.scale = GetCursorPosition(), frame:GetScale()
end)
grip:SetScript("OnMouseUp", function(self)
    self.from = nil
end)
grip:SetScript("OnUpdate", function(self)
    if not self.from then
        return
    end
    local x = GetCursorPosition()
    local moved = (x - self.from) / UIParent:GetEffectiveScale()
    SetWindowScale(self.scale * (1 + moved / (WIDTH * self.scale)), true)
end)
grip:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:AddLine("Window size")
    GameTooltip:AddLine("Drag to make the window larger or smaller.", 1, 1, 1, true)
    GameTooltip:Show()
end)
grip:SetScript("OnLeave", function()
    GameTooltip:Hide()
end)

local headerGlow = frame:CreateTexture(nil, "BORDER")
headerGlow:SetTexture(ART .. "HeaderGlow")
headerGlow:SetBlendMode("ADD")
headerGlow:SetWidth(760)
headerGlow:SetHeight(150)
headerGlow:SetPoint("TOP", 0, -1)

local title = frame:CreateFontString(nil, "ARTWORK", "GameFontNormalHuge")
title:SetFont("Fonts\\MORPHEUS.TTF", 22)
title:SetShadowOffset(1, -1)
title:SetPoint("TOP", 0, -14)
title:SetTextColor(unpack(GOLD))
title:SetText("Classless")
local divider = frame:CreateTexture(nil, "ARTWORK")
divider:SetTexture(ART .. "Divider")
divider:SetWidth(460)
divider:SetHeight(16)
divider:SetPoint("TOP", 0, -36)

local close = CreateFrame("Button", nil, frame)
close:SetWidth(28)
close:SetHeight(28)
close:SetPoint("TOPRIGHT", -12, -12)
close:SetNormalTexture(ART .. "Close")
local closePushed = close:CreateTexture(nil, "ARTWORK")
closePushed:SetTexture(ART .. "Close")
closePushed:SetVertexColor(0.7, 0.7, 0.7)
closePushed:SetAllPoints()
close:SetPushedTexture(closePushed)
close:SetHighlightTexture(ART .. "RingHover", "ADD")
close:SetScript("OnClick", function() frame:Hide() end)

local function ResetScrolls()
    view.gridOffset = 0
end

-- Class row: Abilities (your build, the Hero emblem), then the classes, as ringed portraits.
local classButtons = {}
local function ClassButton(index, id, label)
    local button = CreateFrame("Button", nil, frame)
    button:SetWidth(58)
    button:SetHeight(58)
    button:SetPoint("TOP", frame, "TOPLEFT", WIDTH / 2 + (index - (#CLASSES + 2) / 2) * 92, -58)
    button.id = id
    local portrait = button:CreateTexture(nil, "ARTWORK")
    if id ~= YOUR_ABILITIES then
        portrait:SetAllPoints()
        -- Inside each circle's own rim, so the thin gold ring frames it.
        SetClassPortrait(portrait, id, 0.015)
        local ring = button:CreateTexture(nil, "OVERLAY")
        ring:SetTexture(ART .. "Ring")
        ring:SetWidth(64)
        ring:SetHeight(64)
        ring:SetPoint("CENTER")
    else
        portrait:SetTexture(ART .. "HeroEmblem")
        portrait:SetWidth(64)
        portrait:SetHeight(64)
        portrait:SetPoint("CENTER")
    end
    local hover = button:CreateTexture(nil, "HIGHLIGHT")
    hover:SetTexture(ART .. "RingHover")
    hover:SetBlendMode("ADD")
    hover:SetWidth(74)
    hover:SetHeight(74)
    hover:SetPoint("CENTER")
    local glow = button:CreateTexture(nil, "OVERLAY")
    glow:SetTexture(ART .. "RingSelected")
    glow:SetBlendMode("ADD")
    glow:SetWidth(74)
    glow:SetHeight(74)
    glow:SetPoint("CENTER")
    button.glow = glow
    local text = button:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    text:SetPoint("TOP", button, "BOTTOM", 0, -7)
    text:SetText(label)
    button.label = text
    button:SetScript("OnClick", function(self)
        local first = FirstSpec(self.id)
        view.class, view.spec, view.tree = self.id, first, first ~= GENERAL and first or 1
        ResetScrolls()
        Refresh()
    end)
    classButtons[#classButtons + 1] = button
end

ClassButton(1, YOUR_ABILITIES, "Abilities")
for index, class in ipairs(CLASSES) do
    ClassButton(index + 1, class.id, class.name)
end

-- The four roles (server: Wildcard::Role) as the role row and the role picker describe them: what Wildcard rolls for
-- each (src/wildcard.cpp), what gear made for the Hero favors (src/smoldering_cache.cpp StatWeight, ArmorSuitsRole,
-- OffHandSuitsRole) and the role's own aura.
local ROLE_INFO = {
    { id = 1, name = "Melee", icon = "Ability_DualWield",
        rolls = "Melee damage abilities",
        stats = "Strength or Agility (whichever your melee abilities use), then Expertise, Armor Penetration and "
            .. "Attack Power",
        armor = "Leather or Mail", hands = "A weapon in each hand",
        effect = "Threat caused reduced by 50%." },
    { id = 2, name = "Ranged", icon = "Spell_Fire_FlameBolt",
        rolls = "Spells and shots from range",
        stats = "Intellect and Spell Power, then Spirit",
        armor = "Cloth or Mail", hands = "An off-hand book",
        effect = "Threat caused reduced by 50%." },
    { id = 3, name = "Healer", icon = "Spell_Holy_FlashHeal",
        rolls = "Heals first (7 rolls in 10), and ranged spells",
        stats = "Intellect, Spirit and Spell Power, then mana regeneration",
        armor = "Leather or Plate", hands = "A book or a shield",
        effect = "Threat caused unchanged." },
    { id = 4, name = "Tank", icon = "Ability_Warrior_DefensiveStance",
        rolls = "Taunts, threat and melee abilities",
        stats = "Stamina and Strength, then Defense, Dodge, Parry and Block, and Armor",
        armor = "Plate or Mail", hands = "A one-hand weapon and a shield",
        effect = "Threat caused increased by 200%. Damage taken reduced by 5%, armor increased by 5%." },
}

local function RoleTooltip(owner, role, anchor)
    GameTooltip:SetOwner(owner, anchor)
    GameTooltip:SetText(role.name)
    GameTooltip:AddLine(role.effect, 1, 1, 1, true)
    GameTooltip:AddLine(" ")
    GameTooltip:AddDoubleLine("Rolls", role.rolls, 1, 0.82, 0, 1, 1, 1)
    GameTooltip:AddLine("Stat priority: |cffffffff" .. role.stats .. "|r", 1, 0.82, 0, true)
    GameTooltip:AddDoubleLine("Armor", role.armor, 1, 0.82, 0, 1, 1, 1)
    GameTooltip:AddDoubleLine("Holds", role.hands, 1, 0.82, 0, 1, 1, 1)
    GameTooltip:AddLine("Can't be changed in combat.", unpack(SUBTEXT))
    GameTooltip:Show()
end

-- Role row, under the classes: the role the Hero plays (server: Wildcard::Role).
local roleRow = {}
do
    local ROLES = ROLE_INFO
    local WIDTH_EACH, GAP = 132, 10
    local left = WIDTH / 2 - (#ROLES * WIDTH_EACH + (#ROLES - 1) * GAP) / 2
    local caption = frame:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    caption:SetPoint("RIGHT", frame, "TOPLEFT", left - 12, -162)
    caption:SetTextColor(unpack(GOLD))
    caption:SetText("Role")
    local buttons = {}
    for index, role in ipairs(ROLES) do
        local button = CreateFrame("Button", nil, frame)
        button:SetWidth(WIDTH_EACH)
        button:SetHeight(28)
        button:SetPoint("TOPLEFT", frame, "TOPLEFT", left + (index - 1) * (WIDTH_EACH + GAP), -148)
        Box(button, CELL_FILL, CELL_EDGE, true)
        local icon = button:CreateTexture(nil, "ARTWORK")
        icon:SetTexture("Interface\\Icons\\" .. role.icon)
        icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        icon:SetWidth(20)
        icon:SetHeight(20)
        icon:SetPoint("LEFT", 6, 0)
        button.label = button:CreateFontString(nil, "ARTWORK", "GameFontNormal")
        button.label:SetPoint("LEFT", icon, "RIGHT", 8, 0)
        button.label:SetText(role.name)
        local hover = button:CreateTexture(nil, "HIGHLIGHT")
        hover:SetTexture(1, 0.6, 0.2, 0.1)
        hover:SetPoint("TOPLEFT", 2, -2)
        hover:SetPoint("BOTTOMRIGHT", -2, 2)
        button:SetScript("OnEnter", function(self) RoleTooltip(self, role, "ANCHOR_BOTTOM") end)
        button:SetScript("OnLeave", function() GameTooltip:Hide() end)
        button:SetScript("OnClick", function()
            if data.role ~= role.id then
                Send("ROLE," .. role.id)
            end
        end)
        buttons[role.id] = button
    end
    function roleRow.Refresh()
        for id, button in pairs(buttons) do
            if id == data.role then
                BoxColor(button, TAB_ON_FILL, TAB_ON_EDGE)
                button.label:SetTextColor(1, 1, 1)
            else
                BoxColor(button, CELL_FILL, CELL_EDGE)
                button.label:SetTextColor(unpack(GOLD))
            end
        end
    end
end

-- Role picker: a Hero with no role yet (the server's state, S, says role 0) is shown the four roles side by side
-- and asked to choose one. It opens at login and whenever the state says so, waits out combat, and closes once a
-- role is set; "Decide later" puts it away until the next login (the Classless window's role row still works).
do
    local PICK_WIDTH, PICK_HEIGHT, CARD_WIDTH, CARD_HEIGHT, CARD_GAP = 1000, 496, 226, 342, 12
    local picker = CreateFrame("Frame", "EmberforgeRolePicker", UIParent)
    picker:SetWidth(PICK_WIDTH)
    picker:SetHeight(PICK_HEIGHT)
    picker:SetPoint("CENTER", 0, 40)
    picker:SetFrameStrata("DIALOG")
    picker:SetToplevel(true)
    picker:EnableMouse(true)
    picker:SetMovable(true)
    picker:SetClampedToScreen(true)
    picker:RegisterForDrag("LeftButton")
    picker:SetScript("OnDragStart", picker.StartMoving)
    picker:SetScript("OnDragStop", picker.StopMovingOrSizing)
    Box(picker, WINDOW_FILL, WINDOW_EDGE)
    picker:Hide()

    local glow = picker:CreateTexture(nil, "BORDER")
    glow:SetTexture(ART .. "HeaderGlow")
    glow:SetBlendMode("ADD")
    glow:SetWidth(700)
    glow:SetHeight(130)
    glow:SetPoint("TOP", 0, -1)
    local heading = picker:CreateFontString(nil, "ARTWORK", "GameFontNormalHuge")
    heading:SetFont("Fonts\\MORPHEUS.TTF", 24)
    heading:SetShadowOffset(1, -1)
    heading:SetPoint("TOP", 0, -16)
    heading:SetTextColor(unpack(GOLD))
    heading:SetText("Choose Your Role")
    local rule = picker:CreateTexture(nil, "ARTWORK")
    rule:SetTexture(ART .. "Divider")
    rule:SetWidth(420)
    rule:SetHeight(16)
    rule:SetPoint("TOP", 0, -42)
    local intro = picker:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    intro:SetPoint("TOP", 0, -62)
    intro:SetWidth(PICK_WIDTH - 80)
    intro:SetText("Every Wildcard roll and every piece of gear made for you follows your role. "
        .. "You can change it any time out of combat in the Classless window (N).")
    picker.intro = intro

    local function Line(card, anchor, label, text, gap)
        local caption = card:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
        caption:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -(gap or 10))
        caption:SetTextColor(unpack(SUBTEXT))
        caption:SetText(label)
        local value = card:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
        value:SetPoint("TOPLEFT", caption, "BOTTOMLEFT", 0, -3)
        value:SetWidth(CARD_WIDTH - 28)
        value:SetJustifyH("LEFT")
        value:SetText(text)
        return value
    end

    picker.cards = {}
    local left = (PICK_WIDTH - (#ROLE_INFO * CARD_WIDTH + (#ROLE_INFO - 1) * CARD_GAP)) / 2
    for index, role in ipairs(ROLE_INFO) do
        local card = CreateFrame("Frame", nil, picker)
        card:SetWidth(CARD_WIDTH)
        card:SetHeight(CARD_HEIGHT)
        card:SetPoint("TOPLEFT", left + (index - 1) * (CARD_WIDTH + CARD_GAP), -106)
        Box(card, PANEL_FILL, PANEL_EDGE)
        local icon = FramedIcon(card, 40)
        icon:SetTexture("Interface\\Icons\\" .. role.icon)
        icon:SetPoint("TOPLEFT", 16, -16)
        LightIcon(icon, true)
        local name = card:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
        name:SetFont("Fonts\\MORPHEUS.TTF", 20)
        name:SetPoint("LEFT", icon, "RIGHT", 12, 0)
        name:SetTextColor(unpack(GOLD))
        name:SetText(role.name)
        local top = card:CreateTexture(nil, "ARTWORK")
        top:SetWidth(1)
        top:SetHeight(1)
        top:SetPoint("TOPLEFT", 14, -62)
        local last = Line(card, top, "Stat priority", role.stats, 0)
        last = Line(card, last, "Rolls", role.rolls)
        last = Line(card, last, "Armor", role.armor)
        last = Line(card, last, "Holds", role.hands)
        Line(card, last, "Role effect", role.effect)

        local choose = CreateFrame("Button", nil, card)
        choose:SetWidth(CARD_WIDTH - 28)
        choose:SetHeight(30)
        choose:SetPoint("BOTTOM", 0, 14)
        Box(choose, TAB_ON_FILL, TAB_ON_EDGE, true)
        choose.label = choose:CreateFontString(nil, "ARTWORK", "GameFontNormal")
        choose.label:SetPoint("CENTER")
        choose.label:SetTextColor(1, 1, 1)
        choose.label:SetText("Play " .. role.name)
        local hover = choose:CreateTexture(nil, "HIGHLIGHT")
        hover:SetTexture(1, 0.6, 0.2, 0.15)
        hover:SetPoint("TOPLEFT", 2, -2)
        hover:SetPoint("BOTTOMRIGHT", -2, 2)
        choose:SetScript("OnClick", function()
            Send("ROLE," .. role.id)
        end)
        card.choose = choose
        picker.cards[role.id] = card
    end

    local later = CreateFrame("Button", nil, picker)
    later:SetWidth(150)
    later:SetHeight(26)
    later:SetPoint("BOTTOM", 0, 10)
    Box(later, CELL_FILL, CELL_EDGE, true)
    later.label = later:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
    later.label:SetPoint("CENTER")
    later.label:SetText("Decide later")
    local laterHover = later:CreateTexture(nil, "HIGHLIGHT")
    laterHover:SetTexture(1, 0.6, 0.2, 0.1)
    laterHover:SetPoint("TOPLEFT", 2, -2)
    laterHover:SetPoint("BOTTOMRIGHT", -2, 2)
    later:SetScript("OnClick", function()
        rolePicker.dismissed = true
        picker:Hide()
    end)
    picker.later = later

    -- Fit small screens, like the Classless window.
    picker:SetScript("OnShow", function(self)
        local width, height = UIParent:GetWidth(), UIParent:GetHeight()
        if width and height then
            self:SetScale(math.min(1, (width - 20) / PICK_WIDTH, (height - 20) / PICK_HEIGHT))
        end
        PlaySound("igCharacterInfoOpen")
    end)

    -- Waits for combat to end before asking.
    picker:RegisterEvent("PLAYER_REGEN_ENABLED")
    picker:SetScript("OnEvent", function()
        rolePicker.Update()
    end)

    rolePicker.frame = picker
    -- Shows or hides the picker for the server's latest state. Only Heroes have roles (the Hero is the Paladin's
    -- class id, so the client calls it PALADIN).
    function rolePicker.Update()
        local _, token = UnitClass("player")
        local wanted = data.loaded and data.role == 0 and token == "PALADIN" and not rolePicker.dismissed
        if not wanted then
            picker:Hide()
        elseif not picker:IsShown() and not UnitAffectingCombat("player") then
            picker:Show()
        end
    end
end

-- Tabs: small rounded boxes; the selected one glows ember.
local function Tab(x, width, onClick)
    local tab = CreateFrame("Button", nil, frame)
    tab:SetWidth(width)
    tab:SetHeight(26)
    tab:SetPoint("BOTTOMLEFT", frame, "TOPLEFT", x, PANEL_TOP + 6)
    Box(tab, CELL_FILL, CELL_EDGE, true)
    tab.label = tab:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    tab.label:SetPoint("CENTER", 0, 0)
    tab:SetFontString(tab.label)
    local hover = tab:CreateTexture(nil, "HIGHLIGHT")
    hover:SetTexture(1, 0.6, 0.2, 0.1)
    hover:SetPoint("TOPLEFT", 2, -2)
    hover:SetPoint("BOTTOMRIGHT", -2, 2)
    tab:SetScript("OnClick", onClick)
    return tab
end

local function SelectTab(tab, selected)
    if selected then
        BoxColor(tab, TAB_ON_FILL, TAB_ON_EDGE)
        tab.label:SetTextColor(1, 1, 1)
    else
        BoxColor(tab, CELL_FILL, CELL_EDGE)
        tab.label:SetTextColor(unpack(GOLD))
    end
end

-- Spec tabs over the ability grid: the class's three trees, then General when it has abilities
-- outside them. The talent tree follows the last tree picked.
local specButtons = {}
for index = 1, 4 do
    local button = Tab(GRID_X + (index - 1) * 128, 122, function(self)
        view.spec = self.spec
        if self.spec ~= GENERAL then
            view.tree = self.spec
        end
        ResetScrolls()
        Refresh()
    end)
    button.spec = index
    specButtons[index] = button
end

-- Right panel tabs: your spells, your talents, the specs you have points in.
local listTabs = {}
for index, label in ipairs({ "Spells", "Talents", "Specs" }) do
    local tab = Tab(LIST_X + (index - 1) * (LIST_WIDTH + 3) / 3, LIST_WIDTH / 3 - 3, function(self)
        view.list = self.list
        view.listOffset = 0
        Refresh()
        if EmberforgeClasslessOdds then
            EmberforgeClasslessOdds.ViewChanged()   -- the odds panel shows talents on the Talents tab
        end
    end)
    tab.list = index
    tab:SetText(label)
    listTabs[index] = tab
end

-- Ability grid ------------------------------------------------------------------------------------

-- Dragging and linking. A known ability or talent spell drags from its spellbook entry (the highest rank known,
-- by name) onto the action bars; a passive one has nothing to place. Shift-click links the rank known (else the
-- first) to chat, or a talent as a talent link (its rank owned, Blizzard's: -1 for none).
local function SpellbookSlot(id)
    local name = id and GetSpellInfo(id)
    if not name then
        return nil
    end
    local found
    for slot = 1, 1024 do
        local entry = GetSpellName(slot, BOOKTYPE_SPELL)
        if not entry then
            break
        end
        if entry == name then
            found = slot
        end
    end
    if found and not IsPassiveSpell(found, BOOKTYPE_SPELL) then
        return found
    end
end

local function DragSpell(id)
    local slot = SpellbookSlot(id)
    if slot then
        PickupSpell(slot, BOOKTYPE_SPELL)
    end
    return slot ~= nil
end

local function SpellChatLink(id)
    return (Knows(id) and GetSpellLink(SpellName(id))) or GetSpellLink(id)
end

local function TalentChatLink(talent)
    local name = GetSpellInfo(talent.ranks[1])
    if not name then
        return nil
    end
    local rank = math.min(data.talentRanks[talent.id] or 0, #talent.ranks)
    return string.format("|cff4e96f7|Htalent:%d:%d|h[%s]|h|r", talent.id, rank - 1, name)
end

local function InsertLink(link)
    if link then
        ChatEdit_InsertLink(link)
    end
end

-- The hint under a tooltip: drag (when it would place something) and link.
local function DragHint(id)
    if SpellbookSlot(id) then
        GameTooltip:AddLine("Drag to your action bars. Shift-click to link.", 0.6, 0.6, 0.6, true)
    else
        GameTooltip:AddLine("Shift-click to link.", 0.6, 0.6, 0.6, true)
    end
end

local grid = Panel(frame, GRID_X, GRID_WIDTH)
local cells = {}
local function OnCellEnter(self)
    if not self.ability then
        return
    end
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    -- The rank the Hero knows (its highest, by name: the spellbook's), else the first rank.
    local link = data.known[self.ability.id] and GetSpellLink(SpellName(self.ability.id))
    local known = link and link:match("spell:(%d+)")
    GameTooltip:SetHyperlink("spell:" .. (known or self.ability.id))
    GameTooltip:AddLine((CLASS_NAMES[self.ability.class] or "") .. " - level " .. self.ability.level, 0.7, 0.7, 0.7)
    if data.capstones[self.ability.id] then
        GameTooltip:AddLine("Capstone: rolled at level 60 only, for " .. CapstoneRoles(self.ability.id) .. ".",
            1, 0.5, 0.1, true)
    end
    for _, givers in ipairs(self.ability.requires or {}) do
        local names, met, combo = {}, false, false
        for _, giver in ipairs(givers) do
            if giver == 0 then
                combo = true     -- a finisher's: any ability awarding combo points (the server lists them all)
            else
                names[#names + 1] = SpellName(giver)
                met = met or Knows(giver)
            end
        end
        local text = #names > 0 and ("Requires " .. table.concat(names, " or ")) or "Requires a form no ability gives"
        if combo then
            text = "Requires an ability that awards combo points"
        elseif givers.class then
            local class = CLASS_NAMES[givers.class] or "class"
            text = "Requires " .. (class:find("^[AEIOU]") and "an " or "a ") .. class .. " ability"
            met = NeedMet(givers, self.ability)
        end
        if met then
            GameTooltip:AddLine(text, 0.7, 0.7, 0.7, true)
        else
            GameTooltip:AddLine(text, 1, 0.3, 0.3, true)
        end
    end
    if CanPick(self.ability) then
        GameTooltip:AddLine("Click to choose this ability.", 0.3, 1, 0.3)
    end
    DragHint(self.ability.id)
    GameTooltip:Show()
end

local function OnCellDrag(self)
    if self.ability then
        DragSpell(self.ability.id)
    end
end

local function OnCellClick(self)
    local ability = self.ability
    if not ability then
        return
    end
    if IsModifiedClick("CHATLINK") then
        InsertLink(SpellChatLink(ability.id))
    elseif CanPick(ability) then
        StaticPopup_Show("EMBERFORGE_CLASSLESS_PICK", SpellName(ability.id), nil, ability.id)
    end
end

local function RowHover(button)
    local hover = button:CreateTexture(nil, "HIGHLIGHT")
    hover:SetTexture(1, 0.6, 0.2, 0.08)
    hover:SetPoint("TOPLEFT", 2, -2)
    hover:SetPoint("BOTTOMRIGHT", -2, 2)
end

for index = 1, COLUMNS * ROWS do
    local cell = CreateFrame("Button", nil, grid)
    cell:SetWidth(CELL_WIDTH)
    cell:SetHeight(CELL_HEIGHT)
    local column, row = (index - 1) % COLUMNS, math.floor((index - 1) / COLUMNS)
    cell:SetPoint("TOPLEFT", 14 + column * CELL_STEP_X, -14 - row * CELL_STEP_Y)
    Box(cell, CELL_FILL, CELL_EDGE, true)
    RowHover(cell)
    cell.icon = FramedIcon(cell, 32)
    cell.icon:SetPoint("LEFT", 9, 0)
    cell.name = cell:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
    cell.name:SetPoint("TOPLEFT", cell.icon, "TOPRIGHT", 9, -1)
    cell.name:SetWidth(CELL_WIDTH - 60)
    cell.name:SetHeight(14)
    cell.name:SetJustifyH("LEFT")
    cell.sub = cell:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
    cell.sub:SetPoint("BOTTOMLEFT", cell.icon, "BOTTOMRIGHT", 9, 1)
    cell:SetScript("OnEnter", OnCellEnter)
    cell:SetScript("OnLeave", function() GameTooltip:Hide() end)
    cell:SetScript("OnClick", OnCellClick)
    cell:RegisterForDrag("LeftButton")
    cell:SetScript("OnDragStart", OnCellDrag)
    cells[index] = cell
end
local gridBar = Scrollbar(grid, -14, ROWS * CELL_STEP_Y - 8, "gridOffset")

-- Over the grid where the spec tabs sit for a class: what the Abilities view lists.
local gridTitle = frame:CreateFontString(nil, "ARTWORK", "GameFontNormal")
gridTitle:SetPoint("BOTTOMLEFT", grid, "TOPLEFT", 6, 13)

local empty = grid:CreateFontString(nil, "ARTWORK", "GameFontDisable")
empty:SetPoint("TOP", 0, -40)

-- Talent tree -------------------------------------------------------------------------------------

local tree = Panel(frame, TREE_X, TREE_WIDTH)
local treeTitle = frame:CreateFontString(nil, "ARTWORK", "GameFontNormal")
treeTitle:SetPoint("BOTTOM", tree, "TOP", 0, 13)

-- The art sits on its own layer inside the panel's edge: the spec background, darkened toward the
-- edges, then the prerequisite lines; the talent buttons above it all.
local art = CreateFrame("Frame", nil, tree)
art:SetPoint("TOPLEFT", 3, -3)
art:SetPoint("BOTTOMRIGHT", -3, 3)
local ART_WIDTH, ART_HEIGHT = TREE_WIDTH - 6, PANEL_HEIGHT - 6
local backgrounds = {}
for index, part in ipairs({ { "TopLeft", 0.8, 2 / 3 }, { "TopRight", 0.2, 2 / 3 }, { "BottomLeft", 0.8, 1 / 3 },
    { "BottomRight", 0.2, 1 / 3 } }) do
    local texture = art:CreateTexture(nil, "BACKGROUND")
    texture:SetWidth(ART_WIDTH * part[2])
    texture:SetHeight(ART_HEIGHT * part[3])
    texture.part = part[1]
    backgrounds[index] = texture
end
backgrounds[1]:SetPoint("TOPLEFT")
backgrounds[2]:SetPoint("TOPLEFT", backgrounds[1], "TOPRIGHT")
backgrounds[3]:SetPoint("TOPLEFT", backgrounds[1], "BOTTOMLEFT")
backgrounds[4]:SetPoint("TOPLEFT", backgrounds[1], "BOTTOMRIGHT")
-- For classes the client has no talent trees for (yet).
local treeNote = art:CreateFontString(nil, "OVERLAY", "GameFontDisable")
treeNote:SetPoint("CENTER", 0, 20)
treeNote:SetText("No talent tree yet")
local shade = art:CreateTexture(nil, "BORDER")
shade:SetTexture(ART .. "Shade")
shade:SetAllPoints()

local function TalentLeft(col) return TALENT_X + col * TALENT_STEP_X end
local function TalentTop(row) return -(TALENT_Y + row * TALENT_STEP_Y) end

local talentButtons = {}
local function OnTalentEnter(self)
    local talent = self.talent
    if not talent then
        return
    end
    local rank = data.talentRanks[talent.id] or 0
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:SetHyperlink("spell:" .. talent.ranks[math.max(math.min(rank, #talent.ranks), 1)])
    local ability = data.talentAbilities[talent.id]
    if ability then
        -- Learned as an ability: rolled with the abilities (a capstone at level 60 only), never as a talent.
        local entry = data.abilities[ability]
        GameTooltip:AddLine(rank > 0 and "Known" or "Not known", 1, 0.82, 0)
        if data.capstones[ability] then
            GameTooltip:AddLine("Capstone: learned as an ability, rolled at level 60 only, for "
                .. CapstoneRoles(ability) .. ".", 1, 0.5, 0.1, true)
        else
            GameTooltip:AddLine("Learned as an ability: Wildcard ability rolls from level "
                .. (entry and entry.level or 10) .. ", not talent rolls.", 0.6, 0.6, 0.6, true)
        end
    else
        GameTooltip:AddLine("Rank " .. rank .. "/" .. #talent.ranks, 1, 0.82, 0)
        if rank < #talent.ranks then
            GameTooltip:AddLine("Wildcard grants talents at random from level 10.", 0.6, 0.6, 0.6)
        end
    end
    DragHint(rank > 0 and talent.ranks[1] or nil)
    GameTooltip:Show()
end

local function OnTalentClick(self)
    if self.talent and IsModifiedClick("CHATLINK") then
        InsertLink(TalentChatLink(self.talent))
    end
end

-- A talent owned drags its spell (an active one: one learned as an ability, or a talent that teaches a spell).
local function OnTalentDrag(self)
    if self.talent and (data.talentRanks[self.talent.id] or 0) > 0 then
        DragSpell(self.talent.ranks[1])
    end
end

for row = 1, TALENT_ROWS do
    for column = 1, TALENT_COLUMNS do
        local button = CreateFrame("Button", nil, art)
        button:SetWidth(TALENT_SIZE)
        button:SetHeight(TALENT_SIZE)
        button:SetPoint("TOPLEFT", TalentLeft(column - 1), TalentTop(row - 1))
        button.icon = FramedIcon(button, TALENT_SIZE)
        button.icon:SetPoint("CENTER")
        local badge = button:CreateTexture(nil, "OVERLAY")
        badge:SetTexture(0.02, 0.015, 0.01, 0.9)
        badge:SetWidth(14)
        badge:SetHeight(12)
        badge:SetPoint("BOTTOMRIGHT", 5, -4)
        button.rank = button:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
        button.rank:SetPoint("CENTER", badge, "CENTER", 0, 0)
        local hover = button:CreateTexture(nil, "HIGHLIGHT")
        hover:SetTexture(ART .. "IconGlow")
        hover:SetBlendMode("ADD")
        hover:SetWidth(TALENT_SIZE * 1.9)
        hover:SetHeight(TALENT_SIZE * 1.9)
        hover:SetPoint("CENTER")
        button:SetScript("OnEnter", OnTalentEnter)
        button:SetScript("OnLeave", function() GameTooltip:Hide() end)
        button:SetScript("OnClick", OnTalentClick)
        button:RegisterForDrag("LeftButton")
        button:SetScript("OnDragStart", OnTalentDrag)
        talentButtons[(row - 1) * TALENT_COLUMNS + column] = button
    end
end

-- Prerequisite arrows: lines between the talents and an arrowhead at the talent that needs the
-- other, gold once the prerequisite's rank is owned.
local LIT, UNLIT = { 1, 0.74, 0.3, 1 }, { 0.5, 0.48, 0.45, 0.9 }
local branches, arrowheads = { used = 0 }, { used = 0 }

local function Pooled(pool, layer)
    pool.used = pool.used + 1
    local texture = pool[pool.used]
    if not texture then
        texture = art:CreateTexture(nil, layer)
        pool[pool.used] = texture
    end
    texture:ClearAllPoints()
    texture:Show()
    return texture
end

local function Branch(x1, y1, x2, y2, lit)
    local line = Pooled(branches, "ARTWORK")
    line:SetTexture(unpack(lit and LIT or UNLIT))
    if x1 == x2 then
        line:SetWidth(3)
        line:SetHeight(math.abs(y1 - y2))
        line:SetPoint("TOPLEFT", x1 - 1.5, math.max(y1, y2))
    else
        line:SetWidth(math.abs(x1 - x2))
        line:SetHeight(3)
        line:SetPoint("TOPLEFT", math.min(x1, x2), y1 + 1.5)
    end
end

local function Arrowhead(direction, x, y, lit)
    local arrow = Pooled(arrowheads, "ARTWORK")
    arrow:SetTexture(ART .. (direction == "down" and "ArrowDown" or "ArrowRight"))
    if direction == "left" then
        arrow:SetTexCoord(1, 0, 0, 1)
    else
        arrow:SetTexCoord(0, 1, 0, 1)
    end
    arrow:SetVertexColor(unpack(lit and LIT or UNLIT))
    arrow:SetWidth(14)
    arrow:SetHeight(14)
    arrow:SetPoint("CENTER", art, "TOPLEFT", x, y)
end

local function DrawArrow(from, to)
    local lit = (data.talentRanks[from.id] or 0) >= to.requiresRank
    local half = TALENT_SIZE / 2
    local fromX, fromY = TalentLeft(from.col) + half, TalentTop(from.row) - half
    local toX, toY = TalentLeft(to.col) + half, TalentTop(to.row) - half
    if from.row == to.row then
        local side = to.col > from.col and 1 or -1
        Branch(fromX + side * (half + 3), fromY, toX - side * (half + 8), toY, lit)
        Arrowhead(side > 0 and "right" or "left", toX - side * (half + 7), toY, lit)
    else
        if from.col ~= to.col then
            local side = to.col > from.col and 1 or -1
            Branch(fromX + side * (half + 3), fromY, toX + 1.5 * side, fromY, lit)
            Branch(toX, fromY, toX, toY + half + 8, lit)
        else
            Branch(fromX, fromY - half - 3, toX, toY + half + 8, lit)
        end
        Arrowhead("down", toX, toY + half + 7, lit)
    end
end

-- Your talents (Abilities view), listed over the dark tree panel.
local talentRows = {}
for index = 1, 13 do
    local row = CreateFrame("Button", nil, art)
    row:SetWidth(ART_WIDTH - 20)
    row:SetHeight(32)
    row:SetPoint("TOPLEFT", 10, -12 - (index - 1) * 35)
    Box(row, CELL_FILL, CELL_EDGE, true)
    row.icon = FramedIcon(row, 26)
    row.icon:SetPoint("LEFT", 7, 0)
    row.name = row:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    row.name:SetPoint("LEFT", row.icon, "RIGHT", 9, 0)
    row.name:SetWidth(ART_WIDTH - 70)
    row.name:SetJustifyH("LEFT")
    row:SetScript("OnEnter", OnTalentEnter)
    row:SetScript("OnLeave", function() GameTooltip:Hide() end)
    row:SetScript("OnClick", OnTalentClick)
    row:RegisterForDrag("LeftButton")
    row:SetScript("OnDragStart", OnTalentDrag)
    talentRows[index] = row
end

-- Right panel: search, then your spells, talents or specs -------------------------------------------

local list = Panel(frame, LIST_X, LIST_WIDTH)
local searchBox = CreateFrame("Frame", nil, list)
searchBox:SetHeight(26)
searchBox:SetPoint("TOPLEFT", 10, -10)
searchBox:SetPoint("TOPRIGHT", -10, -10)
Box(searchBox, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
local magnifier = searchBox:CreateTexture(nil, "ARTWORK")
magnifier:SetTexture(ART .. "Search")
magnifier:SetVertexColor(unpack(SUBTEXT))
magnifier:SetWidth(14)
magnifier:SetHeight(14)
magnifier:SetPoint("LEFT", 8, 0)
local search = CreateFrame("EditBox", "EmberforgeClasslessSearch", searchBox)
search:SetPoint("TOPLEFT", 26, 0)
search:SetPoint("BOTTOMRIGHT", -6, 0)
search:SetFontObject(GameFontHighlightSmall)
search:SetAutoFocus(false)
search:SetScript("OnTextChanged", function(self)
    view.search = self:GetText() or ""
    ResetScrolls()
    Refresh()
end)
search:SetScript("OnEscapePressed", search.ClearFocus)
search:SetScript("OnEnterPressed", search.ClearFocus)
local searchHint = search:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
searchHint:SetPoint("LEFT", 0, 0)
searchHint:SetText("Search abilities and talents")

local function OnListEnter(self)
    if self.mySpec then
        SpecUI.Tooltip(self)
    elseif self.talent then
        OnTalentEnter(self)
    else
        OnCellEnter(self)
    end
end

local function OnListClick(self, button)
    if button == "RightButton" then
        SpecUI.Options(self)
        return
    end
    if self.mySpec then
        return
    end
    if self.spec then
        view.class, view.spec, view.tree = self.spec.class, self.spec.order, self.spec.order
        ResetScrolls()
        Refresh()
    elseif self.talent then
        OnTalentClick(self)
    else
        OnCellClick(self)
    end
end

local function OnListDrag(self)
    if self.mySpec or self.spec then
        return
    elseif self.talent then
        OnTalentDrag(self)
    else
        OnCellDrag(self)
    end
end

local listRows = {}
for index = 1, LIST_ROWS do
    local row = CreateFrame("Button", nil, list)
    row:SetWidth(LIST_WIDTH - 36)
    row:SetHeight(LIST_ROW_HEIGHT - 6)
    row:SetPoint("TOPLEFT", 10, -46 - (index - 1) * LIST_ROW_HEIGHT)
    Box(row, CELL_FILL, CELL_EDGE, true)
    RowHover(row)
    row.icon = FramedIcon(row, 26)
    row.icon:SetPoint("LEFT", 7, 0)
    row.name = row:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    row.name:SetPoint("LEFT", row.icon, "RIGHT", 9, 0)
    row.name:SetWidth(LIST_WIDTH - 84)
    row.name:SetJustifyH("LEFT")
    row:SetScript("OnEnter", OnListEnter)
    row:SetScript("OnLeave", function() GameTooltip:Hide() end)
    row:SetScript("OnClick", OnListClick)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row:RegisterForDrag("LeftButton")
    row:SetScript("OnDragStart", OnListDrag)
    -- Locked: a padlock at the right end.
    row.lock = row:CreateTexture(nil, "OVERLAY")
    row.lock:SetTexture(LOCK_ICON)
    row.lock:SetWidth(18)
    row.lock:SetHeight(18)
    row.lock:SetPoint("RIGHT", -8, 0)
    row.lock:Hide()
    -- A spec's icon: click it to choose another and rename the spec.
    row.iconButton = CreateFrame("Button", nil, row)
    row.iconButton:SetAllPoints(row.icon)
    row.iconButton:SetScript("OnClick", function() SpecUI.Picker(row.mySpec) end)
    row.iconButton:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:AddLine("Click to rename this specialization and choose its icon.", 1, 0.82, 0, true)
        GameTooltip:Show()
    end)
    row.iconButton:SetScript("OnLeave", function() GameTooltip:Hide() end)
    row.iconButton:Hide()
    -- A small gear on the icon's bottom right: the spec's options, as a right-click on the row.
    row.gear = CreateFrame("Button", nil, row)
    row.gear:SetWidth(14)
    row.gear:SetHeight(14)
    row.gear:SetPoint("BOTTOMRIGHT", row.icon, "BOTTOMRIGHT", 4, -4)
    row.gear:SetFrameLevel(row.iconButton:GetFrameLevel() + 2)
    row.gear.icon = row.gear:CreateTexture(nil, "OVERLAY")
    row.gear.icon:SetAllPoints()
    row.gear.icon:SetTexture("Interface\\Icons\\INV_Misc_Gear_01")
    row.gear.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    row.gear:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    row.gear:SetScript("OnClick", function() SpecUI.Options(row) end)
    row.gear:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:AddLine("Edit this specialization.", 1, 0.82, 0, true)
        GameTooltip:Show()
    end)
    row.gear:SetScript("OnLeave", function() GameTooltip:Hide() end)
    row.gear:Hide()
    listRows[index] = row
end
local listBar = Scrollbar(list, -46, LIST_ROWS * LIST_ROW_HEIGHT - 6, "listOffset")

local listEmpty = list:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
listEmpty:SetPoint("TOPLEFT", 14, -52)
listEmpty:SetWidth(LIST_WIDTH - 28)
listEmpty:SetJustifyH("LEFT")

-- Footer: the learnable filter and the tome status.
local learnable = CreateFrame("CheckButton", "EmberforgeClasslessLearnable", frame)
learnable:SetWidth(18)
learnable:SetHeight(18)
learnable:SetPoint("BOTTOMLEFT", 26, 22)
Box(learnable, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
learnable:SetCheckedTexture("Interface\\Buttons\\UI-CheckBox-Check")
learnable:SetHighlightTexture(ART .. "RingHover", "ADD")
local learnableText = learnable:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
learnableText:SetPoint("LEFT", learnable, "RIGHT", 8, 0)
learnableText:SetText("Learnable now only")
learnable:SetScript("OnClick", function(self)
    view.learnable = self:GetChecked() and true or false
    ResetScrolls()
    Refresh()
end)

-- Hide locked: the locked abilities and talents left out of the lists. Kept per character.
do
    local hide = CreateFrame("CheckButton", "EmberforgeClasslessHideLocked", frame)
    hide:SetWidth(18)
    hide:SetHeight(18)
    hide:SetPoint("LEFT", learnableText, "RIGHT", 18, 0)
    Box(hide, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    hide:SetCheckedTexture("Interface\\Buttons\\UI-CheckBox-Check")
    hide:SetHighlightTexture(ART .. "RingHover", "ADD")
    local text = hide:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    text:SetPoint("LEFT", hide, "RIGHT", 8, 0)
    text:SetText("Hide locked")
    hide:SetScript("OnClick", function(self)
        EmberforgeClasslessDB.hideLocked = self:GetChecked() and true or false
        ResetScrolls()
        Refresh()
    end)
end

-- Instant rolls: the Wildcard roll opens straight on the prize. Kept per character.
do
    local instant = CreateFrame("CheckButton", "EmberforgeClasslessInstant", frame)
    instant:SetWidth(18)
    instant:SetHeight(18)
    instant:SetPoint("BOTTOMRIGHT", -112, 22)
    Box(instant, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    instant:SetCheckedTexture("Interface\\Buttons\\UI-CheckBox-Check")
    instant:SetHighlightTexture(ART .. "RingHover", "ADD")
    local text = instant:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    text:SetPoint("LEFT", instant, "RIGHT", 8, 0)
    text:SetText("Instant rolls")
    instant:SetScript("OnClick", function(self)
        EmberforgeClasslessDB.instantRolls = self:GetChecked() and true or false
    end)
end

local status = frame:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
status:SetPoint("BOTTOM", 0, 26)
status:SetTextColor(unpack(SUBTEXT))

StaticPopupDialogs["EMBERFORGE_CLASSLESS_PICK"] = {
    text = "Choose %s for your starting abilities?",
    button1 = ACCEPT,
    button2 = CANCEL,
    OnAccept = function(self, spellId)
        Send("PICK," .. spellId)
    end,
    timeout = 0,
    whileDead = true,
    hideOnEscape = true,
}

-- Specializations: the Specs tab's rows, the right-click options, the icon picker ---------------------------------

do
    local function SendSpec(message)
        SendAddonMessage(SPEC_PREFIX, message, "WHISPER", UnitName("player"))
    end

    local function SpecIcon(spec)
        return spec.icon ~= "" and ("Interface\\Icons\\" .. spec.icon) or "Interface\\Icons\\INV_Misc_Book_09"
    end

    local function Thousands(value)
        local text = tostring(value)
        while true do
            local done
            text, done = text:gsub("^(%d+)(%d%d%d)", "%1,%2")
            if done == 0 then
                return text
            end
        end
    end

    function SpecUI.List()
        local list = {}
        if not data.specs.loaded then
            return list
        end
        local search = view.search:lower()
        for index = 0, 13 do
            local spec = data.specs[index]
            if spec and (search == "" or spec.name:lower():find(search, 1, true)) then
                list[#list + 1] = spec
            end
        end
        return list
    end

    function SpecUI.FillRow(row, spec)
        row.icon:SetTexture(SpecIcon(spec))
        row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
        local state
        if spec.index == data.specs.active then
            state = "|cff8dff8aActive|r"
        elseif spec.owned then
            state = spec.used and "|cffdca352Right-click to activate|r"
                or "|cffdca352Empty: built by a prestige in it|r"
        else
            state = "|cff9a8a78Silas Darkmoon: " .. Thousands(spec.price) .. " Emberspark|r"
        end
        row.name:SetText((spec.owned and "|cffffffff" or "|cff9a8a78") .. spec.name .. "|r\n" .. state)
        LightIcon(row.icon, spec.owned)
        if spec.locked then
            row.lock:Show()
        end
        if spec.owned then
            row.iconButton:Show()
        end
        row.gear:Show()
    end

    function SpecUI.Tooltip(row)
        local spec = data.specs[row.mySpec]
        if not spec then
            return
        end
        GameTooltip:SetOwner(row, "ANCHOR_RIGHT")
        GameTooltip:AddLine(spec.name .. "  (Specialization " .. SPEC_NUMERALS[spec.index] .. ")", 1, 0.82, 0)
        if not spec.owned then
            GameTooltip:AddLine("Buy it from Silas Darkmoon, in the Darkmoon window.", 0.8, 0.8, 0.8, true)
        else
            GameTooltip:AddLine(spec.index == data.specs.active and "Your active specialization."
                or "Its own abilities and talents, kept while another is active.", 0.8, 0.8, 0.8, true)
            if spec.locked then
                GameTooltip:AddLine("Locked: its abilities and talents cannot be rerolled, and you cannot prestige "
                    .. "until it is unlocked.", 1, 0.5, 0.3, true)
            end
            GameTooltip:AddLine("Right-click for options; click the icon to rename it.", 0.3, 1, 0.3, true)
        end
        GameTooltip:Show()
    end

    -- The options popup: a small menu at the cursor.
    local menu = CreateFrame("Frame", "EmberforgeClasslessOptions", UIParent)
    menu:SetFrameStrata("FULLSCREEN_DIALOG")
    menu:SetWidth(200)
    menu:EnableMouse(true)
    menu:SetClampedToScreen(true)
    Box(menu, WINDOW_FILL, WINDOW_EDGE, true)
    menu:Hide()
    tinsert(UISpecialFrames, "EmberforgeClasslessOptions")
    menu.title = menu:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    menu.title:SetPoint("TOPLEFT", 12, -10)
    menu.title:SetWidth(176)
    menu.title:SetJustifyH("LEFT")
    menu.buttons = {}
    for index = 1, 4 do
        local button = CreateFrame("Button", nil, menu)
        button:SetWidth(176)
        button:SetHeight(24)
        Box(button, CELL_FILL, CELL_EDGE, true)
        RowHover(button)
        button.label = button:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
        button.label:SetPoint("CENTER", 0, 0)
        button:SetScript("OnClick", function(self)
            menu:Hide()
            if self.action then
                self.action()
            end
        end)
        menu.buttons[index] = button
    end
    frame:HookScript("OnHide", function() menu:Hide() end)

    local function ShowMenu(title, items)
        menu.title:SetText(title)
        local top = 16 + (menu.title:GetStringHeight() or 14)
        for index, button in ipairs(menu.buttons) do
            local item = items[index]
            button:ClearAllPoints()
            button:SetPoint("TOPLEFT", 12, -top - (index - 1) * 27)
            if item then
                button.label:SetText(item[1])
                button.action = item[2]
                button:Show()
            else
                button:Hide()
            end
        end
        menu:SetHeight(top + #items * 27 + 8)
        local x, y = GetCursorPosition()
        local scale = UIParent:GetEffectiveScale()
        menu:ClearAllPoints()
        menu:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", x / scale + 4, y / scale - 4)
        menu:Show()
    end

    function SpecUI.Options(row)
        if row.mySpec then
            local spec = data.specs[row.mySpec]
            if not spec then
                return
            end
            if not spec.owned then
                ShowMenu(spec.name .. "\n|cff9a8a78Buy it from Silas Darkmoon|r", { { CANCEL, nil } })
                return
            end
            local items = {}
            if spec.index ~= data.specs.active then
                if spec.index > 0 and not data.specs.capped then
                    -- Every specialization but the first opens at the level cap (specs.cpp).
                    items[#items + 1] = { "|cff808080Activate  (reach level 60 first)|r", nil }
                else
                    items[#items + 1] = { "Activate", function() SendSpec("ACTIVATE," .. spec.index) end }
                end
            end
            items[#items + 1] = { spec.locked and "Unlock" or "Lock", function()
                SendSpec("LOCK," .. spec.index .. "," .. (spec.locked and 0 or 1))
            end }
            items[#items + 1] = { "Rename / icon", function() SpecUI.Picker(spec.index) end }
            items[#items + 1] = { CANCEL, nil }
            ShowMenu(spec.name, items)
            return
        end
        local kind, id, name
        if row.talent then
            kind, id, name = 1, row.talent.id, SpellName(row.talent.ranks[1])
        elseif row.ability and data.known[row.ability.id] then
            kind, id, name = 0, row.ability.id, SpellName(row.ability.id)
        else
            return
        end
        local locked = data.locks[kind .. "." .. id]
        local active = data.specs[data.specs.active]
        local specLocked = active and active.locked
        local items = {}
        if not locked and not specLocked then
            if kind == 0 and not data.locked then
                -- Before the kit locks: free, the pick comes back.
                items[#items + 1] = { "Unlearn  (free until level " .. data.lockLevel .. ")", function()
                    SendSpec("UNLEARN," .. id)
                end }
            else
                items[#items + 1] = { "Reroll  (1 Eye of Unlearning)", function()
                    if (data.specs.eyes or 0) < 1 then
                        -- No Eyes: say where they come from instead of asking.
                        UIErrorsFrame:AddMessage(NO_EYES, 1, 0.1, 0.1)
                        DEFAULT_CHAT_FRAME:AddMessage("|cffff2020" .. NO_EYES .. "|r")
                        return
                    end
                    StaticPopup_Show("EMBERFORGE_CLASSLESS_REROLL", name, data.specs.eyes, { kind = kind, id = id })
                end }
            end
        end
        items[#items + 1] = { locked and "Unlock" or "Lock", function()
            SendSpec("LOCKENTRY," .. kind .. "," .. id .. "," .. (locked and 0 or 1))
        end }
        items[#items + 1] = { CANCEL, nil }
        ShowMenu(name .. (specLocked and "\n|cffff8040Your specialization is locked|r" or ""), items)
    end

    StaticPopupDialogs["EMBERFORGE_CLASSLESS_REROLL"] = {
        text = "Spend an Eye of Unlearning to reroll %s?\n(You have %d.)",
        button1 = ACCEPT,
        button2 = CANCEL,
        OnAccept = function(_, entry)
            SendSpec("REROLL," .. entry.kind .. "," .. entry.id)
        end,
        timeout = 0,
        whileDead = true,
        hideOnEscape = true,
    }

    -- The icon picker: the macro icons in a grid (the mouse wheel scrolls), and the spec's name.
    local ICON_COLUMNS, ICON_ROWS, ICON_SIZE = 8, 5, 36
    local picker = CreateFrame("Frame", "EmberforgeClasslessSpecIcon", UIParent)
    picker:SetFrameStrata("FULLSCREEN_DIALOG")
    picker:SetWidth(ICON_COLUMNS * (ICON_SIZE + 6) + 30)
    picker:SetHeight(ICON_ROWS * (ICON_SIZE + 6) + 150)
    picker:SetPoint("CENTER")
    picker:EnableMouse(true)
    picker:SetMovable(true)
    picker:RegisterForDrag("LeftButton")
    picker:SetScript("OnDragStart", picker.StartMoving)
    picker:SetScript("OnDragStop", picker.StopMovingOrSizing)
    Box(picker, WINDOW_FILL, WINDOW_EDGE)
    picker:Hide()
    tinsert(UISpecialFrames, "EmberforgeClasslessSpecIcon")
    local pickerTitle = picker:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
    pickerTitle:SetPoint("TOP", 0, -14)
    local nameLabel = picker:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    nameLabel:SetPoint("TOPLEFT", 18, -48)
    nameLabel:SetText("Name")
    local nameBox = CreateFrame("Frame", nil, picker)
    nameBox:SetHeight(26)
    nameBox:SetPoint("TOPLEFT", 60, -42)
    nameBox:SetPoint("TOPRIGHT", -18, -42)
    Box(nameBox, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    local nameEdit = CreateFrame("EditBox", "EmberforgeClasslessSpecName", nameBox)
    nameEdit:SetPoint("TOPLEFT", 8, 0)
    nameEdit:SetPoint("BOTTOMRIGHT", -8, 0)
    nameEdit:SetFontObject(GameFontHighlight)
    nameEdit:SetAutoFocus(false)
    nameEdit:SetMaxLetters(24)
    nameEdit:SetScript("OnEscapePressed", nameEdit.ClearFocus)
    nameEdit:SetScript("OnEnterPressed", nameEdit.ClearFocus)
    local iconCells, chosen, iconOffset = {}, nil, 0
    local function Icons()
        return GetNumMacroIcons and GetNumMacroIcons() or 0
    end
    local function IconName(index)
        local texture = GetMacroIconInfo(index)
        return texture and texture:match("([^\\]+)$") or nil
    end
    local function FillIcons()
        local total = Icons()
        for index, cell in ipairs(iconCells) do
            local icon = iconOffset + index
            local name = icon <= total and IconName(icon)
            cell.iconName = name
            if name then
                cell.texture:SetTexture("Interface\\Icons\\" .. name)
                if chosen ~= nil and name:lower() == chosen:lower() then
                    cell.selected:Show()
                else
                    cell.selected:Hide()
                end
                cell:Show()
            else
                cell:Hide()
            end
        end
    end
    for index = 1, ICON_COLUMNS * ICON_ROWS do
        local cell = CreateFrame("Button", nil, picker)
        cell:SetWidth(ICON_SIZE)
        cell:SetHeight(ICON_SIZE)
        cell:SetPoint("TOPLEFT", 18 + ((index - 1) % ICON_COLUMNS) * (ICON_SIZE + 6),
            -82 - math.floor((index - 1) / ICON_COLUMNS) * (ICON_SIZE + 6))
        cell.texture = cell:CreateTexture(nil, "ARTWORK")
        cell.texture:SetAllPoints()
        cell.selected = cell:CreateTexture(nil, "OVERLAY")
        cell.selected:SetTexture(ART .. "RingSelected")
        cell.selected:SetBlendMode("ADD")
        cell.selected:SetPoint("TOPLEFT", -6, 6)
        cell.selected:SetPoint("BOTTOMRIGHT", 6, -6)
        cell.selected:Hide()
        cell:SetHighlightTexture(ART .. "RingHover", "ADD")
        cell:SetScript("OnClick", function(self)
            chosen = self.iconName
            FillIcons()
        end)
        iconCells[index] = cell
    end
    picker:EnableMouseWheel(true)
    picker:SetScript("OnMouseWheel", function(_, delta)
        local last = math.max(0, math.ceil(Icons() / ICON_COLUMNS) - ICON_ROWS) * ICON_COLUMNS
        iconOffset = math.max(0, math.min(last, iconOffset - delta * ICON_COLUMNS))
        FillIcons()
    end)
    local scrollHint = picker:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
    scrollHint:SetPoint("BOTTOMLEFT", 18, 52)
    scrollHint:SetText("Scroll for more icons")
    local function PickerButton(label, x, onClick)
        local button = CreateFrame("Button", nil, picker)
        button:SetWidth(120)
        button:SetHeight(26)
        button:SetPoint("BOTTOM", x, 16)
        Box(button, CELL_FILL, CELL_EDGE, true)
        RowHover(button)
        button.label = button:CreateFontString(nil, "ARTWORK", "GameFontHighlight")
        button.label:SetPoint("CENTER", 0, 0)
        button.label:SetText(label)
        button:SetScript("OnClick", onClick)
        return button
    end
    PickerButton(OKAY, -66, function()
        local spec = data.specs[picker.spec]
        if spec then
            local name = (nameEdit:GetText() or ""):gsub("[^%w '%-]", "")
            if name ~= spec.name then
                SendSpec("NAME," .. spec.index .. "," .. name)
            end
            if chosen and chosen ~= spec.icon then
                SendSpec("ICON," .. spec.index .. "," .. chosen)
            end
        end
        picker:Hide()
    end)
    PickerButton(CANCEL, 66, function() picker:Hide() end)

    function SpecUI.Picker(index)
        local spec = data.specs[index]
        if not spec or not spec.owned then
            return
        end
        menu:Hide()
        picker.spec = index
        chosen = spec.icon ~= "" and spec.icon or nil
        iconOffset = 0
        pickerTitle:SetText("Specialization " .. SPEC_NUMERALS[index])
        nameEdit:SetText(spec.name)
        FillIcons()
        picker:Show()
    end

    function SpecUI.OnMessage(message)
        local kind, body = message:match("^([^,]+),?(.*)$")
        if kind == "P" then
            local active, eyes, capped = body:match("^(%d+),(%d+),?(%d*)")
            data.specs.active, data.specs.eyes = tonumber(active) or 0, tonumber(eyes) or 0
            data.specs.capped = capped == "1"
        elseif kind == "S" then
            local index, owned, locked, used, price, icon, name =
                body:match("^(%d+),(%d+),(%d+),(%d+),(%d+),([^,]*),(.*)$")
            index = tonumber(index)
            if index then
                data.specs[index] = { index = index, owned = owned == "1", locked = locked == "1", used = used == "1",
                    price = tonumber(price) or 0, icon = icon or "", name = name or "" }
            end
        elseif kind == "L0" then
            wipe(data.locks)
        elseif kind == "L" then
            for lock in body:gmatch("[^;]+") do
                data.locks[lock] = true
            end
        elseif kind == "PE" then
            data.specs.loaded = true
            Refresh()
        end
    end
end

-- Refresh -------------------------------------------------------------------------------------------

local function RefreshClassRow()
    for _, button in ipairs(classButtons) do
        if button.id == view.class and view.search == "" then
            button.glow:Show()
            button.label:SetTextColor(unpack(GOLD))
        else
            button.glow:Hide()
            button.label:SetTextColor(0.9, 0.9, 0.9)
        end
    end
end

local function RefreshSpecs()
    local trees = TREES[view.class]
    for index, button in ipairs(specButtons) do
        if not trees or view.search ~= "" or (index == GENERAL and not HasGeneral(view.class))
            or (index ~= GENERAL and (not trees[index] or not SpecHasContent(view.class, index))) then
            button:Hide()
        else
            button:SetText(index == GENERAL and "General" or trees[index][1])
            SelectTab(button, button.spec == view.spec)
            button:Show()
        end
    end
    for _, tab in ipairs(listTabs) do
        SelectTab(tab, tab.list == view.list)
    end
end

local function RefreshGrid()
    local abilities = GridAbilities()
    local offset = UpdateScrollbar(gridBar, math.ceil(#abilities / COLUMNS), ROWS) * COLUMNS
    local level = UnitLevel("player")
    for index, cell in ipairs(cells) do
        local ability = abilities[offset + index]
        cell.ability = ability
        if ability then
            local known = data.known[ability.id]
            cell.icon:SetTexture(SpellIcon(ability.id))
            LightIcon(cell.icon, known, not known and ability.level <= level and CELL_EDGE or nil)
            cell.name:SetText(SpellName(ability.id))
            if view.class == YOUR_ABILITIES and view.search == "" then
                cell.sub:SetText(CLASS_NAMES[ability.class] or "")
                cell.sub:SetTextColor(unpack(SUBTEXT))
            elseif known then
                cell.sub:SetText("Known")
                cell.sub:SetTextColor(1, 0.82, 0)
            elseif CanPick(ability) then
                cell.sub:SetText("Click to choose")
                cell.sub:SetTextColor(1, 0.55, 0.12)
            else
                cell.sub:SetText("Level " .. ability.level)
                if ability.level > level then
                    cell.sub:SetTextColor(0.9, 0.25, 0.2)
                else
                    cell.sub:SetTextColor(unpack(SUBTEXT))
                end
            end
            BoxColor(cell, CELL_FILL, known and KNOWN_EDGE or CELL_EDGE)
            cell:Show()
        else
            cell:Hide()
        end
    end

    if view.search ~= "" then
        gridTitle:SetText("Search results  |cffffffff" .. #abilities .. "|r")
    elseif view.class == YOUR_ABILITIES then
        gridTitle:SetText("Your Abilities  |cffffffff" .. #abilities .. "|r")
    else
        gridTitle:SetText("")
    end
    if not data.loaded then
        empty:SetText("Loading abilities...")
    elseif #abilities == 0 then
        empty:SetText(view.search ~= "" and "No ability matches your search."
            or view.class == YOUR_ABILITIES and "You know no abilities yet." or "No abilities here.")
    else
        empty:SetText("")
    end
end

local function RefreshTree()
    for _, button in ipairs(talentButtons) do
        button.talent = nil
        button:Hide()
    end
    for _, row in ipairs(talentRows) do
        row.talent = nil
        row:Hide()
    end
    for _, pool in ipairs({ branches, arrowheads }) do
        for index = 1, pool.used do
            pool[index]:Hide()
        end
        pool.used = 0
    end

    treeNote:Hide()
    if view.class == YOUR_ABILITIES or view.search ~= "" then
        for _, texture in ipairs(backgrounds) do
            texture:SetTexture(nil)
        end
        -- Searching: every class's talents that match (held ones lit); else yours, each counted once.
        local searching = view.search ~= ""
        local owned = searching and SearchTalents(view.search:lower()) or OwnedTalents()
        treeTitle:SetText((searching and "Matching Talents" or "Your Talents") .. "  |cffffffff" .. #owned .. "|r")
        for index, row in ipairs(talentRows) do
            local talent = owned[index]
            if talent then
                local rank = data.talentRanks[talent.id] or 0
                row.talent = talent
                row.icon:SetTexture(SpellIcon(talent.ranks[1]))
                LightIcon(row.icon, rank > 0)
                local text = SpellName(talent.ranks[1]) .. "  " .. rank .. "/" .. #talent.ranks
                if index == #talentRows and #owned > index then
                    text = "+" .. (#owned - index + 1) .. " more"
                end
                row.name:SetText(text)
                row:Show()
            end
        end
        return
    end

    local trees = TREES[view.class]
    local tab = data.trees[view.class] and data.trees[view.class][view.tree]
    local info = trees and trees[view.tree]
    for _, texture in ipairs(backgrounds) do
        texture:SetTexture(info and info[2] and ("Interface\\TalentFrame\\" .. info[2] .. "-" .. texture.part)
            or nil)
    end
    local byId = {}
    for _, talent in ipairs(tab and data.talents[tab] or {}) do
        byId[talent.id] = talent
        local rank = data.talentRanks[talent.id] or 0
        local button = talentButtons[talent.row * TALENT_COLUMNS + talent.col + 1]
        if button then
            button.talent = talent
            button.icon:SetTexture(SpellIcon(talent.ranks[math.max(math.min(rank, #talent.ranks), 1)]))
            LightIcon(button.icon, rank > 0)
            button.rank:SetText(rank)
            if rank == #talent.ranks then
                button.rank:SetTextColor(1, 0.82, 0)
            elseif rank > 0 then
                button.rank:SetTextColor(0.4, 1, 0.4)
            else
                button.rank:SetTextColor(0.8, 0.8, 0.8)
            end
            button:Show()
        end
    end
    for _, talent in pairs(byId) do
        if byId[talent.requires] then
            DrawArrow(byId[talent.requires], talent)
        end
    end
    if info and not info[2] and not tab then
        treeNote:Show()
    end
    local points = TreePoints(tab)
    treeTitle:SetText(info and (info[1] .. "  |cffffffff" .. points .. (points == 1 and " talent" or " talents")
        .. "|r") or "")
end

local function RefreshList()
    local entries, emptyText
    if view.list == TALENTS then
        local search = view.search ~= "" and view.search:lower() or nil
        entries, emptyText = OwnedTalents(search), search and "No talent of yours matches your search."
            or "No talents yet. Wildcard rolls them from level 10."
    elseif view.list == SPECS then
        entries, emptyText = SpecUI.List(), "Loading your specializations..."
    else
        entries, emptyText = KnownAbilities(), "You know no abilities yet."
    end
    local offset = UpdateScrollbar(listBar, #entries, LIST_ROWS)
    listEmpty:SetText(#entries == 0 and data.loaded and emptyText or "")
    for index, row in ipairs(listRows) do
        local entry = entries[offset + index]
        row.ability, row.talent, row.spec, row.mySpec = nil, nil, nil, nil
        row.lock:Hide()
        row.iconButton:Hide()
        row.gear:Hide()
        if entry then
            if view.list == TALENTS then
                row.talent = entry
                row.icon:SetTexture(SpellIcon(entry.ranks[1]))
                row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
                row.name:SetText(SpellName(entry.ranks[1]) .. "  |cffdca352" .. data.talentRanks[entry.id] .. "/"
                    .. #entry.ranks .. "|r")
            elseif view.list == SPECS then
                row.mySpec = entry.index
                SpecUI.FillRow(row, entry)
            else
                row.ability = entry
                row.icon:SetTexture(SpellIcon(entry.id))
                row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
                row.name:SetText(SpellName(entry.id))
            end
            if view.list ~= SPECS then
                LightIcon(row.icon, true)
                if data.locks[(view.list == TALENTS and "1." or "0.") .. (row.talent and row.talent.id
                    or entry.id)] then
                    row.lock:Show()
                end
            end
            row:Show()
        else
            row:Hide()
        end
    end
    if view.search == "" then
        searchHint:Show()
    else
        searchHint:Hide()
    end
end

local function RefreshStatus()
    if Picking() then
        status:SetText(EMBER .. "Titan Tome of Selection:|r choose " .. data.picks .. " more "
            .. (data.picks == 1 and "ability" or "abilities")
            .. " - your abilities lock at level " .. data.lockLevel)
    elseif not data.locked then
        status:SetText("Reroll with the Tome of Randomization or choose with the Tome of Selection until level "
            .. data.lockLevel)
    elseif data.role == 0 then
        status:SetText(EMBER .. "Choose your role|r under the classes: Melee, Ranged, Healer or Tank")
    else
        status:SetText("")
    end
end

function Refresh()
    if not frame:IsShown() then
        return
    end
    if view.class == nil then
        view.class = next(data.known) and not Picking() and YOUR_ABILITIES or CLASSES[1].id
    end
    RefreshClassRow()
    roleRow.Refresh()
    RefreshSpecs()
    RefreshGrid()
    RefreshTree()
    RefreshList()
    RefreshStatus()
end

frame:SetScript("OnShow", function(self)
    -- Fit small screens (4:3 has about 1024 units across).
    local width, height = UIParent:GetWidth(), UIParent:GetHeight()
    if width and height then
        self:SetScale(math.min(1, (width - 20) / WIDTH, (height - 20) / HEIGHT))
    end
    SendAddonMessage(SPEC_PREFIX, "LIST", "WHISPER", UnitName("player"))
    if not data.loaded and not data.loading then
        data.loading = true
        Send("LIST")
    end
    EmberforgeClasslessInstant:SetChecked(EmberforgeClasslessDB and EmberforgeClasslessDB.instantRolls)
    EmberforgeClasslessHideLocked:SetChecked(EmberforgeClasslessDB and EmberforgeClasslessDB.hideLocked)
    Refresh()
end)

function EmberforgeClassless_Toggle()
    if frame:IsShown() then
        frame:Hide()
    else
        frame:Show()
    end
end

-- Wildcard roll: each level-up ability or talent is rolled on screen. A die drops in, shakes as ember
-- cracks spread through it and bursts; out of the flash the track opens between two gryphons, and
-- the icons race through the gold selector until they slow onto the prize. Then a light burst,
-- sparks and the prize's name; the shards then fly back together into the die as the track closes
-- around it, the die fades away and the rest follows. Several rolls from one level-up play one after
-- another; Skip lands at once.
--
-- In a function of its own: the main chunk would pass Lua's limit of 200 locals.
local function CreateRoll()
    local SLOT_STEP, SLOT_COUNT, WINNER_SLOT, START_SLOT = 52, 48, 42, 5
    local ICON_SIZE, REEL_WIDTH, BAR_HEIGHT = 44, 9 * 52, 62
    local DIE_SIZE = 84
    -- Timeline (seconds): the die pops in, shakes and shatters; the track opens; the reel spins.
    -- From the start: the die pops in by POP, bursts at SHATTER; the track opens from OPEN to OPENED;
    -- the reel lands at LANDED. From the landing: the shards gather and the track closes (REBUILD to
    -- FORMED), the die fades out by GONE, then the title and the name by DONE and the next roll (if
    -- any) starts. Instant rolls (a setting in the window) open already on the prize, all quicker.
    local TIMELINES = {
        full = { POP = 0.25, SHATTER = 1.05, OPEN = 1.1, OPENED = 1.65, LANDED = 6.4,
            REBUILD = 1.4, FORMED = 1.95, GONE = 2.9, DONE = 3.6 },
        instant = { POP = 0.1, SHATTER = 0.3, OPEN = 0.3, OPENED = 0.5, LANDED = 0.5,
            REBUILD = 0.9, FORMED = 1.2, GONE = 1.65, DONE = 2.05 },
    }
    local T = TIMELINES.full

    -- The screen is left as it is behind the roll (no dimming: it got in the way).
    local function Dim() end

    local reveal = CreateFrame("Frame", "EmberforgeClasslessReveal", UIParent)
    reveal:SetWidth(700)
    reveal:SetHeight(250)
    reveal:SetPoint("TOP", 0, -140)
    reveal:SetFrameStrata("DIALOG")
    reveal:SetFrameLevel(20)
    reveal:SetToplevel(true)
    reveal:EnableMouse(false)           -- only Skip takes clicks: the camera still turns behind the roll
    reveal:Hide()

    local heading = CreateFrame("Frame", nil, reveal)
    heading:SetAllPoints()
    local revealTitle = heading:CreateFontString(nil, "ARTWORK", "GameFontNormalHuge")
    revealTitle:SetFont("Fonts\\MORPHEUS.TTF", 24, "OUTLINE")
    revealTitle:SetShadowOffset(2, -2)
    revealTitle:SetTextColor(unpack(GOLD))
    revealTitle:SetPoint("TOP", 0, -2)
    local revealKind = heading:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    revealKind:SetShadowOffset(1, -1)
    revealKind:SetTextColor(unpack(SUBTEXT))
    revealKind:SetPoint("TOP", 0, -32)

    -- The track: a dark bar with a gryphon at each end, opened from the middle.
    local TRACK_Y = -92
    local bar = CreateFrame("Frame", nil, reveal)
    bar:SetHeight(BAR_HEIGHT)
    bar:SetWidth(REEL_WIDTH + 18)
    bar:SetPoint("CENTER", reveal, "TOP", 0, TRACK_Y)
    Box(bar, { 0.02, 0.014, 0.011, 0.92 }, PANEL_EDGE, true)
    -- The gryphons sit above the reel and its end fades (their frame is raised below, once the
    -- reel's frames exist), hiding where the icons fade out.
    local capFrame = CreateFrame("Frame", nil, bar)
    capFrame:SetAllPoints()
    local caps = {}
    for index, side in ipairs({ "LEFT", "RIGHT" }) do
        local cap = capFrame:CreateTexture(nil, "OVERLAY")
        cap:SetTexture("Interface\\MainMenuBar\\UI-MainMenuBar-EndCap-Human")
        cap:SetWidth(100)
        cap:SetHeight(100)
        if index == 2 then
            cap:SetTexCoord(1, 0, 0, 1)
            cap:SetPoint("BOTTOMLEFT", bar, "BOTTOMRIGHT", -42, -22)
        else
            cap:SetPoint("BOTTOMRIGHT", bar, "BOTTOMLEFT", 42, -22)
        end
        caps[index] = cap
    end

    -- The reel: a strip of icons in a scroll frame (it clips its child) as wide as the opened track.
    local reel = CreateFrame("ScrollFrame", nil, bar)
    reel:EnableMouse(false)
    reel:EnableMouseWheel(false)
    reel:SetWidth(REEL_WIDTH)
    reel:SetHeight(BAR_HEIGHT - 6)
    reel:SetPoint("CENTER")
    local strip = CreateFrame("Frame", nil, reel)
    strip:SetWidth(SLOT_COUNT * SLOT_STEP)
    strip:SetHeight(BAR_HEIGHT - 6)
    reel:SetScrollChild(strip)

    local slots = {}
    for index = 1, SLOT_COUNT do
        local slot = CreateFrame("Frame", nil, strip)
        slot:SetWidth(SLOT_STEP)
        slot:SetHeight(BAR_HEIGHT - 6)
        slot:SetPoint("LEFT", (index - 1) * SLOT_STEP, 0)
        slot.icon = FramedIcon(slot, ICON_SIZE)
        slot.icon:SetPoint("CENTER", 0, 2)
        -- The class color under each icon, like a loot rarity stripe.
        slot.stripe = slot:CreateTexture(nil, "ARTWORK")
        slot.stripe:SetWidth(ICON_SIZE - 6)
        slot.stripe:SetHeight(3)
        slot.stripe:SetPoint("TOP", slot.icon, "BOTTOM", 0, -2)
        slots[index] = slot
    end

    -- Over the reel: dark fades at both ends, the gold selector, the burst and sparks.
    local overlay = CreateFrame("Frame", nil, bar)
    overlay:SetAllPoints(reel)
    overlay:SetFrameLevel((reel:GetFrameLevel() or 0) + 5)
    local fades = {}
    for index, side in ipairs({ "LEFT", "RIGHT" }) do
        local fade = overlay:CreateTexture(nil, "BACKGROUND")
        fade:SetTexture(1, 1, 1, 1)
        fade:SetWidth(90)
        fade:SetPoint("TOP" .. side)
        fade:SetPoint("BOTTOM" .. side)
        local dark, clear = { 0.02, 0.014, 0.011, 1 }, { 0.02, 0.014, 0.011, 0 }
        local from, to = side == "LEFT" and dark or clear, side == "LEFT" and clear or dark
        fade:SetGradientAlpha("HORIZONTAL", from[1], from[2], from[3], from[4], to[1], to[2], to[3], to[4])
        fades[index] = fade
    end
    -- On the bar itself, so the light shines from behind the icons.
    local burst = bar:CreateTexture(nil, "ARTWORK")
    burst:SetTexture(ART .. "Rays")
    burst:SetBlendMode("ADD")
    burst:SetWidth(240)
    burst:SetHeight(240)
    burst:SetPoint("CENTER", 0, 2)
    burst:Hide()
    local selectorGlow = overlay:CreateTexture(nil, "ARTWORK")
    selectorGlow:SetTexture(ART .. "IconGlow")
    selectorGlow:SetBlendMode("ADD")
    selectorGlow:SetWidth(ICON_SIZE * 2)
    selectorGlow:SetHeight(ICON_SIZE * 2)
    selectorGlow:SetPoint("CENTER", 0, 2)
    local selector = overlay:CreateTexture(nil, "OVERLAY")
    selector:SetTexture(ART .. "IconFrame")
    selector:SetVertexColor(1, 0.8, 0.35)
    selector:SetWidth(ICON_SIZE * 1.3)
    selector:SetHeight(ICON_SIZE * 1.3)
    selector:SetPoint("CENTER", 0, 2)
    capFrame:SetFrameLevel((overlay:GetFrameLevel() or 0) + 2)
    local sparks = {}
    for index = 1, 20 do
        local spark = overlay:CreateTexture(nil, "OVERLAY")
        spark:SetTexture(ART .. "Spark")
        spark:SetBlendMode("ADD")
        spark:Hide()
        sparks[index] = spark
    end
    -- Embers drifting up off the track while it spins.
    local embers = {}
    for index = 1, 16 do
        local ember = overlay:CreateTexture(nil, "OVERLAY")
        ember:SetTexture(ART .. "Spark")
        ember:SetBlendMode("ADD")
        ember:Hide()
        embers[index] = ember
    end
    -- The landing shockwave, in the prize's class color.
    local shockwave = overlay:CreateTexture(nil, "OVERLAY")
    shockwave:SetTexture(ART .. "RingSelected")
    shockwave:SetBlendMode("ADD")
    shockwave:SetPoint("CENTER", 0, 2)
    shockwave:Hide()

    -- The die, its cracks, its shards and the flash, centered where the track opens.
    local dieFrame = CreateFrame("Frame", nil, reveal)
    dieFrame:SetWidth(1)
    dieFrame:SetHeight(1)
    dieFrame:SetPoint("CENTER", reveal, "TOP", 0, TRACK_Y)
    dieFrame:SetFrameLevel((overlay:GetFrameLevel() or 0) + 5)
    local dieGlow = dieFrame:CreateTexture(nil, "BACKGROUND")
    dieGlow:SetTexture(ART .. "Spark")
    dieGlow:SetBlendMode("ADD")
    dieGlow:SetPoint("CENTER")
    local die = dieFrame:CreateTexture(nil, "ARTWORK")
    die:SetTexture(ART .. "Die")
    local dieCracks = dieFrame:CreateTexture(nil, "OVERLAY")
    dieCracks:SetTexture(ART .. "DieCracks")
    dieCracks:SetBlendMode("ADD")
    local shards = {}
    for index = 1, 6 do
        local piece = dieFrame:CreateTexture(nil, "ARTWORK")
        piece:SetTexture(ART .. "DieShard" .. index)
        piece:SetWidth(DIE_SIZE)
        piece:SetHeight(DIE_SIZE)
        -- Each piece flies out from the middle of its wedge.
        piece.angle = math.rad(-45 + 60 * (index - 1))
        shards[index] = piece
    end
    local flash = dieFrame:CreateTexture(nil, "OVERLAY")
    flash:SetTexture(ART .. "Spark")
    flash:SetBlendMode("ADD")
    flash:SetPoint("CENTER")

    -- The prize's name and the answer buttons.
    local result = CreateFrame("Frame", nil, reveal)
    result:SetAllPoints()
    local revealName = result:CreateFontString(nil, "ARTWORK", "GameFontHighlightLarge")
    revealName:SetFont("Fonts\\FRIZQT__.TTF", 18, "OUTLINE")
    revealName:SetPoint("TOP", bar, "BOTTOM", 0, -16)
    local revealNote = result:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    revealNote:SetShadowOffset(1, -1)
    revealNote:SetTextColor(unpack(SUBTEXT))
    revealNote:SetPoint("TOP", revealName, "BOTTOM", 0, -5)

    local skip = CreateFrame("Button", nil, reveal)
    skip:SetWidth(50)
    skip:SetHeight(18)
    skip:SetPoint("LEFT", bar, "RIGHT", 70, 0)
    skip.label = skip:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
    skip.label:SetPoint("LEFT")
    skip:SetFontString(skip.label)
    skip:SetText("Skip")

    local function ClassColor(class)
        local info = CLASS_INFO[class]
        if info and info.color then
            return unpack(info.color)
        end
        local color = RAID_CLASS_COLORS and RAID_CLASS_COLORS[CLASS_TOKENS[class] or ""]
        if color then
            return color.r, color.g, color.b
        end
        return 0.86, 0.64, 0.32
    end

    local function TalentClass(talentId)
        local talent = data.talentById[talentId]
        for class, tabs in pairs(data.trees) do
            for order, tab in pairs(tabs) do
                if talent and tab == talent.tab then
                    return class, order, talent
                end
            end
        end
    end

    -- What a reel slot shows: a random ability or talent (a capstone's roll: the role's capstones only), or the prize.
    local function RandomEntry(isTalent, capstone)
        local pool = {}
        if capstone then
            for id, roles in pairs(data.capstones) do
                if data.abilities[id] and (data.role == 0 or HasRole(roles, data.role)) then
                    pool[#pool + 1] = id
                end
            end
            if #pool > 0 then
                local ability = data.abilities[pool[math.random(#pool)]]
                return ability.id, ability.class
            end
        elseif isTalent then
            for id in pairs(data.talentById) do
                pool[#pool + 1] = id
            end
            if #pool > 0 then
                local id = pool[math.random(#pool)]
                return data.talentById[id].ranks[1], (TalentClass(id))
            end
        else
            for id in pairs(data.abilities) do
                pool[#pool + 1] = id
            end
            if #pool > 0 then
                local ability = data.abilities[pool[math.random(#pool)]]
                return ability.id, ability.class
            end
        end
    end

    local function FillSlot(slot, spell, class, lit)
        slot.icon:SetTexture(SpellIcon(spell))
        LightIcon(slot.icon, lit)
        slot.icon:SetDesaturated(false)
        slot.icon:SetVertexColor(1, 1, 1)
        slot.stripe:SetTexture(ClassColor(class))
    end

    -- Spins a texture about its center (3.3.5 has no SetRotation: rotate the texture coordinates).
    local function Rotate(texture, angle)
        local c, s = math.cos(angle), math.sin(angle)
        local function At(x, y)
            return 0.5 + (x - 0.5) * c - (y - 0.5) * s, 0.5 + (x - 0.5) * s + (y - 0.5) * c
        end
        local ulx, uly = At(0, 0)
        local llx, lly = At(0, 1)
        local urx, ury = At(1, 0)
        local lrx, lry = At(1, 1)
        texture:SetTexCoord(ulx, uly, llx, lly, urx, ury, lrx, lry)
    end

    local function Play(sound)
        if PlaySound then
            PlaySound(sound)
        end
    end

    local function Clamp(x)
        return math.max(0, math.min(1, x))
    end

    local function BackOut(x)
        local c1 = 1.4
        return 1 + (c1 + 1) * (x - 1) ^ 3 + c1 * (x - 1) ^ 2
    end

    local function Square(texture, size)
        texture:SetWidth(math.max(1, size))
        texture:SetHeight(math.max(1, size))
    end

    -- Opens the track to a fraction of its width (the gryphons ride its ends).
    local function OpenTrack(fraction)
        local width = math.max(1, REEL_WIDTH * fraction)
        bar:SetWidth(width + 18)
        reel:SetWidth(width)
        bar:SetAlpha(Clamp(fraction * 3))
        for _, fade in ipairs(fades) do
            fade:SetWidth(math.min(90, width / 3))
        end
        return width
    end

    -- Scrolls so the strip point center sits under the selector.
    local function ScrollTo(center, width)
        reel:SetHorizontalScroll(center - width / 2)
    end

    local function StartCenter()
        return (START_SLOT - 0.5) * SLOT_STEP
    end

    local function HideDie()
        for _, texture in ipairs({ die, dieCracks, dieGlow, flash }) do
            texture:Hide()
        end
        for _, piece in ipairs(shards) do
            piece:Hide()
        end
    end

    local Finish, AnimateDie

    local function Embers(elapsed, width)
        for _, ember in ipairs(embers) do
            if ember.life then
                ember.life = ember.life - elapsed
                ember.y = ember.y + ember.vy * elapsed
                ember.x = ember.x + math.sin(ember.life * 3 + ember.phase) * 8 * elapsed
                ember:ClearAllPoints()
                ember:SetPoint("CENTER", overlay, "CENTER", ember.x, ember.y)
                ember:SetAlpha(Clamp(ember.life / ember.span * 2) * Clamp((ember.span - ember.life) * 4) * 0.8)
                if ember.life <= 0 then
                    ember.life = nil
                    ember:Hide()
                end
            elseif width > 40 and math.random() < elapsed * 6 then
                ember.span = 1.2 + math.random() * 0.9
                ember.life, ember.phase = ember.span, math.random() * 6
                ember.x, ember.y = (math.random() - 0.5) * width, -BAR_HEIGHT / 2 + 4
                ember.vy = 22 + math.random() * 30
                Square(ember, 4 + math.random() * 5)
                ember:Show()
            end
        end
    end

    -- The selector jumps a little on every icon that passes under it.
    local function Pulse(self, elapsed)
        self.pulse = math.max(0, (self.pulse or 0) - elapsed * 6)
        Square(selector, ICON_SIZE * 1.3 * (1 + 0.1 * self.pulse))
        selectorGlow:SetAlpha(0.55 + 0.45 * self.pulse)
    end

    -- After the prize is shown the shards fly back together, the die re-forms with a flash and
    -- the cracks heal, then it swells a little and fades away.
    local function RebuildDie(self, t)
        if t < T.REBUILD or self.rebuilt == "gone" then
            return
        end
        if t < T.FORMED then
            local gather = ((t - T.REBUILD) / (T.FORMED - T.REBUILD)) ^ 2
            for _, piece in ipairs(shards) do
                local distance = 170 * (1 - gather)
                piece:ClearAllPoints()
                piece:SetPoint("CENTER", math.cos(piece.angle) * distance, -math.sin(piece.angle) * distance)
                Rotate(piece, (piece.spin or 3) * (1 - gather) * 0.8)
                Square(piece, DIE_SIZE)
                piece:SetAlpha(Clamp((t - T.REBUILD) / 0.2))
                piece:Show()
            end
            return
        end
        if not self.rebuilt then
            self.rebuilt = "formed"
            for _, piece in ipairs(shards) do
                piece:Hide()
            end
            for _, texture in ipairs({ die, dieCracks, dieGlow, flash }) do
                texture:ClearAllPoints()
                texture:SetPoint("CENTER")
                texture:Show()
            end
            Rotate(die, 0)
            Rotate(dieCracks, 0)
            Play("igMainMenuClose")
        end
        local since = t - T.FORMED
        local fade = Clamp((since - 0.35) / (T.GONE - T.FORMED - 0.35))
        Square(die, DIE_SIZE * (1 + 0.06 * fade))
        Square(dieCracks, DIE_SIZE * (1 + 0.06 * fade))
        Square(dieGlow, DIE_SIZE * (1.8 + 0.6 * fade))
        die:SetAlpha(1 - fade)
        dieCracks:SetAlpha(Clamp(1 - since / 0.4) * (1 - fade))
        dieGlow:SetAlpha(0.8 * (1 - fade))
        Square(flash, 70 + since * 320)
        flash:SetAlpha(Clamp(1 - since / 0.3))
        if t >= T.GONE then
            self.rebuilt = "gone"
            HideDie()
        end
    end

    local function Celebrate(self, elapsed)
        self.time = self.time + elapsed
        local t = self.time
        -- An instant roll lands while the shards are still flying.
        self.clock = self.clock + elapsed
        if self.shattered and self.clock < T.SHATTER + 0.7 and t < T.REBUILD then
            AnimateDie(self, self.clock)
        end
        Embers(elapsed, t < T.REBUILD and REEL_WIDTH or 0)
        Pulse(self, elapsed)
        RebuildDie(self, t)
        -- The track closes into the middle as the die re-forms, the prize last to go.
        local closing = Clamp((t - T.REBUILD) / (T.FORMED - T.REBUILD))
        local width = OpenTrack(1 - closing ^ 2)
        ScrollTo(self.target, width)
        if closing >= 1 then
            bar:SetAlpha(0)
        end
        -- A jolt as it lands, and the shockwave.
        bar:ClearAllPoints()
        bar:SetPoint("CENTER", reveal, "TOP", 0, TRACK_Y + 5 * (1 - Clamp(t / 0.35)) * math.sin(t * 45))
        local wave = Clamp(t / 0.6)
        Square(shockwave, 60 + 260 * (1 - (1 - wave) ^ 2))
        shockwave:SetAlpha(1 - wave)
        Rotate(burst, t * 0.35)
        burst:SetAlpha(Clamp(t * 4) * (0.75 + 0.25 * math.sin(t * 3)) * (1 - closing))
        selectorGlow:SetAlpha(0.7 + 0.3 * math.sin(t * 4))
        -- Once the die is gone the title and the name fade too; then the next roll.
        local out = Clamp((t - T.GONE) / (T.DONE - T.GONE))
        heading:SetAlpha(1 - out)
        result:SetAlpha(Clamp(t * 3) * (1 - out))
        if out > 0 and GameTooltip:IsOwned(reveal) then
            GameTooltip:Hide()
        end
        if out >= 1 then
            Finish()
            return
        end
        for _, spark in ipairs(sparks) do
            if spark.life then
                spark.life = spark.life - elapsed
                if spark.life <= 0 then
                    spark.life = nil
                    spark:Hide()
                else
                    spark.vy = spark.vy - 160 * elapsed
                    spark.x, spark.y = spark.x + spark.vx * elapsed, spark.y + spark.vy * elapsed
                    spark:ClearAllPoints()
                    spark:SetPoint("CENTER", overlay, "CENTER", spark.x, spark.y)
                    spark:SetAlpha(Clamp(spark.life * 2))
                end
            end
        end
    end

    local function Land(self)
        local current = reveals[1]
        self.spinning = false
        if self.shattered and self.clock < T.SHATTER + 0.7 then
            die:Hide()
            dieCracks:Hide()
            dieGlow:Hide()
        else
            HideDie()
        end
        local width = OpenTrack(1)
        heading:SetAlpha(1)
        ScrollTo(self.target, width)
        FillSlot(slots[WINNER_SLOT], current.spell, current.class, true)
        local r, g, b = ClassColor(current.class)
        revealName:SetText(SpellName(current.spell))
        revealName:SetTextColor(r, g, b)
        burst:SetVertexColor((r + 1) / 2, (g + 0.82) / 2, (b + 0.4) / 2)
        shockwave:SetVertexColor(r, g, b)
        shockwave:Show()
        self.pulse = 1
        local note = (CLASS_NAMES[current.class] or "")
        if current.tree then
            note = note .. "  -  " .. current.tree
        end
        if current.talent then
            note = note .. "  -  Rank " .. current.rank .. "/" .. current.maxRank
        end
        revealNote:SetText(note)
        skip:Hide()
        burst:Show()
        for _, spark in ipairs(sparks) do
            local angle, speed = math.random() * math.pi * 2, 60 + math.random() * 120
            spark.x, spark.y = 0, 0
            spark.vx, spark.vy = math.cos(angle) * speed, math.sin(angle) * speed + 60
            spark.life = 0.7 + math.random() * 0.6
            Square(spark, 8 + math.random() * 10)
            spark:Show()
        end
        Play("igQuestListComplete")
        Play("LOOTWINDOWCOINSOUND")
        GameTooltip:SetOwner(reveal, "ANCHOR_NONE")
        GameTooltip:SetPoint("LEFT", reveal, "TOP", REEL_WIDTH / 2 + 80, TRACK_Y)
        GameTooltip:SetHyperlink("spell:" .. current.spell)
        GameTooltip:Show()
        self.time = 0
        result:SetAlpha(0)
        self:SetScript("OnUpdate", Celebrate)
    end

    -- The die: drops in with a bounce, shakes harder as the cracks glow, then bursts.
    AnimateDie = function(self, t)
        if t < T.SHATTER then
            local shake = Clamp((t - T.POP) / (T.SHATTER - T.POP)) ^ 2
            local size = DIE_SIZE * BackOut(Clamp(t / T.POP))
            Square(die, size)
            Square(dieCracks, size)
            Square(dieGlow, size * (1.6 + shake))
            dieGlow:SetAlpha(0.3 + 0.7 * shake)
            dieCracks:SetAlpha(shake)
            local x, y = math.sin(t * 55) * 4 * shake, math.cos(t * 47) * 2.5 * shake
            die:ClearAllPoints()
            die:SetPoint("CENTER", x, y)
            dieCracks:ClearAllPoints()
            dieCracks:SetPoint("CENTER", x, y)
            Rotate(die, math.sin(t * 38) * 0.14 * shake)
            Rotate(dieCracks, math.sin(t * 38) * 0.14 * shake)
            return
        end
        if not self.shattered then
            self.shattered = true
            die:Hide()
            dieCracks:Hide()
            dieGlow:Hide()
            for _, piece in ipairs(shards) do
                piece.spin = (math.random() - 0.5) * 8
                piece.speed = 150 + math.random() * 90
                piece:Show()
            end
            flash:Show()
            Play("igMainMenuOpen")
        end
        local since = t - T.SHATTER
        for _, piece in ipairs(shards) do
            local distance = piece.speed * since
            piece:ClearAllPoints()
            local x, y = math.cos(piece.angle) * distance, -math.sin(piece.angle) * distance - 90 * since ^ 2
            piece:SetPoint("CENTER", x, y)
            Rotate(piece, piece.spin * since)
            piece:SetAlpha(Clamp(1 - since / 0.6))
        end
        Square(flash, 90 + since * 600)
        flash:SetAlpha(Clamp(1 - since / 0.35))
    end

    local function Spin(self, elapsed)
        self.time = self.time + elapsed
        local t = self.time
        self.clock = t
        if t >= T.LANDED then
            Land(self)
            return
        end
        if t < T.OPENED + 0.7 then
            AnimateDie(self, t)
        end
        local opening = Clamp((t - T.OPEN) / (T.OPENED - T.OPEN))
        local width = OpenTrack(opening > 0 and BackOut(opening) or 0)
        if opening == 0 then
            bar:SetAlpha(0)
        end
        heading:SetAlpha(opening)
        -- The reel: fast start, long slow finish (quintic ease-out) stopping right on the prize.
        local span = T.LANDED - T.OPENED
        local spin = span > 0 and Clamp((t - T.OPENED) / span) or 1
        local center = self.start + (self.target - self.start) * (1 - (1 - spin) ^ 5)
        ScrollTo(center, width)
        local passing = math.floor(center / SLOT_STEP)
        if spin > 0 and passing ~= self.passing then
            self.passing = passing
            self.pulse = 1
            Play("UChatScrollButton")
        end
        Pulse(self, elapsed)
        Embers(elapsed, opening > 0 and width or 0)
    end

    function ShowNextReveal()
        local current = reveals[1]
        if not current then
            reveal:Hide()
            Dim(false)
            return
        end
        if reveal:IsShown() and reveal.current == current then
            return
        end
        reveal.current = current

        if current.talent then
            local class, order, talent = TalentClass(current.talent)
            current.class = class
            current.tree = class and TREES[class] and TREES[class][order][1]
            current.maxRank = talent and #talent.ranks or current.rank
        else
            local ability = data.abilities[current.firstRank]
            current.capstone = data.capstones[current.firstRank]
            current.class = ability and ability.class
            current.tree = ability and AbilityTree(ability) ~= GENERAL and TREES[ability.class][AbilityTree(ability)][1]
        end
        revealTitle:SetText("Wildcard Roll")
        -- The level the roll is for (the server's: the game's own can lag a level-up behind).
        revealKind:SetText("Level " .. (current.level or UnitLevel("player")) .. "  -  "
            .. (current.talent and "New Talent" or current.capstone and "Capstone" or "New Ability"))
        for index, slot in ipairs(slots) do
            if index == WINNER_SLOT then
                FillSlot(slot, current.spell, current.class, false)
            else
                local spell, class = RandomEntry(current.talent, current.capstone)
                FillSlot(slot, spell or current.spell, class or current.class, false)
            end
        end
        revealName:SetText("")
        revealNote:SetText("")
        result:SetAlpha(1)
        heading:SetAlpha(0)
        burst:Hide()
        shockwave:Hide()
        selectorGlow:SetAlpha(0.6)
        for _, ember in ipairs(embers) do
            ember.life = nil
            ember:Hide()
        end
        bar:ClearAllPoints()
        bar:SetPoint("CENTER", reveal, "TOP", 0, TRACK_Y)
        for _, spark in ipairs(sparks) do
            spark.life = nil
            spark:Hide()
        end
        HideDie()
        for _, texture in ipairs({ die, dieCracks, dieGlow }) do
            Square(texture, 1)
            texture:SetAlpha(1)
            texture:Show()
        end
        flash:Hide()

        skip:Show()

        local instant = EmberforgeClasslessDB and EmberforgeClasslessDB.instantRolls
        T = instant and TIMELINES.instant or TIMELINES.full
        if instant then
            skip:Hide()
        end

        -- Land on the prize. Instant rolls start there.
        reveal.start = StartCenter()
        reveal.target = (WINNER_SLOT - 0.5) * SLOT_STEP     -- the prize's center, right under the selector
        if instant then
            reveal.start = reveal.target
        end
        reveal.time, reveal.clock, reveal.passing = 0, 0, nil
        reveal.spinning, reveal.shattered, reveal.rebuilt = true, false, nil
        OpenTrack(0)
        bar:SetAlpha(0)
        reveal:SetScript("OnUpdate", Spin)
        reveal:Show()
        Dim(true)
    end

    skip:SetScript("OnClick", function()
        if reveal.spinning then
            reveal.time = T.LANDED
        end
    end)

    Finish = function()
        tremove(reveals, 1)
        if GameTooltip:IsOwned(reveal) then
            GameTooltip:Hide()
        end
        reveal:SetScript("OnUpdate", nil)
        reveal.current = nil
        ShowNextReveal()
    end
end
CreateRoll()

-- Minimap button: drag it around the minimap; the position is kept per character.

local minimapButton = CreateFrame("Button", "EmberforgeClasslessMinimapButton", Minimap)
minimapButton:SetWidth(32)
minimapButton:SetHeight(32)
minimapButton:SetFrameStrata("MEDIUM")
minimapButton:SetFrameLevel(8)
minimapButton:RegisterForDrag("LeftButton")
minimapButton:SetHighlightTexture(ART .. "RingHover", "ADD")
local minimapIcon = minimapButton:CreateTexture(nil, "ARTWORK")
minimapIcon:SetTexture(ART .. "HeroEmblem")
minimapIcon:SetAllPoints()

local function PlaceMinimapButton(angle)
    minimapButton:ClearAllPoints()
    minimapButton:SetPoint("CENTER", Minimap, "CENTER", 80 * math.cos(angle), 80 * math.sin(angle))
end

local function MinimapDrag()
    local x, y = GetCursorPosition()
    local scale = Minimap:GetEffectiveScale()
    local cx, cy = Minimap:GetCenter()
    local angle = math.atan2(y / scale - cy, x / scale - cx)
    EmberforgeClasslessDB.minimapAngle = angle
    PlaceMinimapButton(angle)
end

minimapButton:SetScript("OnDragStart", function(self) self:SetScript("OnUpdate", MinimapDrag) end)
minimapButton:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
minimapButton:SetScript("OnClick", EmberforgeClassless_Toggle)
minimapButton:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
    GameTooltip:AddLine(EMBER .. "Classless|r")
    GameTooltip:AddLine("Click: open the Classless window (N)", 1, 1, 1)
    GameTooltip:AddLine("Drag: move this button", 0.7, 0.7, 0.7)
    GameTooltip:Show()
end)
minimapButton:SetScript("OnLeave", function() GameTooltip:Hide() end)

-- Key binding: N opens the window (Heroes have no talent window to open with it). Set once per
-- character, so a player who rebinds it keeps their choice.
BINDING_HEADER_EMBERFORGE = "Project Emberforge"
BINDING_NAME_EMBERFORGE_CLASSLESS_TOGGLE = "Classless window"

-- Spell ids on tooltips, for GMs (.spellids, for .learnability): the Classless window's, the spellbook's, the
-- action bars', the talent frame's (its talent id) and buffs'.
do
    local function AddId(tooltip, id, label)
        if data.spellIds and id then
            tooltip:AddLine((label or "Spell ID") .. ": " .. id, 0.55, 0.8, 1)
            tooltip:Show()
        end
    end
    hooksecurefunc(GameTooltip, "SetHyperlink", function(self, link)
        if type(link) == "string" then
            AddId(self, link:match("spell:(%d+)"))
            AddId(self, link:match("talent:(%d+)"), "Talent ID")
        end
    end)
    hooksecurefunc(GameTooltip, "SetSpell", function(self, slot, book)
        local link = GetSpellLink(slot, book)
        AddId(self, link and link:match("spell:(%d+)"))
    end)
    hooksecurefunc(GameTooltip, "SetAction", function(self, slot)
        local kind, id, _, spellId = GetActionInfo(slot)
        if kind == "spell" then
            AddId(self, spellId or id)
        end
    end)
    hooksecurefunc(GameTooltip, "SetTalent", function(self, tab, index, inspect, pet)
        local link = GetTalentLink(tab, index, inspect, pet)
        AddId(self, link and link:match("talent:(%d+)"), "Talent ID")
    end)
    for _, method in ipairs({ "SetUnitAura", "SetUnitBuff", "SetUnitDebuff" }) do
        hooksecurefunc(GameTooltip, method, function(self, unit, index, filter)
            local query = method == "SetUnitBuff" and UnitBuff or method == "SetUnitDebuff" and UnitDebuff or UnitAura
            AddId(self, select(11, query(unit, index, filter)))
        end)
    end
end

local function OnLogin()
    EmberforgeClasslessDB = EmberforgeClasslessDB or {}
    frame:SetScale(math.max(SCALE_MIN, math.min(SCALE_MAX, EmberforgeClasslessDB.scale or SCALE_DEFAULT)))
    PlaceMinimapButton(EmberforgeClasslessDB.minimapAngle or math.rad(200))
    if not EmberforgeClasslessDB.boundKey and not GetBindingKey("EMBERFORGE_CLASSLESS_TOGGLE") then
        SetBinding("N", "EMBERFORGE_CLASSLESS_TOGGLE")
        SaveBindings(GetCurrentBindingSet())
    end
    EmberforgeClasslessDB.boundKey = true
    -- The spins need every class's abilities and talents, so load them now rather than on first open.
    if not data.loaded and not data.loading then
        data.loading = true
        Send("LIST")
    end
end

-- The game's Talents button (and its key) opens this window: a Hero's talents are rolled, not spent in the game's own
-- talent frame. The button shows from level 1 (the game hides it below 10) and stays pressed while the window is open.
ToggleTalentFrame = function()
    -- The Talents button and key open it on the Talents list (not the last one open).
    if not frame:IsShown() then
        view.list = TALENTS
        view.listOffset = 0
    end
    EmberforgeClassless_Toggle()
end
local function TalentButton()
    if not TalentMicroButton then
        return
    end
    if not TalentMicroButton:IsShown() then
        TalentMicroButton:Show()
        AchievementMicroButton:ClearAllPoints()
        AchievementMicroButton:SetPoint("BOTTOMLEFT", TalentMicroButton, "BOTTOMRIGHT", -3, 0)
    end
    TalentMicroButton:Enable()
    if frame:IsShown() then
        TalentMicroButton:SetButtonState("PUSHED", 1)
    else
        TalentMicroButton:SetButtonState("NORMAL")
    end
end
for _, name in ipairs({ "UpdateMicroButtons", "UpdateTalentButton" }) do
    if _G[name] then
        hooksecurefunc(name, TalentButton)
    end
end
frame:HookScript("OnShow", TalentButton)
frame:HookScript("OnHide", TalentButton)
TalentButton()

-- Leaving a stance, presence or form: the game keeps a warrior in a stance and a death knight in a presence (their
-- buffs cannot be right-clicked off), and a Hero is a Paladin to the client, which neither lists another class's
-- forms on its stance bar nor toggles them off when cast again. For a Hero the server lets them go (CANCEL): asked
-- when one of these is cast again while it is up (an action button, the spellbook, the stance bar) or its buff is
-- right-clicked. A second ask for the same buff is harmless: the server finds it gone.
local TOGGLES = {
    ["Blood Presence"] = true, ["Frost Presence"] = true, ["Unholy Presence"] = true,
    ["Bear Form"] = true, ["Dire Bear Form"] = true, ["Cat Form"] = true, ["Aquatic Form"] = true,
    ["Travel Form"] = true, ["Flight Form"] = true, ["Swift Flight Form"] = true, ["Moonkin Form"] = true,
    ["Tree of Life"] = true, ["Shadowform"] = true, ["Stealth"] = true, ["Metamorphosis"] = true,
    ["Battle Stance"] = true, ["Defensive Stance"] = true, ["Berserker Stance"] = true,
}

-- Asks to leave the form of that name when the player is in it: every buff of the name (Tree of Life's form and
-- its passive aura share it; the server keeps the passive).
-- A warrior's stances have no buff to find (their auras are hidden), and this client cannot tell which stance a
-- Hero is in: casting one always asks to leave it. The server ignores the ask when that cast just entered the
-- stance (classless.cpp, JustEntered), so it leaves only a stance the Hero was already in.
local STANCES = { ["Battle Stance"] = 2457, ["Defensive Stance"] = 71, ["Berserker Stance"] = 2458 }

local function LeaveForm(name)
    if not name or not TOGGLES[name] then
        return
    end
    if STANCES[name] then
        Send("CANCEL," .. STANCES[name])
        return
    end
    for index = 1, 40 do
        local buff, _, _, _, _, _, _, _, _, _, spellId = UnitBuff("player", index)
        if not buff then
            return
        end
        if buff == name and spellId then
            Send("CANCEL," .. spellId)
        end
    end
end

hooksecurefunc("CancelUnitBuff", function(unit, index, filter)
    if unit and UnitIsUnit(unit, "player") and type(index) == "number" then
        LeaveForm((UnitAura(unit, index, filter or "HELPFUL")))
    end
end)
hooksecurefunc("BuffButton_OnClick", function(self)
    local unit = self.unit or PlayerFrame.unit or "player"
    if UnitIsUnit(unit, "player") then
        LeaveForm((UnitAura(unit, self:GetID(), self.filter or "HELPFUL")))
    end
end)
hooksecurefunc("UseAction", function(slot)
    local kind, id, subType, spellId = GetActionInfo(slot)
    if kind == "spell" then
        LeaveForm(spellId and GetSpellInfo(spellId) or GetSpellName(id, subType or BOOKTYPE_SPELL))
    end
end)
hooksecurefunc("CastSpell", function(slot, book)
    LeaveForm((GetSpellName(slot, book or BOOKTYPE_SPELL)))
end)
hooksecurefunc("CastSpellByName", function(name)
    LeaveForm(name and (name:gsub("%(.*%)", ""):gsub("^%s+", ""):gsub("%s+$", "")))
end)
for index = 1, NUM_SHAPESHIFT_SLOTS or 10 do
    local stance = _G["ShapeshiftButton" .. index]
    if stance then
        stance:HookScript("OnClick", function(self)
            local _, name, active = GetShapeshiftFormInfo(self:GetID())
            if active then
                LeaveForm(name)
            end
        end)
    end
end

-- Events and slash command ----------------------------------------------------------------------------

frame:RegisterEvent("CHAT_MSG_ADDON")
frame:RegisterEvent("PLAYER_LEVEL_UP")
frame:RegisterEvent("PLAYER_LOGIN")
frame:SetScript("OnEvent", function(self, event, prefix, message, channel, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and sender == UnitName("player") then
            OnServerMessage(message)
        elseif prefix == SPEC_PREFIX and sender == UnitName("player") then
            SpecUI.OnMessage(message)
        end
    elseif event == "PLAYER_LOGIN" then
        OnLogin()
    else
        Refresh()
    end
end)

-- /castplayer <spell>: a ground spell (Death and Decay, Blizzard, Rain of Fire...) cast where you stand, in a macro
-- too (the 3.3.5 client has no @player for them). The server casts it (CASTAT): the spell's highest rank known.
SLASH_EMBERFORGECASTPLAYER1 = "/castplayer"
SLASH_EMBERFORGECASTPLAYER2 = "/castfeet"
SlashCmdList["EMBERFORGECASTPLAYER"] = function(message)
    local name = message and message:gsub("^%s+", ""):gsub("%s+$", "") or ""
    local link = name ~= "" and GetSpellLink(name)
    local spellId = link and tonumber(link:match("spell:(%d+)"))
    if not spellId then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff8000/castplayer:|r you don't know a spell called " .. name .. ".")
        return
    end
    Send("CASTAT," .. spellId)
end

SLASH_EMBERFORGECLASSLESS1 = "/classless"
SLASH_EMBERFORGECLASSLESS2 = "/cl"
-- "/cl instant" switches instant Wildcard rolls on or off.
SlashCmdList["EMBERFORGECLASSLESS"] = function(message)
    if message and message:lower():match("^%s*instant") then
        EmberforgeClasslessDB.instantRolls = not EmberforgeClasslessDB.instantRolls
        EmberforgeClasslessInstant:SetChecked(EmberforgeClasslessDB.instantRolls)
        DEFAULT_CHAT_FRAME:AddMessage(EMBER .. "Classless:|r instant Wildcard rolls "
            .. (EmberforgeClasslessDB.instantRolls and "on" or "off") .. ".")
    else
        EmberforgeClassless_Toggle()
    end
end
