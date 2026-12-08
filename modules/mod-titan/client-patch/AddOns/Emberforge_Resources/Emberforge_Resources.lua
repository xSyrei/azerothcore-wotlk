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
-- Scaled gear (the Smoldering Adventurer's Cache's, items 912000-915059: tools/scaling/scaled_gear.py) gets its tag
-- above it, in the green of "Heroic", as later expansions tag a tier piece; the Firepit's Fireforged gear
-- (916000-919773: tools/scaling/firepit_gear.py) its own, in ember, and a Titanforged piece's in gold.
do
    local ITEM_LEVEL_COLOR = "|cffffd100"
    local TAG_COLOR = "|cff1eff00"
    -- A Fireforged piece's Titanforged template: its own + FIREFORGED_TITAN (src/firepit_gear.h TITAN_OFFSET).
    local FIREFORGED_FIRST, FIREFORGED_TITAN, FIREFORGED_LAST = 916000, 1887, 919773
    -- Firepit Tier II's tier sets (src/firepit_gear.h TIER_SET_FIRST) and its suffixes (TIER2_SUFFIX).
    local TIER_SET_FIRST, TIER_SET_LAST = 1040000, 1041479
    local TIER2_SUFFIX_FIRST, TIER2_SUFFIX_LAST = 22100, 22108
    local TAGS = {
        { first = 912000, last = 915059, text = "Leveling Scaled", color = TAG_COLOR },
    }
    local function Tag(link)
        local id = tonumber(link:match("item:(%d+)"))
        for _, tag in ipairs(TAGS) do
            if id and id >= tag.first and id <= tag.last then
                return tag.color .. tag.text .. "|r\n"
            end
        end
        -- Firepit Tier II: a tier set piece, or a piece with a Tier II suffix (a quarter more stats).
        local suffix = tonumber(link:match("item:%d+:%-?%d+:%-?%d+:%-?%d+:%-?%d+:%-?%d+:(%-?%d+)"))
        local tier2 = (id and id >= TIER_SET_FIRST and id <= TIER_SET_LAST)
            or (suffix and -suffix >= TIER2_SUFFIX_FIRST and -suffix <= TIER2_SUFFIX_LAST)
        local tier2Tag = tier2 and "|cffff4020Firepit Tier II|r\n" or ""
        if id and id >= FIREFORGED_FIRST and id <= FIREFORGED_LAST then
            local titan = id >= FIREFORGED_FIRST + FIREFORGED_TITAN
            return tier2Tag .. (titan and "|cffffcc33Titanforged Fireforged|r\n" or "|cffff7f2aFireforged|r\n")
        end
        return tier2Tag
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
        line:SetText(Tag(link) .. ITEM_LEVEL_COLOR .. "Item Level " .. itemLevel .. "|r"
            .. (text and ("\n" .. text) or ""))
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
