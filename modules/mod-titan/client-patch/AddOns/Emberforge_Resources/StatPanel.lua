-- Emberforge Resources: the character window's stats, Cataclysm style, for every class.
--
-- A column on the right of the character window (Character tab only), inside the one window CharacterSkin.lua draws:
-- the average item level of what you wear, a standalone number on top; then two sections, each a filter: click its
-- title to choose Attributes, Melee, Ranged, Spell or Defenses (Blizzard's own stat lines and tooltips,
-- UpdatePaperdollStats; every line's tooltip, with what the gear you wear gives of it). Fixed in size, it fits the
-- column: nothing scrolls or is cut. The choices, and whether the
-- column shows (the arrow at the bottom of the model), are kept per character. The 3.3.5 stat area under the model
-- is hidden.
--
-- Each line's tooltip also says where its bonuses come from, as the server counts them (src/stat_breakdown.cpp,
-- addon whispers EFST): talents, runes and Emberforge's own bonuses, gear, buffs, stances and forms, other passives.
-- Armor and Defense show the whole picture: what armor takes off a blow, what each source takes off on top for
-- physical and for spell damage, and what the tank rule leaves of it against creatures.

local _, ns = ...

local CATEGORIES = {
    { key = "PLAYERSTAT_BASE_STATS", text = "Attributes" },
    { key = "PLAYERSTAT_MELEE_COMBAT", text = PLAYERSTAT_MELEE_COMBAT or "Melee" },
    { key = "PLAYERSTAT_RANGED_COMBAT", text = PLAYERSTAT_RANGED_COMBAT or "Ranged" },
    { key = "PLAYERSTAT_SPELL_COMBAT", text = PLAYERSTAT_SPELL_COMBAT or "Spell" },
    { key = "PLAYERSTAT_DEFENSES", text = PLAYERSTAT_DEFENSES or "Defenses" },
}
local DEFAULTS = { "PLAYERSTAT_BASE_STATS", "PLAYERSTAT_MELEE_COMBAT" }
local WIDTH, ROWS, ROW_HEIGHT, HEADER_HEIGHT = 206, 6, 20, 24
local INNER = WIDTH - 20
-- The slots that count for the average (shirt and tabard do not); a two-hander counts for the off hand too.
local SLOTS = { 1, 2, 3, 15, 5, 9, 10, 6, 7, 8, 11, 12, 13, 14, 16, 17, 18 }

local function DB()
    EmberforgeResourcesDB = EmberforgeResourcesDB or {}
    EmberforgeResourcesDB.stats = EmberforgeResourcesDB.stats or {}
    return EmberforgeResourcesDB
end

local panel = CreateFrame("Frame", "EmberforgeStatPanel", PaperDollFrame)
panel:SetWidth(WIDTH)
panel:SetPoint("TOPLEFT", CharacterFrame, "TOPRIGHT", -40, -44)
panel:SetPoint("BOTTOMLEFT", CharacterFrame, "BOTTOMRIGHT", -40, 72)
local shade = panel:CreateTexture(nil, "BACKGROUND")
shade:SetTexture(0, 0, 0, 0.25)
shade:SetAllPoints()

-- A title bar: a rounded box, ember fill under a gold edge (the Classless window's look), its text centered; a
-- filter's has a small gold arrow and lights up under the mouse.
local function Header(text, clickable)
    local header = CreateFrame(clickable and "Button" or "Frame", nil, panel)
    header:SetWidth(INNER)
    header:SetHeight(HEADER_HEIGHT)
    ns.Box(header, ns.BANNER_FILL, ns.BANNER_EDGE)
    header.text = header:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    header.text:SetPoint("CENTER")
    header.text:SetTextColor(unpack(ns.GOLD))
    header.text:SetText(text)
    if clickable then
        local arrow = header:CreateTexture(nil, "ARTWORK")
        arrow:SetTexture(ns.ARROW)
        arrow:SetVertexColor(1, 0.82, 0.4)
        arrow:SetWidth(12)
        arrow:SetHeight(12)
        arrow:SetPoint("RIGHT", -8, 0)
        local hover = header:CreateTexture(nil, "HIGHLIGHT")
        hover:SetTexture(1, 0.6, 0.2, 0.12)
        hover:SetPoint("TOPLEFT", 2, -2)
        hover:SetPoint("BOTTOMRIGHT", -2, 2)
    end
    return header
end

-- Item level: its title, then the number, standalone, big.
local levelHeader = Header("Item Level")
levelHeader:SetPoint("TOP", 0, -6)
local itemLevel = panel:CreateFontString(nil, "ARTWORK", "GameFontNormalHuge")
itemLevel:SetPoint("TOP", levelHeader, "BOTTOM", 0, -8)
itemLevel:SetTextColor(0.75, 0.42, 1)

local function AverageItemLevel()
    local total = 0
    for _, slot in ipairs(SLOTS) do
        local link = GetInventoryItemLink("player", slot)
        if link then
            local level, equipLoc = select(4, GetItemInfo(link)), select(9, GetItemInfo(link))
            total = total + (level or 0)
            -- Nothing in the off hand behind a two-hander: the two-hander counts twice.
            if level and slot == 16 and equipLoc == "INVTYPE_2HWEAPON" and not GetInventoryItemLink("player", 17) then
                total = total + level
            end
        end
    end
    return math.floor(total / #SLOTS + 0.5)
end

-- What the gear worn gives, by stat (GetItemStats' keys), made again when the gear changes.
local gear
local function Gear()
    if gear then
        return gear
    end
    gear = {}
    for slot = 1, 19 do
        local link = GetInventoryItemLink("player", slot)
        local stats = link and GetItemStats and GetItemStats(link)
        for key, amount in pairs(stats or {}) do
            gear[key] = (gear[key] or 0) + amount
        end
    end
    return gear
end

-- A stat line's label (without its colon) to its GetItemStats key.
local GEAR_KEYS = {
    [SPELL_STAT1_NAME or "Strength"] = "ITEM_MOD_STRENGTH_SHORT",
    [SPELL_STAT2_NAME or "Agility"] = "ITEM_MOD_AGILITY_SHORT",
    [SPELL_STAT3_NAME or "Stamina"] = "ITEM_MOD_STAMINA_SHORT",
    [SPELL_STAT4_NAME or "Intellect"] = "ITEM_MOD_INTELLECT_SHORT",
    [SPELL_STAT5_NAME or "Spirit"] = "ITEM_MOD_SPIRIT_SHORT",
    [ARMOR or "Armor"] = "RESISTANCE0_NAME",
    [ATTACK_POWER_TOOLTIP or "Attack Power"] = "ITEM_MOD_ATTACK_POWER_SHORT",
    ["Spell Power"] = "ITEM_MOD_SPELL_POWER_SHORT",
}

-- ---- Where each bonus comes from (src/stat_breakdown.cpp) ---------------------------------------------------------
local BREAKDOWN_PREFIX = "EFST"
local SOURCES = { "Talents", "Runes and Emberforge", "Gear", "Buffs", "Stances and forms", "Other passives" }
local SOURCE_COLORS = { { 0.25, 1, 0.25 }, { 0.75, 0.42, 1 }, { 0.1, 0.8, 1 }, { 1, 0.82, 0 }, { 1, 0.6, 0.3 },
    { 0.8, 0.8, 0.8 } }
local SCHOOLS = { "physical", "holy", "fire", "nature", "frost", "shadow", "arcane" }
-- A key's words: what it is, and how its numbers read (pct: +x%; flat: +x; more: x% more or less; taken: x% less
-- damage taken).
local KEYS = {
    strength = { "Strength", "flat" }, strength_pct = { "Strength", "more" },
    agility = { "Agility", "flat" }, agility_pct = { "Agility", "more" },
    stamina = { "Stamina", "flat" }, stamina_pct = { "Stamina", "more" },
    intellect = { "Intellect", "flat" }, intellect_pct = { "Intellect", "more" },
    spirit = { "Spirit", "flat" }, spirit_pct = { "Spirit", "more" },
    armor = { "armor", "flat" }, armor_pct = { "armor", "pct" },
    dodge = { "dodge", "pct" }, parry = { "parry", "pct" }, block = { "block", "pct" },
    block_value_pct = { "block value", "pct" }, defense = { "defense skill", "flat" },
    health_pct = { "health", "more" },
    ap = { "attack power", "flat" }, ap_pct = { "attack power", "more" },
    rap = { "ranged attack power", "flat" }, rap_pct = { "ranged attack power", "more" },
    melee_crit = { "critical strike chance", "pct" }, melee_hit = { "hit chance", "pct" },
    expertise = { "expertise", "flat" }, melee_haste = { "attack speed", "more" },
    ranged_haste = { "ranged attack speed", "more" }, done_physical = { "physical damage", "more" },
    sp = { "spell power", "flat" }, heal = { "healing power", "flat" }, done_spell = { "spell damage", "more" },
    healing_pct = { "healing done", "more" }, spell_crit = { "spell critical strike chance", "pct" },
    spell_hit = { "spell hit chance", "pct" }, spell_haste = { "casting speed", "more" },
}
for _, school in ipairs(SCHOOLS) do
    KEYS["taken_" .. school] = { school .. " damage taken", "taken" }
end

local breakdown, incoming = {}, nil
local asked = 0

local function AskBreakdown()
    if GetTime() - asked < 1 then
        return
    end
    asked = GetTime()
    SendAddonMessage(BREAKDOWN_PREFIX, "STATS", "WHISPER", UnitName("player"))
end

local function Rounded(value)
    local text = ("%.1f"):format(value)
    return (text:gsub("%.0$", ""))
end

local function Words(key, value)
    local info = KEYS[key]
    if not info then
        return nil
    end
    local name, how = info[1], info[2]
    if how == "flat" then
        return ("%s%d %s"):format(value >= 0 and "+" or "", math.floor(value + (value >= 0 and 0.5 or -0.5)), name)
    elseif how == "pct" then
        return ("%s%s%% %s"):format(value >= 0 and "+" or "", Rounded(value), name)
    elseif how == "taken" then
        return ("%s%% %s %s"):format(Rounded(math.abs(value)), value <= 0 and "less" or "more", name)
    end
    return ("%s%% %s %s"):format(Rounded(math.abs(value)), value >= 0 and "more" or "less", name)
end

-- Each source's words for the keys given, one line a source: "Talents: +2% dodge, 10% less physical damage taken".
local function AddSources(keys)
    local any = false
    for source = 1, #SOURCES do
        local parts = {}
        for _, key in ipairs(keys) do
            local values = breakdown.lines and breakdown.lines[key]
            local value = values and values[source]
            if value and math.abs(value) >= 0.05 then
                parts[#parts + 1] = Words(key, value)
            end
        end
        if #parts > 0 then
            local color = SOURCE_COLORS[source]
            GameTooltip:AddLine(SOURCES[source] .. ": " .. table.concat(parts, ", "), color[1], color[2], color[3],
                true)
            any = true
        end
    end
    return any
end

-- The whole defensive picture: armor, then physical and spell damage taken by source, and what counts against a
-- creature.
local function AddMitigation()
    local armor = breakdown.armor
    if not armor then
        return
    end
    GameTooltip:AddLine(" ")
    GameTooltip:AddLine("Physical damage reduction", 1, 1, 1)
    local cut = armor.counted
    local line = ("Armor: %s%% less (against a level %d enemy)"):format(Rounded(armor.reduction * 100),
        UnitLevel("player"))
    if armor.counted < armor.reduction then
        line = line .. (", counted as %s%% (the 65%% most)"):format(Rounded(armor.counted * 100))
    end
    GameTooltip:AddLine(line, 0.1, 0.8, 1, true)
    AddSources({ "taken_physical" })
    local physical = breakdown.taken.physical
    local kept = (1 - cut) * (physical and physical.counted or 1)
    GameTooltip:AddLine(("All together: %s%% less physical damage from creatures"):format(Rounded((1 - kept) * 100)),
        1, 0.82, 0, true)
    -- Spell damage: the schools that take the same, together.
    local groups, order = {}, {}
    for index = 2, #SCHOOLS do
        local school = SCHOOLS[index]
        local taken = breakdown.taken[school]
        local key = taken and (Rounded(taken.taken * 100) .. "/" .. Rounded(taken.counted * 100)) or "none"
        if not groups[key] then
            groups[key] = { taken = taken, schools = {} }
            order[#order + 1] = key
        end
        table.insert(groups[key].schools, school)
    end
    GameTooltip:AddLine(" ")
    GameTooltip:AddLine("Spell damage reduction", 1, 1, 1)
    for _, key in ipairs(order) do
        local group = groups[key]
        local names = #group.schools == #SCHOOLS - 1 and "Every school" or table.concat(group.schools, ", ")
        names = names:gsub("^%l", string.upper)
        if group.taken then
            local cutBy = (1 - group.taken.taken) * 100
            local text = ("%s: %s%% %s"):format(names, Rounded(math.abs(cutBy)), cutBy >= 0 and "less" or "more")
            if math.abs(group.taken.counted - group.taken.taken) > 0.0005 then
                text = text .. (", counted as %s%% from creatures"):format(Rounded((1 - group.taken.counted) * 100))
            end
            GameTooltip:AddLine(text, 1, 0.82, 0, true)
        else
            GameTooltip:AddLine(names .. ": no reduction", 0.6, 0.6, 0.6, true)
        end
    end
    local keys = {}
    for index = 2, #SCHOOLS do
        keys[#keys + 1] = "taken_" .. SCHOOLS[index]
    end
    AddSources(keys)
    local capped = false
    for _, taken in pairs(breakdown.taken) do
        capped = capped or math.abs(taken.counted - taken.taken) > 0.0005
    end
    if capped then
        GameTooltip:AddLine("Against creatures, damage reduction past 15% counts at a third.", 0.6, 0.6, 0.6, true)
    end
end

-- A line's keys, by its section and its label.
local function RowKeys(category, label)
    label = label:lower()
    local stat = label:match("^(%a+)$")
    if label:find("armor") then
        return { "armor", "armor_pct" }, true
    elseif category == "PLAYERSTAT_BASE_STATS" and KEYS[label .. "_pct"] then
        return { label, label .. "_pct" }
    elseif label:find("defense") then
        return { "defense", "dodge", "parry", "block", "health_pct" }, true
    elseif label:find("dodge") then
        return { "dodge" }
    elseif label:find("parry") then
        return { "parry" }
    elseif label:find("block") then
        return { "block", "block_value_pct" }
    elseif category == "PLAYERSTAT_SPELL_COMBAT" then
        if label:find("heal") then
            return { "heal", "healing_pct" }
        elseif label:find("damage") or label:find("power") then
            return { "sp", "done_spell" }
        elseif label:find("hit") then
            return { "spell_hit" }
        elseif label:find("crit") then
            return { "spell_crit" }
        elseif label:find("haste") then
            return { "spell_haste" }
        end
    elseif category == "PLAYERSTAT_MELEE_COMBAT" or category == "PLAYERSTAT_RANGED_COMBAT" then
        local ranged = category == "PLAYERSTAT_RANGED_COMBAT"
        if label:find("power") then
            return ranged and { "rap", "rap_pct" } or { "ap", "ap_pct" }
        elseif label:find("hit") then
            return { "melee_hit" }
        elseif label:find("crit") then
            return { "melee_crit" }
        elseif label:find("expertise") then
            return { "expertise" }
        elseif label:find("speed") or label:find("haste") then
            return { ranged and "ranged_haste" or "melee_haste" }
        elseif label:find("damage") then
            return { "done_physical" }
        end
    end
    return stat and KEYS[stat] and { stat } or nil
end

local function AddBreakdown(self, name)
    if not self.category or not breakdown.lines then
        return
    end
    local keys, mitigation = RowKeys(self.category, name)
    if not keys then
        return
    end
    if not GameTooltip:IsOwned(self) then
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(name)
    end
    GameTooltip:AddLine(" ")
    GameTooltip:AddLine("Where it comes from", 1, 1, 1)
    if not AddSources(keys) then
        GameTooltip:AddLine("Nothing from talents, runes, gear effects or buffs.", 0.6, 0.6, 0.6, true)
    end
    if mitigation then
        AddMitigation()
    end
end

-- A line's tooltip: Blizzard's own (the script it set, else the text it left on the line), then the gear's share.
local function RowEnter(self)
    if self.blizzardEnter then
        self.blizzardEnter(self)
    elseif self.tooltip then
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetText(self.tooltip)
        if self.tooltip2 then
            GameTooltip:AddLine(self.tooltip2, NORMAL_FONT_COLOR.r, NORMAL_FONT_COLOR.g, NORMAL_FONT_COLOR.b, true)
        end
    end
    local label = self.label and self.label:GetText()
    local name = label and label:gsub(":%s*$", "")
    local key = name and GEAR_KEYS[name]
    local amount = key and Gear()[key]
    if amount and amount ~= 0 then
        if not GameTooltip:IsOwned(self) then
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetText(name)
        end
        GameTooltip:AddLine(("From your gear: %+d %s"):format(amount, name), 0.1, 1, 0.1)
    end
    if name then
        AddBreakdown(self, name)
    end
    if GameTooltip:IsOwned(self) then
        GameTooltip:Show()
    end
end

-- A row: Blizzard's stat frame names (prefix .. index, its Label and StatText), a stripe behind every other one.
local function Row(prefix, index, anchor)
    local row = CreateFrame("Frame", prefix .. index, panel)
    row:SetWidth(INNER)
    row:SetHeight(ROW_HEIGHT)
    row:SetPoint("TOP", anchor, "BOTTOM", 0, index == 1 and -2 or 0)
    row:EnableMouse(true)
    local label = row:CreateFontString(prefix .. index .. "Label", "ARTWORK", "GameFontNormalSmall")
    label:SetPoint("LEFT", 6, 0)
    row.label = label
    local value = row:CreateFontString(prefix .. index .. "StatText", "ARTWORK", "GameFontHighlightSmall")
    value:SetPoint("RIGHT", -6, 0)
    if index % 2 == 1 then
        local stripe = row:CreateTexture(nil, "BACKGROUND")
        stripe:SetTexture(1, 1, 1, 0.06)
        stripe:SetAllPoints()
    end
    row:SetScript("OnLeave", function() GameTooltip:Hide() end)
    return row
end

local menu = CreateFrame("Frame", "EmberforgeStatPanelMenu", UIParent, "UIDropDownMenuTemplate")
local sections = {}

local function Choice(index)
    return DB().stats[index] or DEFAULTS[index]
end

local function CategoryText(key)
    for _, category in ipairs(CATEGORIES) do
        if category.key == key then
            return category.text
        end
    end
    return key
end

local function UpdateSection(index)
    local section = sections[index]
    local key = Choice(index)
    section.header.text:SetText(CategoryText(key))
    -- The rows are shared by every category: what the last one left on them goes first.
    for row = 1, ROWS do
        local frame = _G[section.prefix .. row]
        frame:SetScript("OnEnter", nil)
        frame.tooltip, frame.tooltip2 = nil, nil
        frame.category = key
    end
    if UpdatePaperdollStats then
        UpdatePaperdollStats(section.prefix, key)
    end
    for row = 1, ROWS do
        local frame = _G[section.prefix .. row]
        frame.blizzardEnter = frame:GetScript("OnEnter")
        frame:SetScript("OnEnter", RowEnter)
    end
end

local function Refresh()
    if not panel:IsVisible() then
        return
    end
    itemLevel:SetText(AverageItemLevel())
    AskBreakdown()
    for index in ipairs(sections) do
        UpdateSection(index)
    end
end

-- The two filters, spaced to fill the column.
local anchor = itemLevel
for index = 1, 2 do
    local prefix = "EmberforgeStatPanel" .. index .. "Row"
    local header = Header("", true)
    header:SetPoint("TOP", anchor, "BOTTOM", 0, index == 1 and -14 or -22)
    local section = { header = header, prefix = prefix }
    anchor = header
    for row = 1, ROWS do
        anchor = Row(prefix, row, anchor)
    end
    header:SetScript("OnClick", function(self)
        local items = {}
        for _, category in ipairs(CATEGORIES) do
            items[#items + 1] = {
                text = category.text,
                checked = Choice(index) == category.key,
                func = function()
                    DB().stats[index] = category.key
                    UpdateSection(index)
                end,
            }
        end
        EasyMenu(items, menu, self, 0, 0, "MENU")
    end)
    sections[index] = section
end

-- The arrow at the bottom right of the model: hides or shows the column.
local toggle = CreateFrame("Button", "EmberforgeStatPanelToggle", PaperDollFrame)
toggle:SetWidth(26)
toggle:SetHeight(26)
toggle:SetPoint("BOTTOMRIGHT", CharacterFrame, "BOTTOMRIGHT", -44, 76)
local function SetArrow()
    local shown = not DB().hidden
    local page = shown and "Next" or "Prev"
    toggle:SetNormalTexture("Interface\\Buttons\\UI-SpellbookIcon-" .. page .. "Page-Up")
    toggle:SetPushedTexture("Interface\\Buttons\\UI-SpellbookIcon-" .. page .. "Page-Down")
    toggle:SetHighlightTexture("Interface\\Buttons\\UI-Common-MouseHilight", "ADD")
    if shown then
        panel:Show()
    else
        panel:Hide()
    end
end
toggle:SetScript("OnClick", function()
    DB().hidden = not DB().hidden or nil
    SetArrow()
end)
toggle:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    GameTooltip:SetText(DB().hidden and "Show stats" or "Hide stats")
    GameTooltip:Show()
end)
toggle:SetScript("OnLeave", function() GameTooltip:Hide() end)

-- The 3.3.5 stat area under the model (its dropdowns and two columns) gives way to the column.
local function HideOldStats()
    for _, name in ipairs({ "PlayerStatFrameLeftDropDown", "PlayerStatFrameRightDropDown", "PlayerStatLeftTop",
        "PlayerStatLeftMiddle", "PlayerStatLeftBottom", "PlayerStatRightTop", "PlayerStatRightMiddle",
        "PlayerStatRightBottom" }) do
        if _G[name] then
            _G[name]:Hide()
        end
    end
    for _, side in ipairs({ "Left", "Right" }) do
        for row = 1, ROWS do
            local frame = _G["PlayerStatFrame" .. side .. row]
            if frame then
                frame:Hide()
            end
        end
    end
end

if PaperDollFrame_UpdateStats then
    hooksecurefunc("PaperDollFrame_UpdateStats", function()
        HideOldStats()
        Refresh()
    end)
end
PaperDollFrame:HookScript("OnShow", function()
    HideOldStats()
    SetArrow()
end)
panel:SetScript("OnShow", Refresh)
for _, event in ipairs({ "PLAYER_EQUIPMENT_CHANGED", "UNIT_INVENTORY_CHANGED", "UNIT_STATS", "UNIT_AURA",
    "UNIT_MAXHEALTH", "UNIT_MAXPOWER", "PLAYER_LOGIN", "CHAT_MSG_ADDON" }) do
    panel:RegisterEvent(event)
end
-- The server's breakdown: "B", its lines, "E" (src/stat_breakdown.cpp); a tooltip open on a line is redrawn.
local function Breakdown(message)
    local kind = message:sub(1, 1)
    if message == "B" then
        incoming = { lines = {}, taken = {} }
    elseif not incoming then
        return
    elseif message == "E" then
        breakdown, incoming = incoming, nil
        local owner = GameTooltip:IsShown() and GameTooltip:GetOwner()
        if owner and owner.category and owner:GetParent() == panel then
            RowEnter(owner)
        end
    elseif kind == "D" then
        local school, taken, counted = message:match("^D,(%a+),([%d%.]+),([%d%.]+)$")
        if school then
            incoming.taken[school] = { taken = tonumber(taken), counted = tonumber(counted) }
        end
    elseif kind == "A" then
        local armor, reduction, counted = message:match("^A,([%d%.%-]+),([%d%.]+),([%d%.]+)$")
        if armor then
            incoming.armor = { armor = tonumber(armor), reduction = tonumber(reduction), counted = tonumber(counted) }
        end
    else
        local key, rest = message:match("^([%a_]+),(.*)$")
        if key then
            local values = {}
            for value in rest:gmatch("[^,]+") do
                values[#values + 1] = tonumber(value) or 0
            end
            incoming.lines[key] = values
        end
    end
end

panel:SetScript("OnEvent", function(_, event, unit, message, channel, sender)
    if event == "CHAT_MSG_ADDON" then
        if unit == BREAKDOWN_PREFIX and sender == UnitName("player") then
            Breakdown(message)
        end
        return
    end
    if event == "PLAYER_EQUIPMENT_CHANGED" or event == "UNIT_INVENTORY_CHANGED" then
        gear = nil
    end
    if event == "PLAYER_LOGIN" then
        SetArrow()
    elseif not unit or unit == "player" then
        Refresh()
    end
end)
