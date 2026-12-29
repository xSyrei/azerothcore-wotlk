-- Emberforge Upgrade: the Item Upgrade window, opened by talking to an Upgrade Forgemaster (every capital, Shattrath
-- and Dalaran). Emblems of Heroism take a piece of Heroic Dungeon gear up from 0/8 to 8/8, item level 120 to 150. Top:
-- the piece (click its icon for any Heroic piece you wear or carry), its name and rank, and "Upgrade To:" (any rank
-- above it, several at once). Below: its numbers now and at that rank, the cost, and the Upgrade button; the Emblems
-- held in the strip at the bottom. The look is the later Item Upgrade frame's, in this add-on's own art (Art/).
--
-- The server (mod-titan, src/heroic_upgrades.cpp) talks in addon whispers to the player, prefix EFUP:
--   from server  S,<Emblems>,<cap first>,<cap kinds>,<cap heroic>,<upgrade first>,<ranks>,<items>,<item level at 0>,
--                  <item level at the top rank>,<first rank's cost>,<cost step>     the state
--                O   open the window
--                R,<entry>,<rank>,<item level>,<armor>,<dps x10>,<stat>=<value>,...   a rank's numbers
--                D,<entry>   all ranks sent        U,<entry>   the upgrade is done (the piece is now that entry)
--   to server    PV,<bag>,<slot>,<entry>   the piece's numbers, rank by rank
--                UP,<bag>,<slot>,<entry>,<rank>   upgrade it to that rank
--   (bag -1: worn, slot 1-19; bag 0-4: the bags, slot from 1)

local PREFIX = "EFUP"
local ART = "Interface\\AddOns\\Emberforge_Upgrade\\Art\\"
local EMBLEM = 40752
local EMBLEM_ICON = "Interface\\Icons\\Spell_Holy_ProclaimChampion_02"
local WIDTH, HEIGHT = 820, 560
local GOLD, WHITE = { 1, 0.82, 0 }, { 1, 1, 1 }
local SUBTEXT = { 0.86, 0.64, 0.32 }
local GREEN = { 0.12, 1, 0 }
local RED = { 1, 0.3, 0.25 }
local GREY = { 0.55, 0.55, 0.55 }
local POPUP_FILL, POPUP_EDGE = { 0.03, 0.03, 0.04, 0.97 }, { 0.46, 0.43, 0.38, 1 }

-- The server's numbers (S); these until it sends them (tools/scaling/dungeon_gear.py).
local state = { emblems = 0, capFirst = 1200000, capKinds = 2, capHeroic = 1, upgradeFirst = 1210000, ranks = 8,
    items = 10000, baseLevel = 120, topLevel = 150, firstCost = 5, costStep = 3 }
-- The piece in the window: where it is, its entry and rank, the rank picked, and its numbers by rank (R).
local selected = nil
-- A rank's item level: even steps from the heroic copy's to the top rank's, rounded (DungeonGear::UpgradeItemLevel).
local function LevelAt(rank)
    return state.baseLevel + math.floor(((state.topLevel - state.baseLevel) * rank * 2 + state.ranks)
        / (state.ranks * 2))
end
local preview = {}

local STAT_NAMES = {
    [1] = "Health", [2] = "Mana", [3] = "Agility", [4] = "Strength", [5] = "Intellect", [6] = "Spirit",
    [7] = "Stamina", [12] = "Defense Rating", [13] = "Dodge Rating", [14] = "Parry Rating", [15] = "Block Rating",
    [16] = "Hit Rating", [17] = "Hit Rating", [18] = "Hit Rating", [19] = "Critical Strike Rating",
    [20] = "Critical Strike Rating", [21] = "Critical Strike Rating", [28] = "Haste Rating", [29] = "Haste Rating",
    [30] = "Haste Rating", [31] = "Hit Rating", [32] = "Critical Strike Rating", [35] = "Resilience Rating",
    [36] = "Haste Rating", [37] = "Expertise Rating", [38] = "Attack Power", [39] = "Ranged Attack Power",
    [41] = "Spell Healing", [42] = "Spell Damage", [43] = "Mana per 5 sec.", [44] = "Armor Penetration Rating",
    [45] = "Spell Power", [46] = "Health per 5 sec.", [47] = "Spell Penetration", [48] = "Block Value",
}
local STAT_ORDER = { [4] = 1, [3] = 2, [7] = 3, [5] = 4, [6] = 5 }   -- the primary stats first, then by id

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

-- A piece's rank by its entry (nil: not Heroic Dungeon gear).
local function RankOf(entry)
    if not entry then
        return nil
    end
    local capLast = state.capFirst + state.items * state.capKinds - 1
    if entry >= state.capFirst and entry <= capLast then
        return (entry - state.capFirst) % state.capKinds == state.capHeroic and 0 or nil
    end
    local upgradeLast = state.upgradeFirst + state.items * state.ranks - 1
    if entry >= state.upgradeFirst and entry <= upgradeLast then
        return (entry - state.upgradeFirst) % state.ranks + 1
    end
    return nil
end

-- A piece's item (its index in the dungeon items: the same through every rank).
local function IndexOf(entry)
    local rank = RankOf(entry)
    if not rank then
        return nil
    elseif rank == 0 then
        return math.floor((entry - state.capFirst) / state.capKinds)
    end
    return math.floor((entry - state.upgradeFirst) / state.ranks)
end

-- Emblems from rank `from` to rank `to`.
local function Cost(from, to)
    local cost = 0
    for rank = from + 1, to do
        cost = cost + state.firstCost + (rank - 1) * state.costStep
    end
    return cost
end

local function EntryOf(link)
    return link and tonumber(link:match("item:(%d+)"))
end

-- Every Heroic piece worn or carried: { bag, slot, link, entry, rank }, worn first.
local function HeroicPieces()
    local pieces = {}
    for slot = 1, 19 do
        local link = GetInventoryItemLink("player", slot)
        local entry = EntryOf(link)
        local rank = RankOf(entry)
        if rank then
            pieces[#pieces + 1] = { bag = -1, slot = slot, link = link, entry = entry, rank = rank }
        end
    end
    for bag = 0, 4 do
        for slot = 1, GetContainerNumSlots(bag) or 0 do
            local link = GetContainerItemLink(bag, slot)
            local entry = EntryOf(link)
            local rank = RankOf(entry)
            if rank then
                pieces[#pieces + 1] = { bag = bag, slot = slot, link = link, entry = entry, rank = rank }
            end
        end
    end
    return pieces
end

local function LinkAt(bag, slot)
    if bag == -1 then
        return GetInventoryItemLink("player", slot)
    end
    return GetContainerItemLink(bag, slot)
end

-- Window ------------------------------------------------------------------------------------------------------------
-- Drawn after the later Item Upgrade frame with this add-on's own art (Art/, drawn by
-- client-patch/build_upgrade_art.py, which also composes a mockup from the same numbers as L below): the frame is one
-- texture (stone, title bar, header, divider, both panels, the currency strip), the rest drawn over it.

-- The layout (x right, y down from the window's top left), shared with client-patch/build_upgrade_art.py.
local L = {
    title = 11, close = { WIDTH - 26, 1, 24 }, portrait = { -16, -16, 78 },
    icon = { 250, 50, 64 }, name = { 346, 46 }, level = { 346, 96 }, to = { 346, 126 }, drop = { 438, 114, 128, 28 },
    left = { 24, 196, 362, 230 }, right = { WIDTH - 24 - 362, 196, 362, 230 }, chevron = { WIDTH / 2, 289, 26, 44 },
    cost = 446, button = { (WIDTH - 188) / 2, 468, 188, 24 }, strip = { 10, 524, WIDTH - 20, 22 },
}
local FONT = "Fonts\\FRIZQT__.TTF"
local HEAD = { 0.78, 0.78, 0.78 }
local LINE_STEP, LINES = 20, 10

local function Text(parent, size, color)
    local text = parent:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    text:SetFont(FONT, size)
    text:SetShadowOffset(1, -1)
    text:SetTextColor(unpack(color or WHITE))
    return text
end

local function Art(parent, layer, file, x, y, width, height)
    local texture = parent:CreateTexture(nil, layer)
    texture:SetTexture(ART .. file)
    texture:SetWidth(width)
    texture:SetHeight(height)
    texture:SetPoint("TOPLEFT", x, -y)
    return texture
end

-- A flat box: a fill and a one pixel edge (the pickers).
local function Flat(target, fill, edge)
    local back = target:CreateTexture(nil, "BACKGROUND")
    back:SetTexture(unpack(fill))
    back:SetAllPoints()
    for _, side in ipairs({ { "TOPLEFT", "TOPRIGHT", nil, 1 }, { "BOTTOMLEFT", "BOTTOMRIGHT", nil, 1 },
        { "TOPLEFT", "BOTTOMLEFT", 1 }, { "TOPRIGHT", "BOTTOMRIGHT", 1 } }) do
        local line = target:CreateTexture(nil, "BORDER")
        line:SetTexture(unpack(edge))
        line:SetPoint(side[1])
        line:SetPoint(side[2])
        if side[3] then
            line:SetWidth(side[3])
        else
            line:SetHeight(side[4])
        end
    end
end

local function EmblemIcon()
    return GetItemIcon and GetItemIcon(EMBLEM) or EMBLEM_ICON
end

local function QualityColor(link)
    local _, _, quality = GetItemInfo(link)
    local r, g, b = GetItemQualityColor(quality or 4)
    return r, g, b
end

local frame = CreateFrame("Frame", "EmberforgeUpgrade", UIParent)
frame:SetWidth(WIDTH)
frame:SetHeight(HEIGHT)
frame:SetPoint("CENTER")
frame:SetFrameStrata("HIGH")
frame:SetScale(0.82)                -- the layout is drawn at 820x560; shown about 670x460
frame:SetToplevel(true)
frame:EnableMouse(true)
frame:SetMovable(true)
frame:SetClampedToScreen(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", frame.StartMoving)
frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeUpgrade")     -- Escape closes it

local back = frame:CreateTexture(nil, "BACKGROUND")
back:SetTexture(ART .. "Frame")
back:SetTexCoord(0, WIDTH / 1024, 0, HEIGHT / 1024)
back:SetAllPoints()

-- The round portrait (the piece's icon, else the Emblem's) in its ring, over the top left corner.
local portrait = frame:CreateTexture(nil, "ARTWORK")
portrait:SetWidth(L.portrait[3] * 0.8)
portrait:SetHeight(L.portrait[3] * 0.8)
portrait:SetPoint("CENTER", frame, "TOPLEFT", L.portrait[1] + L.portrait[3] / 2,
    -L.portrait[2] - L.portrait[3] / 2)
Art(frame, "OVERLAY", "PortraitRing", L.portrait[1], L.portrait[2], L.portrait[3],
    L.portrait[3])

local title = Text(frame, 12, GOLD)
title:SetPoint("CENTER", frame, "TOP", 0, -L.title)
title:SetText("Item Upgrade")

local close = CreateFrame("Button", nil, frame)
close:SetWidth(L.close[3])
close:SetHeight(L.close[3])
close:SetPoint("TOPLEFT", L.close[1], -L.close[2])
close:SetNormalTexture(ART .. "Close")
close:SetPushedTexture(ART .. "CloseDown")
close:SetHighlightTexture(ART .. "CloseHilite", "ADD")
close:SetScript("OnClick", function() frame:Hide() end)

-- The piece: its icon in the bronze frame (click: pick another), name, level, "Upgrade To:" and its dropdown.
local itemButton = CreateFrame("Button", "EmberforgeUpgradeItem", frame)
itemButton:SetWidth(L.icon[3])
itemButton:SetHeight(L.icon[3])
itemButton:SetPoint("TOPLEFT", L.icon[1], -L.icon[2])
local itemIcon = itemButton:CreateTexture(nil, "ARTWORK")
itemIcon:SetAllPoints()
itemIcon:SetTexture("Interface\\PaperDoll\\UI-Backpack-EmptySlot")
itemButton:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
Art(itemButton, "OVERLAY", "IconFrame", -12, -12, L.icon[3] + 24, L.icon[3] + 24)
local itemName = Text(frame, 19, WHITE)
itemName:SetPoint("TOPLEFT", L.name[1], -L.name[2])
itemName:SetWidth(WIDTH - L.name[1] - 30)
itemName:SetJustifyH("LEFT")
local itemRank = Text(frame, 13, WHITE)
itemRank:SetPoint("TOPLEFT", L.level[1], -L.level[2])
itemRank:SetJustifyH("LEFT")

local toLabel = Text(frame, 13, WHITE)
toLabel:SetPoint("LEFT", frame, "TOPLEFT", L.to[1], -L.to[2])
toLabel:SetText("Upgrade To:")
local rankButton = CreateFrame("Button", "EmberforgeUpgradeRank", frame)
rankButton:SetWidth(L.drop[3])
rankButton:SetHeight(L.drop[4])
rankButton:SetPoint("TOPLEFT", L.drop[1], -L.drop[2])
local dropBack = rankButton:CreateTexture(nil, "BACKGROUND")
dropBack:SetTexture(ART .. "Dropdown")
dropBack:SetTexCoord(0, 1, 0, 28 / 32)
dropBack:SetAllPoints()
local dropHilite = rankButton:CreateTexture(nil, "HIGHLIGHT")
dropHilite:SetTexture(ART .. "DropdownHilite")
dropHilite:SetTexCoord(0, 1, 0, 28 / 32)
dropHilite:SetAllPoints()
local rankText = Text(rankButton, 12, WHITE)
rankText:SetPoint("LEFT", 10, 0)
local rankArrow = rankButton:CreateTexture(nil, "ARTWORK")
rankArrow:SetTexture(ART .. "DropButton")
rankArrow:SetWidth(22)
rankArrow:SetHeight(22)
rankArrow:SetPoint("RIGHT", -3, 0)

-- Current and Upgrade: the piece's lines now and at the rank picked, in the frame's two panels.
local function Column(box, heading)
    local panel = CreateFrame("Frame", nil, frame)
    panel:SetWidth(box[3])
    panel:SetHeight(box[4])
    panel:SetPoint("TOPLEFT", box[1], -box[2])
    local head = Text(panel, 13, HEAD)
    head:SetPoint("TOPLEFT", 10, -10)
    head:SetText(heading)
    panel.lines = {}
    for index = 1, LINES do
        local line = Text(panel, 13, WHITE)
        line:SetPoint("TOPLEFT", 10, -10 - index * LINE_STEP)
        line:SetWidth(box[3] - 20)
        line:SetJustifyH("LEFT")
        panel.lines[index] = line
    end
    return panel
end
local current = Column(L.left, "Current:")
local upgrade = Column(L.right, "Upgrade:")
local arrow = Art(frame, "OVERLAY", "Chevron", L.chevron[1] - L.chevron[3] / 2, L.chevron[2] - L.chevron[4] / 2,
    L.chevron[3], L.chevron[4])

local hint = Text(current, 13, SUBTEXT)
hint:SetPoint("TOPLEFT", 10, -10 - LINE_STEP)
hint:SetWidth(L.left[3] - 20)
hint:SetJustifyH("LEFT")

-- Total Cost, the button, the Emblems held (the strip at the bottom).
local costLabel = Text(frame, 13, WHITE)
costLabel:SetPoint("RIGHT", frame, "TOPLEFT", WIDTH / 2 - 4, -L.cost)
costLabel:SetText("Total Cost:")
local costText = Text(frame, 13, WHITE)
costText:SetPoint("LEFT", frame, "TOPLEFT", WIDTH / 2 + 4, -L.cost)
local costIcon = frame:CreateTexture(nil, "ARTWORK")
costIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
costIcon:SetWidth(16)
costIcon:SetHeight(16)
costIcon:SetPoint("LEFT", costText, "RIGHT", 4, 0)

local button = CreateFrame("Button", "EmberforgeUpgradeButton", frame)
button:SetWidth(L.button[3])
button:SetHeight(L.button[4])
button:SetPoint("TOPLEFT", L.button[1], -L.button[2])
local buttonBack = button:CreateTexture(nil, "BACKGROUND")
buttonBack:SetAllPoints()
-- Lit under the text (BORDER, shown on hover while it can be pressed): a HIGHLIGHT texture drew over the label.
local buttonLit = button:CreateTexture(nil, "BORDER")
buttonLit:SetTexture(ART .. "ButtonLit")
buttonLit:SetAllPoints()
buttonLit:Hide()
button:SetScript("OnEnter", function(self)
    if self:IsEnabled() then
        buttonLit:Show()
    end
end)
button:SetScript("OnLeave", function() buttonLit:Hide() end)
local buttonText = Text(button, 13, GOLD)
buttonText:SetPoint("CENTER", 0, 0)
buttonText:SetText("Upgrade")

local balance = CreateFrame("Frame", nil, frame)
balance:SetWidth(120)
balance:SetHeight(L.strip[4])
balance:SetPoint("TOPRIGHT", frame, "TOPLEFT", L.strip[1] + L.strip[3] - 4, -L.strip[2])
local balanceIcon = balance:CreateTexture(nil, "ARTWORK")
balanceIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
balanceIcon:SetWidth(16)
balanceIcon:SetHeight(16)
balanceIcon:SetPoint("RIGHT", -2, 0)
local balanceText = Text(balance, 12, WHITE)
balanceText:SetPoint("RIGHT", balanceIcon, "LEFT", -4, 0)
balance:EnableMouse(true)
balance:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_TOPLEFT")
    GameTooltip:AddLine("Emblem of Heroism", 0.64, 0.21, 0.93)
    GameTooltip:AddLine("Every heroic dungeon boss gives 1, its last boss 3.", 1, 1, 1, true)
    GameTooltip:Show()
end)
balance:SetScript("OnLeave", function() GameTooltip:Hide() end)

-- Pickers ----------------------------------------------------------------------------------------------------------

local function Popup(name, anchor, width)
    local popup = CreateFrame("Frame", name, frame)
    popup:SetFrameStrata("DIALOG")
    popup:SetWidth(width)
    popup:SetHeight(60)
    popup:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -4)
    popup:EnableMouse(true)
    Flat(popup, POPUP_FILL, POPUP_EDGE)
    popup:Hide()
    return popup
end

-- The pieces: a grid of icons, each with its rank.
local GRID_COLUMNS, GRID_SIZE, GRID_GAP = 8, 36, 6
local PICKER_WIDTH = 2 * 12 + GRID_COLUMNS * (GRID_SIZE + GRID_GAP) - GRID_GAP
local itemPicker = Popup("EmberforgeUpgradeItems", itemButton, PICKER_WIDTH)
local pickerTitle = Text(itemPicker, 12, GOLD)
pickerTitle:SetPoint("TOPLEFT", 12, -10)
pickerTitle:SetText("Heroic Dungeon gear")
local pickerEmpty = Text(itemPicker, 12, SUBTEXT)
pickerEmpty:SetPoint("TOPLEFT", 12, -30)
pickerEmpty:SetWidth(itemPicker:GetWidth() - 24)
pickerEmpty:SetJustifyH("LEFT")
pickerEmpty:SetText("You have no Heroic Dungeon gear. Heroic dungeon bosses drop it.")
local pickerButtons = {}

local Select     -- below

local function PickerButton(index)
    if pickerButtons[index] then
        return pickerButtons[index]
    end
    local slot = CreateFrame("Button", nil, itemPicker)
    slot:SetWidth(GRID_SIZE)
    slot:SetHeight(GRID_SIZE)
    local column, row = (index - 1) % GRID_COLUMNS, math.floor((index - 1) / GRID_COLUMNS)
    slot:SetPoint("TOPLEFT", 12 + column * (GRID_SIZE + GRID_GAP), -30 - row * (GRID_SIZE + GRID_GAP))
    slot.icon = slot:CreateTexture(nil, "ARTWORK")
    slot.icon:SetAllPoints()
    slot:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    slot.rank = Text(slot, 11, GREEN)
    slot.rank:SetPoint("BOTTOMRIGHT", -1, 2)
    slot:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:SetHyperlink(self.piece.link)
        GameTooltip:Show()
    end)
    slot:SetScript("OnLeave", function() GameTooltip:Hide() end)
    slot:SetScript("OnClick", function(self)
        itemPicker:Hide()
        Select(self.piece)
    end)
    pickerButtons[index] = slot
    return slot
end

local function ShowItemPicker()
    local pieces = HeroicPieces()
    for index, piece in ipairs(pieces) do
        local slot = PickerButton(index)
        slot.piece = piece
        slot.icon:SetTexture(GetItemIcon(piece.entry) or select(10, GetItemInfo(piece.link)))
        slot.rank:SetText(piece.rank .. "/" .. state.ranks)
        slot:Show()
    end
    for index = #pieces + 1, #pickerButtons do
        pickerButtons[index]:Hide()
    end
    if #pieces == 0 then
        pickerEmpty:Show()
        itemPicker:SetHeight(64)
    else
        pickerEmpty:Hide()
        itemPicker:SetHeight(42 + math.ceil(#pieces / GRID_COLUMNS) * (GRID_SIZE + GRID_GAP))
    end
    itemPicker:Show()
end

-- The ranks above the piece's: each with its item level and its cost from where the piece is.
local rankPicker = Popup("EmberforgeUpgradeRanks", rankButton, 250)
local rankRows = {}

local Refresh    -- below

local function RankRow(index)
    if rankRows[index] then
        return rankRows[index]
    end
    local row = CreateFrame("Button", nil, rankPicker)
    row:SetWidth(rankPicker:GetWidth() - 16)
    row:SetHeight(22)
    row:SetPoint("TOPLEFT", 8, -8 - (index - 1) * 23)
    local lit = row:CreateTexture(nil, "HIGHLIGHT")
    lit:SetTexture(1, 0.82, 0.3, 0.14)
    lit:SetAllPoints()
    row.name = Text(row, 12, WHITE)
    row.name:SetPoint("LEFT", 6, 0)
    row.level = Text(row, 11, GOLD)
    row.level:SetPoint("LEFT", 84, 0)
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    row.icon:SetWidth(14)
    row.icon:SetHeight(14)
    row.icon:SetPoint("RIGHT", -4, 0)
    row.cost = Text(row, 12, { 1, 1, 1 })
    row.cost:SetPoint("RIGHT", row.icon, "LEFT", -4, 0)
    row:SetScript("OnClick", function(self)
        rankPicker:Hide()
        if selected then
            selected.target = self.rankValue
            Refresh()
        end
    end)
    rankRows[index] = row
    return row
end

local function ShowRankPicker()
    if not selected or selected.rank >= state.ranks then
        return
    end
    local count = 0
    for rank = selected.rank + 1, state.ranks do
        count = count + 1
        local row = RankRow(count)
        local cost = Cost(selected.rank, rank)
        row.rankValue = rank
        row.name:SetText("Level " .. rank .. "/" .. state.ranks)
        row.level:SetText("Item Level " .. LevelAt(rank))
        row.cost:SetText(cost)
        row.cost:SetTextColor(unpack(cost <= state.emblems and { 1, 1, 1 } or RED))
        row.icon:SetTexture(EmblemIcon())
        row:Show()
    end
    for index = count + 1, #rankRows do
        rankRows[index]:Hide()
    end
    rankPicker:SetHeight(16 + count * 23)
    rankPicker:Show()
end

itemButton:SetScript("OnClick", function()
    rankPicker:Hide()
    if itemPicker:IsShown() then
        itemPicker:Hide()
    else
        ShowItemPicker()
    end
end)
itemButton:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
    if selected then
        GameTooltip:SetHyperlink(selected.link)
    else
        GameTooltip:AddLine("Choose a piece", 1, 1, 1)
        GameTooltip:AddLine("Any Heroic Dungeon gear you wear or carry.", unpack(SUBTEXT))
    end
    GameTooltip:Show()
end)
itemButton:SetScript("OnLeave", function() GameTooltip:Hide() end)
rankButton:SetScript("OnClick", function()
    itemPicker:Hide()
    if rankPicker:IsShown() then
        rankPicker:Hide()
    else
        ShowRankPicker()
    end
end)
frame:SetScript("OnHide", function()
    itemPicker:Hide()
    rankPicker:Hide()
    StaticPopup_Hide("EMBERFORGE_UPGRADE")
end)

-- Showing it -------------------------------------------------------------------------------------------------------

local function SortedStats(stats)
    local list = {}
    for stat in pairs(stats) do
        list[#list + 1] = stat
    end
    table.sort(list, function(a, b)
        local orderA, orderB = STAT_ORDER[a] or (100 + a), STAT_ORDER[b] or (100 + b)
        return orderA < orderB
    end)
    return list
end

-- A column's lines (as the item's tooltip has them): its name, item level, rank, armor, damage a second and stats;
-- `base` (the current numbers) shows the gains, the number and its gain in green.
local function FillColumn(column, numbers, rank, base)
    local lines = {}
    local function Number(now, before, format)
        local shown = (format or "%d"):format(now)
        if base and before and now > before then
            return "|cff1eff00" .. shown .. " (+" .. (format or "%d"):format(now - before) .. ")|r"
        end
        return shown
    end
    if numbers then
        local r, g, b = QualityColor(selected.link)
        lines[#lines + 1] = ("|cff%02x%02x%02x%s|r"):format(r * 255, g * 255, b * 255,
            GetItemInfo(selected.link) or selected.link:match("%[(.-)%]") or "?")
        lines[#lines + 1] = "|cffffd100Item Level|r " .. Number(numbers.level, base and base.level)
        lines[#lines + 1] = "|cffffd100Upgrade Level: " .. rank .. "/" .. state.ranks .. "|r"
        if numbers.armor > 0 then
            lines[#lines + 1] = Number(numbers.armor, base and base.armor) .. " Armor"
        end
        if numbers.dps > 0 then
            lines[#lines + 1] = Number(numbers.dps / 10, base and base.dps and base.dps / 10, "%.1f")
                .. " Damage per Second"
        end
        for _, stat in ipairs(SortedStats(numbers.stats)) do
            lines[#lines + 1] = Number(numbers.stats[stat], base and base.stats[stat]) .. " "
                .. (STAT_NAMES[stat] or ("Stat " .. stat))
        end
    end
    for index, line in ipairs(column.lines) do
        if lines[index] then
            line:SetText(lines[index])
            line:Show()
        else
            line:Hide()
        end
    end
end

local function SetButton(enabled)
    if enabled then
        buttonBack:SetTexture(ART .. "Button")
        buttonText:SetTextColor(unpack(GOLD))
        button:Enable()
    else
        buttonBack:SetTexture(ART .. "ButtonOff")
        buttonText:SetTextColor(unpack(GREY))
        buttonLit:Hide()
        button:Disable()
    end
end

function Refresh()
    balanceIcon:SetTexture(EmblemIcon())
    costIcon:SetTexture(EmblemIcon())
    balanceText:SetText(state.emblems)
    if not selected then
        SetPortraitToTexture(portrait, EmblemIcon())
        itemIcon:SetTexture("Interface\\PaperDoll\\UI-Backpack-EmptySlot")
        itemName:SetText("Choose a piece")
        itemName:SetTextColor(unpack(WHITE))
        itemRank:SetText("Click the slot for your Heroic Dungeon gear.")
        rankText:SetText("--")
        FillColumn(current, nil)
        FillColumn(upgrade, nil)
        hint:SetText("Heroic dungeon bosses drop Heroic Dungeon gear at item level " .. state.baseLevel
            .. ". Each upgrade raises it, up to item level " .. state.topLevel .. " at " .. state.ranks .. "/"
            .. state.ranks .. ".")
        hint:Show()
        costText:SetText("--")
        costIcon:Hide()
        SetButton(false)
        return
    end
    hint:Hide()
    costIcon:Show()
    local icon = GetItemIcon(selected.entry) or select(10, GetItemInfo(selected.link))
    SetPortraitToTexture(portrait, icon)
    itemIcon:SetTexture(icon)
    itemName:SetText(GetItemInfo(selected.link) or selected.link:match("%[(.-)%]") or "?")
    itemName:SetTextColor(QualityColor(selected.link))
    local top = state.topLevel
    itemRank:SetText("Level " .. selected.rank .. "/" .. state.ranks .. "  "
        .. LevelAt(selected.rank) .. " |cff808080(" .. state.baseLevel .. "-" .. top
        .. ")|r")
    local target = selected.target
    local now = preview[selected.rank]
    FillColumn(current, now, selected.rank)
    if selected.rank >= state.ranks then
        rankText:SetText("Fully upgraded")
        FillColumn(upgrade, nil)
        upgrade.lines[1]:SetText("|cff1eff00This piece is fully upgraded.|r")
        upgrade.lines[1]:Show()
        costText:SetText("--")
        costIcon:Hide()
        SetButton(false)
        return
    end
    rankText:SetText("Level " .. target .. "/" .. state.ranks)
    FillColumn(upgrade, preview[target], target, now)
    local cost = Cost(selected.rank, target)
    costText:SetText(cost)
    costText:SetTextColor(unpack(cost <= state.emblems and WHITE or RED))
    SetButton(cost <= state.emblems)
end

-- The piece picked: its numbers asked of the server, the next rank picked.
function Select(piece)
    if not piece then
        selected = nil
        preview = {}
        Refresh()
        return
    end
    local keep = selected and selected.bag == piece.bag and selected.slot == piece.slot
        and selected.entry == piece.entry and selected.target
    selected = { bag = piece.bag, slot = piece.slot, link = piece.link, entry = piece.entry, rank = piece.rank }
    selected.target = keep or math.min(piece.rank + 1, state.ranks)
    if selected.target <= selected.rank then
        selected.target = math.min(selected.rank + 1, state.ranks)
    end
    preview = {}
    Send("PV," .. piece.bag .. "," .. piece.slot .. "," .. piece.entry)
    Refresh()
end

-- After the bags or gear change: the piece followed (it may have moved), else the first one worn or carried.
local function Rescan()
    if not frame:IsShown() then
        return
    end
    local pieces = HeroicPieces()
    if selected then
        local link = LinkAt(selected.bag, selected.slot)
        local entry = EntryOf(link)
        if entry == selected.entry then
            selected.link = link
            Refresh()
            return
        elseif IndexOf(entry) and IndexOf(entry) == IndexOf(selected.entry) then
            -- the same piece, upgraded
            Select({ bag = selected.bag, slot = selected.slot, link = link, entry = entry, rank = RankOf(entry) })
            return
        end
        for _, piece in ipairs(pieces) do
            if piece.link == selected.link then
                Select(piece)
                return
            end
        end
    end
    Select(pieces[1])
end

StaticPopupDialogs["EMBERFORGE_UPGRADE"] = {
    -- The whole question as one argument: 3.3.5's StaticPopup_Show formats two (the third is its data), and a
    -- third %s made the popup fail to open (the Upgrade button did nothing).
    text = "%s",
    button1 = ACCEPT,
    button2 = CANCEL,
    OnAccept = function(_, data)
        Send("UP," .. data.bag .. "," .. data.slot .. "," .. data.entry .. "," .. data.target)
    end,
    timeout = 0,
    whileDead = false,
    hideOnEscape = true,
}
button:SetScript("OnClick", function()
    if not selected or selected.rank >= state.ranks then
        return
    end
    local cost = Cost(selected.rank, selected.target)
    if cost > state.emblems then
        return
    end
    local dialog = StaticPopup_Show("EMBERFORGE_UPGRADE", ("Upgrade %s to Heroic Dungeon %d/%d for %d Emblems of "
        .. "Heroism?"):format(selected.link or "this piece", selected.target, state.ranks, cost))
    if dialog then
        dialog.data = { bag = selected.bag, slot = selected.slot, entry = selected.entry, target = selected.target }
    end
end)

-- Server messages --------------------------------------------------------------------------------------------------

local function Fields(message)
    local fields = {}
    for value in (message .. ","):gmatch("([^,]*),") do
        fields[#fields + 1] = value
    end
    return fields
end

local function OnServerMessage(message)
    local fields = Fields(message)
    local kind = fields[1]
    if kind == "S" then
        local keys = { "emblems", "capFirst", "capKinds", "capHeroic", "upgradeFirst", "ranks", "items", "baseLevel",
            "topLevel", "firstCost", "costStep" }
        for index, key in ipairs(keys) do
            state[key] = tonumber(fields[index + 1]) or state[key]
        end
        if frame:IsShown() then
            Refresh()
        end
    elseif kind == "O" then
        frame:Show()
        selected = nil
        Rescan()
    elseif kind == "R" then
        local entry, rank = tonumber(fields[2]), tonumber(fields[3])
        if not selected or entry ~= selected.entry or not rank then
            return
        end
        local numbers = { level = tonumber(fields[4]) or 0, armor = tonumber(fields[5]) or 0,
            dps = tonumber(fields[6]) or 0, stats = {} }
        for index = 7, #fields do
            local stat, value = fields[index]:match("^(%d+)=(-?%d+)$")
            if stat then
                numbers.stats[tonumber(stat)] = tonumber(value)
            end
        end
        preview[rank] = numbers
    elseif kind == "D" then
        if selected and tonumber(fields[2]) == selected.entry and frame:IsShown() then
            Refresh()
        end
    elseif kind == "U" then
        local entry = tonumber(fields[2])
        if selected and entry then
            selected.entry = entry
            selected.rank = RankOf(entry) or selected.rank
            selected.target = math.min(selected.rank + 1, state.ranks)
            selected.link = LinkAt(selected.bag, selected.slot) or selected.link
            preview = {}
            Refresh()
        end
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("BAG_UPDATE")
events:RegisterEvent("PLAYER_EQUIPMENT_CHANGED")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and sender == UnitName("player") then
            OnServerMessage(message)
        end
    else
        Rescan()
    end
end)

EmberforgeUpgrade_State = state         -- for tests
EmberforgeUpgrade_Selected = function() return selected end
