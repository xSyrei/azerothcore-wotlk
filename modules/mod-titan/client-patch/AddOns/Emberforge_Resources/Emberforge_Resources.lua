-- Emberforge Resources: extra resource bars for the classless Hero.
--
-- Heroes use every class resource. The player frame only shows mana, so this adds bars for
-- rage and energy under it, and turns on the Death Knight rune bar. A bar only
-- appears once you know an ability that uses it, or currently have some of that resource.

local HERO_CLASS = "PALADIN" -- class token of the hidden base class behind "Hero"

local POWER_RUNES = 5
local BARS = {
    { power = 1, token = "RAGE" },
    { power = 3, token = "ENERGY" },
}
local BAR_WIDTH, BAR_HEIGHT, BAR_GAP = 119, 10, 2

-- Heroes show in ember orange instead of Paladin pink wherever the UI colors by class (unit
-- frames, raid frames, chat names, who list). Edit the table in place: Blizzard code keeps
-- references to it.
local heroColor = RAID_CLASS_COLORS[HERO_CLASS]
heroColor.r, heroColor.g, heroColor.b = 1.0, 0.49, 0.12

-- Emberforge has no Runic Power: everything that cost or gave it uses Rage (the patched Spell.dbc,
-- its descriptions included). Any UI string still naming it says Rage.
for key, text in pairs(_G) do
    if type(text) == "string" and text:lower():find("runic power", 1, true) then
        _G[key] = text:gsub("[Rr][Uu][Nn][Ii][Cc] [Pp][Oo][Ww][Ee][Rr]", "Rage")
    end
end

-- Item level on gear tooltips (for everyone), as from Cataclysm on: "Item Level 63" in gold under the item's name.
-- 3.3.5 has no line to insert, so it goes at the top of the second line's text (its own line once shown). Leveling
-- Scaled gear (the Smoldering Adventurer's Cache's, items 912000-915059: tools/scaling/scaled_gear.py) and Dungeon
-- Scaled gear (tools/scaling/dungeon_gear.py) get their tag above it, in the green of "Heroic", as later expansions tag a tier piece; the Firepit's Fireforged gear
-- (tools/scaling/firepit_gear.py: the first version's block and the gear pass's) its own, in ember, and a Titanforged
-- piece's in gold, its boosted stat's line in green.
do
    local ITEM_LEVEL_COLOR = "|cffffd100"
    local TAG_COLOR = "|cff1eff00"
    local BOOST_COLOR = "|cff1eff00"
    -- BEGIN firepit_gear.py: generated, do not edit
    local FIREFORGED_FIRST, FIREFORGED_TITAN, FIREFORGED_LAST = 916000, 1887, 919773
    local RARE_FIRST, RARE_LAST = 930000, 931960
    local NEW_FIRST, NEW_LAST = 1100000, 1124167
    local TIER_SET_RANGES = { { 1040000, 1041479 }, { 1130000, 1148239 } }
    local TIER2_SUFFIXES = { { 22100, 22112 }, { 22300, 22399 } }
    local TITAN_SUFFIXES = { { 22200, 22299 }, { 22300, 22399 } }
    -- A Titanforged suffix's boosted stat (its tooltip line in green).
    local TITAN_STAT = {
        [22200] = "Strength",
        [22201] = "Stamina",
        [22203] = "Agility",
        [22204] = "Stamina",
        [22206] = "Stamina",
        [22207] = "Intellect",
        [22209] = "Intellect",
        [22210] = "Spirit",
        [22211] = "Stamina",
        [22212] = "Agility",
        [22213] = "Strength",
        [22214] = "Stamina",
        [22215] = "Stamina",
        [22216] = "Intellect",
        [22217] = "Spell Power",
        [22218] = "Stamina",
        [22219] = "Intellect",
        [22220] = "Mana Per 5 sec.",
        [22221] = "Strength",
        [22222] = "Stamina",
        [22223] = "Defense Rating",
        [22224] = "Attack Power",
        [22225] = "Agility",
        [22226] = "Stamina",
        [22227] = "Agility",
        [22228] = "Stamina",
        [22229] = "Hit Chance",
        [22230] = "Strength",
        [22231] = "Stamina",
        [22232] = "Hit Chance",
        [22233] = "Stamina",
        [22234] = "Intellect",
        [22235] = "Hit Chance",
        [22236] = "Attack Power",
        [22237] = "Stamina",
        [22238] = "Hit Chance",
        [22300] = "Strength",
        [22301] = "Stamina",
        [22303] = "Agility",
        [22304] = "Stamina",
        [22306] = "Stamina",
        [22307] = "Intellect",
        [22309] = "Intellect",
        [22310] = "Spirit",
        [22311] = "Stamina",
        [22312] = "Agility",
        [22313] = "Strength",
        [22314] = "Stamina",
        [22315] = "Stamina",
        [22316] = "Intellect",
        [22317] = "Spell Power",
        [22318] = "Stamina",
        [22319] = "Intellect",
        [22320] = "Mana Per 5 sec.",
        [22321] = "Strength",
        [22322] = "Stamina",
        [22323] = "Defense Rating",
        [22324] = "Attack Power",
        [22325] = "Agility",
        [22326] = "Stamina",
        [22327] = "Agility",
        [22328] = "Stamina",
        [22329] = "Hit Chance",
        [22330] = "Strength",
        [22331] = "Stamina",
        [22332] = "Hit Chance",
        [22333] = "Stamina",
        [22334] = "Intellect",
        [22335] = "Hit Chance",
        [22336] = "Attack Power",
        [22337] = "Stamina",
        [22338] = "Hit Chance",
    }
    -- END firepit_gear.py
    local TAGS = {
        { first = 912000, last = 915059, text = "Leveling Scaled", color = TAG_COLOR },
        -- Dungeon Scaled gear (tools/scaling/dungeon_gear.py): a dungeon item's level copies (not the Firepit's Rare
        -- block inside them, 930000-931960), its level 60 and upgrade copies, the dungeons' BoEs' copies.
        { first = 920000, last = 929999, text = "Dungeon Scaled", color = TAG_COLOR },
        { first = 931961, last = 1039999, text = "Dungeon Scaled", color = TAG_COLOR },
        { first = 1200000, last = 1599999, text = "Dungeon Scaled", color = TAG_COLOR },
    }
    local function InRanges(value, ranges)
        if not value then
            return false
        end
        for _, range in ipairs(ranges) do
            if value >= range[1] and value <= range[2] then
                return true
            end
        end
        return false
    end
    -- An item link's random suffix (positive), or nil.
    local function SuffixOf(link)
        local suffix = tonumber(link:match("item:%d+:%-?%d+:%-?%d+:%-?%d+:%-?%d+:%-?%d+:(%-?%d+)"))
        return suffix and suffix < 0 and -suffix or nil
    end
    local function Tag(link)
        local id = tonumber(link:match("item:(%d+)"))
        for _, tag in ipairs(TAGS) do
            if id and id >= tag.first and id <= tag.last then
                return tag.color .. tag.text .. "|r\n"
            end
        end
        -- Firepit Tier II: a tier set piece, or a piece with a Tier II suffix (more stats).
        local suffix = SuffixOf(link)
        local tier2 = InRanges(id, TIER_SET_RANGES) or InRanges(suffix, TIER2_SUFFIXES)
        local tier2Tag = tier2 and "|cffff4020Firepit Tier II|r\n" or ""
        local fireforged = id and ((id >= FIREFORGED_FIRST and id <= FIREFORGED_LAST)
            or (id >= RARE_FIRST and id <= RARE_LAST) or (id >= NEW_FIRST and id <= NEW_LAST))
        if fireforged or InRanges(id, TIER_SET_RANGES) then
            local titan = InRanges(suffix, TITAN_SUFFIXES)
                or (id >= FIREFORGED_FIRST + FIREFORGED_TITAN and id <= FIREFORGED_LAST)
            if titan then
                return tier2Tag .. "|cffffcc33Titanforged Fireforged|r\n"
            end
            return tier2Tag .. (fireforged and "|cffff7f2aFireforged|r\n" or "")
        end
        return tier2Tag
    end
    -- A Titanforged piece's boosted stat: its "+N Stat" line in green.
    local function PaintBoost(tooltip, link)
        local stat = TITAN_STAT[SuffixOf(link) or 0]
        if not stat then
            return
        end
        local name = tooltip:GetName()
        for i = 2, tooltip:NumLines() do
            local line = _G[name .. "TextLeft" .. i]
            local text = line and line:GetText()
            if text and text:match("^%+%d+%%? " .. stat:gsub("%.", "%%.") .. "$") then
                line:SetText(BOOST_COLOR .. text .. "|r")
                return
            end
        end
    end
    -- Heroic Dungeon gear (tools/scaling/dungeon_gear.py, src/heroic_upgrades.cpp): a heroic boss's piece (the odd
    -- entries of the level 60 block, 1200000 on) is rank 0, its upgrades (1210000 on, 8 an item) ranks 1-8: "Heroic
    -- Dungeon 2/8" in green under its item level, as later expansions show an upgrade level.
    local CAP_FIRST, UPGRADE_FIRST, UPGRADE_RANKS, UPGRADE_LAST = 1200000, 1210000, 8, 1299999
    local function HeroicRank(link)
        local id = tonumber(link:match("item:(%d+)"))
        if not id or id < CAP_FIRST or id > UPGRADE_LAST then
            return nil
        elseif id < UPGRADE_FIRST then
            return (id - CAP_FIRST) % 2 == 1 and 0 or nil
        end
        return (id - UPGRADE_FIRST) % UPGRADE_RANKS + 1
    end
    local function UpgradeLine(link)
        local rank = HeroicRank(link)
        return rank and ("\n|cff1eff00Heroic Dungeon " .. rank .. "/" .. UPGRADE_RANKS .. "|r") or ""
    end
    local function AddItemLevel(tooltip)
        if tooltip.emberforgeItemLevel then
            return
        end
        local _, link = tooltip:GetItem()
        if not link then
            return
        end
        local _, _, _, itemLevel, _, _, _, _, equipLoc = GetItemInfo(link)
        local line = _G[tooltip:GetName() .. "TextLeft2"]
        if not itemLevel or itemLevel <= 0 or not equipLoc or equipLoc == "" or not line then
            return
        end
        tooltip.emberforgeItemLevel = true
        local text = line:GetText()
        line:SetText(Tag(link) .. ITEM_LEVEL_COLOR .. "Item Level " .. itemLevel .. "|r" .. UpgradeLine(link)
            .. (text and ("\n" .. text) or ""))
        PaintBoost(tooltip, link)
        tooltip:Show()
    end
    for _, name in ipairs({ "GameTooltip", "ItemRefTooltip", "ShoppingTooltip1", "ShoppingTooltip2",
        "ShoppingTooltip3" }) do
        local tooltip = _G[name]
        if tooltip then
            tooltip:HookScript("OnTooltipSetItem", AddItemLevel)
            tooltip:HookScript("OnTooltipCleared", function(self) self.emberforgeItemLevel = nil end)
        end
    end
end

local _, playerClass = UnitClass("player")
if playerClass ~= HERO_CLASS then
    return
end

-- Heroes use ranged weapons and ammo too, but the character sheet hides the ammo slot for classes
-- with a relic slot (the Paladin behind the Hero). Keep it shown.
if CharacterAmmoSlot then
    hooksecurefunc(CharacterAmmoSlot, "Hide", CharacterAmmoSlot.Show)
    CharacterAmmoSlot:Show()
end

local known = {} -- power types used by abilities in the spellbook
-- Shared with ElvUI.lua (the Hero's bars on ElvUI's player frame): which resources the Hero uses.
-- The spell an action slot holds (its id), or nil. 3.3.5's GetActionInfo gives a spell's spellbook slot second and its
-- id fourth: read as the id, the slot named another spell (rune spells were never dimmed, finishers never known).
local function ActionSpellId(action)
    local kind, id, bookType, spellId = GetActionInfo(action)
    if kind ~= "spell" or not id then
        return nil
    end
    if spellId then
        return spellId
    end
    local link = GetSpellLink(id, bookType or "spell")
    return link and tonumber(link:match("spell:(%d+)"))
end

EmberforgeResources = { known = known, POWER_RUNES = POWER_RUNES, BARS = BARS, ActionSpellId = ActionSpellId }

local container = CreateFrame("Frame", "EmberforgeResourcesFrame", PlayerFrame)
container:SetPoint("TOPLEFT", PlayerFrameManaBar, "BOTTOMLEFT", 0, -6)
container:SetWidth(BAR_WIDTH)
container:SetHeight(1)

for _, info in ipairs(BARS) do
    local bar = CreateFrame("StatusBar", nil, container)
    bar:SetWidth(BAR_WIDTH)
    bar:SetHeight(BAR_HEIGHT)
    bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
    local color = PowerBarColor[info.token]
    bar:SetStatusBarColor(color.r, color.g, color.b)

    bar.bg = bar:CreateTexture(nil, "BACKGROUND")
    bar.bg:SetAllPoints()
    bar.bg:SetTexture(0, 0, 0, 0.6)

    bar.text = bar:CreateFontString(nil, "OVERLAY", "TextStatusBarText")
    bar.text:SetPoint("CENTER", bar, "CENTER", 0, 0)

    info.bar = bar
end

local function ScanSpellbook()
    wipe(known)
    local _, _, offset, numSpells = GetSpellTabInfo(GetNumSpellTabs())
    for index = 1, offset + numSpells do
        local link = GetSpellLink(index, BOOKTYPE_SPELL)
        local spellId = link and tonumber(link:match("spell:(%d+)"))
        if spellId then
            local _, _, _, cost, _, powerType = GetSpellInfo(spellId)
            if powerType == POWER_RUNES or (cost and cost > 0) then
                known[powerType] = true
            end
            -- A rune cost the client patch left to the server (RuneCosts.lua): the client's own data no longer has
            -- it, so the spell shows no rune power type.
            if EmberforgeRuneCosts and EmberforgeRuneCosts[spellId] then
                known[POWER_RUNES] = true
            end
        end
    end
end

-- The pet frame sits under the player frame, where these bars and the runes go: it moves down below them (outside
-- combat: it is a secure frame). Its stock place: 80, -60 from the player frame's top left.
local PET_X, PET_Y = 80, -60
local petY
local function PlacePetFrame(lowest)
    local y = PET_Y
    local bottom, top = lowest and lowest:GetBottom(), PlayerFrame:GetTop()
    if bottom and top then
        y = math.min(PET_Y, math.floor(bottom - top) + 8)
    end
    if y == petY or InCombatLockdown() then
        return
    end
    petY = y
    PetFrame:ClearAllPoints()
    PetFrame:SetPoint("TOPLEFT", PlayerFrame, "TOPLEFT", PET_X, y)
end

local function Layout()
    local previous
    for _, info in ipairs(BARS) do
        local bar = info.bar
        local current = UnitPower("player", info.power)
        if known[info.power] or current > 0 then
            local max = UnitPowerMax("player", info.power)
            bar:SetMinMaxValues(0, max > 0 and max or 1)
            bar:SetValue(current)
            bar.text:SetText(current .. " / " .. max)
            bar:ClearAllPoints()
            if previous then
                bar:SetPoint("TOPLEFT", previous, "BOTTOMLEFT", 0, -BAR_GAP)
            else
                bar:SetPoint("TOPLEFT", container, "TOPLEFT", 0, 0)
            end
            bar:Show()
            previous = bar
        else
            bar:Hide()
        end
    end

    local lowest = previous
    if known[POWER_RUNES] then
        RuneFrame:ClearAllPoints()
        RuneFrame:SetPoint("TOPLEFT", previous or container, "BOTTOMLEFT", -4, -4)
        RuneFrame:Show()
        lowest = RuneFrame
    else
        RuneFrame:Hide()
    end
    PlacePetFrame(lowest)
end

local elapsedSinceUpdate = 0
container:SetScript("OnUpdate", function(_, elapsed)
    -- Energy ticks between events; refresh a few times a second.
    elapsedSinceUpdate = elapsedSinceUpdate + elapsed
    if elapsedSinceUpdate >= 0.1 then
        elapsedSinceUpdate = 0
        Layout()
    end
end)

container:SetScript("OnEvent", function(_, event)
    if event ~= "UNIT_DISPLAYPOWER" then
        ScanSpellbook()
    end
    Layout()
end)
container:RegisterEvent("PLAYER_ENTERING_WORLD")
container:RegisterEvent("SPELLS_CHANGED")
container:RegisterEvent("LEARNED_SPELL_IN_TAB")
container:RegisterEvent("UNIT_DISPLAYPOWER")
container:RegisterEvent("PLAYER_REGEN_ENABLED")
