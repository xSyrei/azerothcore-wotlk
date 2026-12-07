-- Emberforge Classless: every class's abilities and talent trees by spec, the Hero's own abilities
-- and talents, choosing the starting kit after a Titan Tome of Selection, and Wildcard roll reveals.
-- Open with N (the game's Talents key and button too), the minimap button, /classless or /cl.
--
-- This file: the data and the server's messages, the boxes the window is drawn with (and their ElvUI look), the role
-- picker, the specializations' popups and icon picker, the Wildcard reveal, the minimap button and the hooks.
-- Window.lua lays out the window (header chips, the specialization tabs, your abilities and talents, the Codex, the
-- selection bar, the targeted reroll); Odds.lua the roll odds panel beside it.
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
-- Specializations (src/specs.cpp), prefix EFSP: the Hero's fourteen, each keeping its own build; the die on an
-- ability or talent rerolls it (an Eye of Unlearning) and the shield protects ("locks") it.
--   to server     LIST, ACTIVATE,<spec>, LOCK,<spec>,<0|1>, NAME,<spec>,<name>, ICON,<spec>,<icon>,
--                 LOCKENTRY,<kind>,<id>,<0|1>, REROLL,<kind>,<id>   (kind: 0 ability by first rank, 1 talent),
--                 MREROLL,<kind>,<id>.<id>...   (several at once, an Eye each),
--                 TREROLL,<id>,<target>,<max Eyes>,<kind>   (rerolled until the target comes; kind 0 an ability,
--                   1 a talent by talent id, its target by first rank),
--                 UNLEARN,<ability>   (free before the kit locks: the pick comes back)
--   from server   P,<active>,<eyes>[,<capped>]   S,<spec>,<owned>,<locked>,<used>,<price>,<icon>,<name>
--                 L0 / L,<kind>.<id>;...   PE

local PREFIX = "EFCL"
local ART = "Interface\\AddOns\\Emberforge_Classless\\Art\\"
local WIDTH, HEIGHT = 1220, 756
local EMBER = "|cffff8a1e"
local GENERAL = 4                   -- the spec tab for abilities outside the class's three trees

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
-- The specializations' popups, icon picker and messages (the block after the drag helpers).
local SpecUI = {}
-- What the window shows (Window.lua): the Codex's class, codexMode ("abilities" or "trees") and tree spec 1-3, its
-- filter; the search; your abilities' sort; offsets: each scrolling list's first row (Window.lua adds selected).
local view = { class = nil, codexMode = "abilities", spec = 1, search = "", filter = "all", sort = "class",
    offsets = {} }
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

-- With ElvUI loaded (and the window's "ElvUI look" on, the default), every box is drawn ElvUI's way instead: a flat
-- fill with a 1 px border in ElvUI's own colors (E.media). A box's state colors (a known ability's gold edge, the
-- selected tab's ember) still show, on the border. The art is the add-on's own: ElvUI is never loaded by it.
local boxes = {}
local theme = { flat = false }
local NEUTRAL_EDGES, PANEL_FILLS = {}, {}

local function ElvUIEngine()
    if IsAddOnLoaded and IsAddOnLoaded("ElvUI") and ElvUI then
        return unpack(ElvUI)
    end
end

local function FlatColors(fill, edge)
    local E = ElvUIEngine()
    local media = E and E.media or {}
    local border = media.bordercolor or { 0, 0, 0 }
    local back = media.backdropcolor or { 0.1, 0.1, 0.1 }
    local fade = media.backdropfadecolor or { 0.06, 0.06, 0.06, 0.8 }
    local flatFill = fill
    if PANEL_FILLS[fill] == "window" then
        flatFill = { fade[1] or fade.r, fade[2] or fade.g, fade[3] or fade.b, 0.92 }
    elseif PANEL_FILLS[fill] then
        flatFill = { back[1] or back.r, back[2] or back.g, back[3] or back.b, 0.9 }
    end
    local flatEdge = NEUTRAL_EDGES[edge] and { border[1] or border.r, border[2] or border.g, border[3] or border.b, 1 }
        or edge
    return flatFill, flatEdge
end

local function BoxColor(target, fill, edge)
    target.boxFillColor, target.boxEdgeColor = fill, edge
    if target.flat then
        local flatFill, flatEdge = FlatColors(fill, edge)
        target:SetBackdropColor(unpack(flatFill))
        target:SetBackdropBorderColor(unpack(flatEdge))
        return
    end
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

-- One box drawn the rounded way or the flat (ElvUI) way.
local function StyleBox(target, flat)
    target.flat = flat
    for _, list in ipairs({ target.boxFill, target.boxEdge }) do
        for _, piece in ipairs(list) do
            if flat then
                piece:Hide()
            else
                piece:Show()
            end
        end
    end
    if flat then
        local E = ElvUIEngine()
        local blank = E and E.media and E.media.blankTex or "Interface\\Buttons\\WHITE8X8"
        local pixel = E and E.mult or 1
        target:SetBackdrop({ bgFile = blank, edgeFile = blank, edgeSize = pixel,
            insets = { left = 0, right = 0, top = 0, bottom = 0 } })
    else
        target:SetBackdrop(nil)
    end
    BoxColor(target, target.boxFillColor, target.boxEdgeColor)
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
    boxes[#boxes + 1] = target
    target.boxFillColor, target.boxEdgeColor = fill, edge
    if theme.flat then
        StyleBox(target, true)
    else
        BoxColor(target, fill, edge)
    end
end

-- The look for every box made so far and every one made after: ElvUI's (flat) when ElvUI is loaded and the setting
-- is on, else the add-on's own. Gives whether it is ElvUI's.
local function ApplyTheme()
    local flat = ElvUIEngine() ~= nil and not (EmberforgeClasslessDB and EmberforgeClasslessDB.ownLook)
    if flat == theme.flat and theme.applied then
        return flat
    end
    theme.flat, theme.applied = flat, true
    for _, target in ipairs(boxes) do
        StyleBox(target, flat)
    end
    for _, callback in ipairs(theme) do
        callback(flat)
    end
    return flat
end

-- Colors (the creation screen's panel fill and gold edge).
local GOLD = { 1, 0.82, 0 }
local WINDOW_FILL, WINDOW_EDGE = { 0.045, 0.032, 0.026, 0.97 }, { 0.86, 0.64, 0.32, 1 }
local PANEL_FILL, PANEL_EDGE = { 0.02, 0.014, 0.011, 0.85 }, { 0.55, 0.41, 0.2, 1 }
local CELL_FILL, CELL_EDGE = { 0.075, 0.055, 0.043, 0.96 }, { 0.38, 0.29, 0.16, 1 }
local KNOWN_EDGE = { 0.95, 0.72, 0.35, 1 }
local TAB_ON_FILL, TAB_ON_EDGE = { 0.3, 0.13, 0.03, 0.96 }, { 1, 0.72, 0.32, 1 }
local SUBTEXT = { 0.86, 0.64, 0.32 }
NEUTRAL_EDGES[WINDOW_EDGE], NEUTRAL_EDGES[PANEL_EDGE], NEUTRAL_EDGES[CELL_EDGE] = true, true, true
PANEL_FILLS[WINDOW_FILL], PANEL_FILLS[PANEL_FILL], PANEL_FILLS[CELL_FILL] = "window", "panel", "panel"

-- What Odds.lua (the roll odds panel beside the window) draws and reads with.
-- What Window.lua (the window's pages) and Odds.lua (the roll odds panel) draw and read with; more is added below.
EmberforgeClasslessUI = { Box = Box, BoxColor = BoxColor, ApplyTheme = ApplyTheme, theme = theme,
    ElvUIEngine = ElvUIEngine, ART = ART, GOLD = GOLD, SUBTEXT = SUBTEXT, WINDOW_FILL = WINDOW_FILL,
    WINDOW_EDGE = WINDOW_EDGE, PANEL_FILL = PANEL_FILL, PANEL_EDGE = PANEL_EDGE, CELL_FILL = CELL_FILL,
    CELL_EDGE = CELL_EDGE, KNOWN_EDGE = KNOWN_EDGE, TAB_ON_FILL = TAB_ON_FILL, TAB_ON_EDGE = TAB_ON_EDGE,
    data = data, CLASS_INFO = CLASS_INFO, ROLE_NAMES = ROLE_NAMES, Send = Send, view = view, TREES = TREES }
local UI = EmberforgeClasslessUI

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

-- Ability rows, talents and the spell drag/link helpers ---------------------------------------------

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

local function RowHover(button)
    local hover = button:CreateTexture(nil, "HIGHLIGHT")
    hover:SetTexture(1, 0.6, 0.2, 0.08)
    hover:SetPoint("TOPLEFT", 2, -2)
    hover:SetPoint("BOTTOMRIGHT", -2, 2)
end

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

-- Specializations: the reroll popups, the name and icon picker, the EFSP messages -------------------------------

do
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

    SpecUI.Send, SpecUI.Icon, SpecUI.Thousands = SendSpec, SpecIcon, Thousands

    -- Rerolls (Window.lua asks): one ability or talent, several at once, or one ability until a target comes.
    -- An ability's or talent's reroll offers the targeted reroll too (its third button).
    StaticPopupDialogs["EMBERFORGE_CLASSLESS_REROLL"] = {
        text = "Spend an Eye of Unlearning to reroll %s?\n(You have %d.)",
        button1 = ACCEPT,
        button2 = CANCEL,
        button3 = "Targeted...",
        OnAccept = function(_, entry)
            SendSpec("REROLL," .. entry.kind .. "," .. entry.id)
        end,
        OnAlt = function(_, entry)
            if UI.OpenTargeted then
                UI.OpenTargeted(entry.id)
            end
        end,
        timeout = 0,
        whileDead = true,
        hideOnEscape = true,
    }
    StaticPopupDialogs["EMBERFORGE_CLASSLESS_REROLL_TALENT"] = {
        text = "Spend an Eye of Unlearning to reroll %s?\n(You have %d.)",
        button1 = ACCEPT,
        button2 = CANCEL,
        button3 = "Targeted...",
        OnAccept = function(_, entry)
            SendSpec("REROLL," .. entry.kind .. "," .. entry.id)
        end,
        OnAlt = function(_, entry)
            if UI.OpenTargeted then
                UI.OpenTargeted(entry.id, 1)
            end
        end,
        timeout = 0,
        whileDead = true,
        hideOnEscape = true,
    }
    StaticPopupDialogs["EMBERFORGE_CLASSLESS_MULTI"] = {
        text = "Spend %s to reroll these?\n%s",
        button1 = ACCEPT,
        button2 = CANCEL,
        OnAccept = function(_, batch)
            for _, message in ipairs(batch) do
                SendSpec(message)
            end
            if UI.SelectionSent then
                UI.SelectionSent()
            end
        end,
        timeout = 0,
        whileDead = true,
        hideOnEscape = true,
    }
    StaticPopupDialogs["EMBERFORGE_CLASSLESS_TARGETED"] = {
        text = "Reroll %s until %s comes?\nEach try spends an Eye of Unlearning; it stops as soon as it comes.",
        button1 = ACCEPT,
        button2 = CANCEL,
        OnAccept = function(_, order)
            SendSpec("TREROLL," .. order.slot .. "," .. order.target .. "," .. order.max .. "," .. order.kind)
            if UI.TargetedSent then
                UI.TargetedSent()
            end
        end,
        timeout = 0,
        whileDead = true,
        hideOnEscape = true,
    }
    StaticPopupDialogs["EMBERFORGE_CLASSLESS_UNLEARN"] = {
        text = "Unlearn %s?\nIt's free until level %d: your Tome of Selection pick comes back.",
        button1 = ACCEPT,
        button2 = CANCEL,
        OnAccept = function(_, id)
            SendSpec("UNLEARN," .. id)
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
end

-- The window's contents (Window.lua) set UI.Refresh.
function Refresh()
    if UI.Refresh then
        UI.Refresh()
    end
end

-- For Window.lua.
UI.frame, UI.WIDTH, UI.HEIGHT, UI.EMBER, UI.GENERAL, UI.NO_EYES = frame, WIDTH, HEIGHT, EMBER, GENERAL, NO_EYES
UI.CLASSES, UI.CLASS_NAMES, UI.SetClassPortrait, UI.SPEC_NUMERALS = CLASSES, CLASS_NAMES, SetClassPortrait,
    SPEC_NUMERALS
UI.ROLE_INFO, UI.RoleTooltip, UI.SpecUI = ROLE_INFO, RoleTooltip, SpecUI
UI.SpellName, UI.SpellIcon, UI.Knows, UI.NeedMet, UI.MissingNeed, UI.CanPick, UI.Picking = SpellName, SpellIcon,
    Knows, NeedMet, MissingNeed, CanPick, Picking
UI.AbilityTree, UI.SpecHasContent, UI.HasGeneral, UI.FirstSpec, UI.CapstoneRoles = AbilityTree, SpecHasContent,
    HasGeneral, FirstSpec, CapstoneRoles
UI.ByName, UI.ByLevelThenName, UI.HiddenLocked, UI.KnownAbilities, UI.OwnedTalents, UI.SearchTalents, UI.TreePoints =
    ByName, ByLevelThenName, HiddenLocked, KnownAbilities, OwnedTalents, SearchTalents, TreePoints
UI.FramedIcon, UI.LightIcon, UI.RowHover = FramedIcon, LightIcon, RowHover
UI.SpellbookSlot, UI.DragSpell, UI.SpellChatLink, UI.TalentChatLink, UI.InsertLink, UI.DragHint = SpellbookSlot,
    DragSpell, SpellChatLink, TalentChatLink, InsertLink, DragHint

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
    UI.RestoreLayout()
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
        DEFAULT_CHAT_FRAME:AddMessage(EMBER .. "Classless:|r instant Wildcard rolls "
            .. (EmberforgeClasslessDB.instantRolls and "on" or "off") .. ".")
    else
        EmberforgeClassless_Toggle()
    end
end
