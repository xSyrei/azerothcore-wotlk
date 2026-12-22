-- Emberforge Upgrade: the Item Upgrade window, opened by talking to an Upgrade Forgemaster (every capital, Shattrath
-- and Dalaran). Emblems of Heroism take a piece of Heroic Dungeon gear up from 0/8 to 8/8, +2 item levels a rank. Top:
-- the piece (click its icon for any Heroic piece you wear or carry), its name and rank, and "Upgrade To:" (any rank
-- above it, several at once). Below: its numbers now and at that rank, the cost, and the Upgrade button. The look is
-- the Classless window's (its Art folder).
--
-- The server (mod-titan, src/heroic_upgrades.cpp) talks in addon whispers to the player, prefix EFUP:
--   from server  S,<Emblems>,<cap first>,<cap kinds>,<cap heroic>,<upgrade first>,<ranks>,<items>,<item level at 0>,
--                  <item levels a rank>,<first rank's cost>,<cost step>     the state
--                O   open the window
--                R,<entry>,<rank>,<item level>,<armor>,<dps x10>,<stat>=<value>,...   a rank's numbers
--                D,<entry>   all ranks sent        U,<entry>   the upgrade is done (the piece is now that entry)
--   to server    PV,<bag>,<slot>,<entry>   the piece's numbers, rank by rank
--                UP,<bag>,<slot>,<entry>,<rank>   upgrade it to that rank
--   (bag -1: worn, slot 1-19; bag 0-4: the bags, slot from 1)

local PREFIX = "EFUP"
local ART = "Interface\\AddOns\\Emberforge_Classless\\Art\\"
local EMBLEM = 40752
local EMBLEM_ICON = "Interface\\Icons\\Spell_Holy_ProclaimChampion_02"
local WIDTH, HEIGHT = 620, 470
local GOLD = { 1, 0.82, 0 }
local SUBTEXT = { 0.86, 0.64, 0.32 }
local GREEN = { 0.12, 1, 0 }
local RED = { 1, 0.3, 0.25 }
local GREY = { 0.55, 0.55, 0.55 }
local WINDOW_FILL, WINDOW_EDGE = { 0.045, 0.032, 0.026, 0.97 }, { 0.86, 0.64, 0.32, 1 }
local PANEL_FILL, PANEL_EDGE = { 0.02, 0.014, 0.011, 0.85 }, { 0.55, 0.41, 0.2, 1 }
local BUTTON_FILL, BUTTON_EDGE = { 0.3, 0.13, 0.03, 0.96 }, { 1, 0.72, 0.32, 1 }
local OFF_FILL, OFF_EDGE = { 0.08, 0.07, 0.06, 0.96 }, { 0.4, 0.37, 0.33, 1 }
local POPUP_FILL = { 0.03, 0.022, 0.018, 0.98 }

-- The server's numbers (S); these until it sends them (tools/scaling/dungeon_gear.py).
local state = { emblems = 0, capFirst = 1200000, capKinds = 2, capHeroic = 1, upgradeFirst = 1210000, ranks = 8,
    items = 10000, baseLevel = 120, levelStep = 2, firstCost = 5, costStep = 3 }
-- The piece in the window: where it is, its entry and rank, the rank picked, and its numbers by rank (R).
local selected = nil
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

-- Rounded boxes, as the Classless window draws them (Art\FillCorner, LineCorner, LineEdge).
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

local function Text(parent, size, color, font)
    local text = parent:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    text:SetFont(font or "Fonts\\FRIZQT__.TTF", size)
    text:SetShadowOffset(1, -1)
    text:SetTextColor(unpack(color or { 1, 1, 1 }))
    return text
end

local function Panel(parent, x, y, width, height, fill, edge)
    local panel = CreateFrame("Frame", nil, parent)
    panel:SetWidth(width)
    panel:SetHeight(height)
    panel:SetPoint("TOPLEFT", x, y)
    Box(panel, fill or PANEL_FILL, edge or PANEL_EDGE)
    return panel
end

local function EmblemIcon()
    return GetItemIcon and GetItemIcon(EMBLEM) or EMBLEM_ICON
end

local function QualityColor(link)
    local _, _, quality = GetItemInfo(link)
    local r, g, b = GetItemQualityColor(quality or 4)
    return r, g, b
end

-- Window -----------------------------------------------------------------------------------------------------------

local frame = CreateFrame("Frame", "EmberforgeUpgrade", UIParent)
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
tinsert(UISpecialFrames, "EmberforgeUpgrade")     -- Escape closes it

local headerGlow = frame:CreateTexture(nil, "BORDER")
headerGlow:SetTexture(ART .. "HeaderGlow")
headerGlow:SetBlendMode("ADD")
headerGlow:SetWidth(520)
headerGlow:SetHeight(120)
headerGlow:SetPoint("TOP", 0, -1)

local title = Text(frame, 22, GOLD, "Fonts\\MORPHEUS.TTF")
title:SetPoint("TOP", 0, -14)
title:SetText("Item Upgrade")
local divider = frame:CreateTexture(nil, "ARTWORK")
divider:SetTexture(ART .. "Divider")
divider:SetWidth(340)
divider:SetHeight(16)
divider:SetPoint("TOP", 0, -36)

local close = CreateFrame("Button", nil, frame)
close:SetWidth(28)
close:SetHeight(28)
close:SetPoint("TOPRIGHT", -12, -12)
close:SetNormalTexture(ART .. "Close")
close:SetHighlightTexture(ART .. "RingHover", "ADD")
close:SetScript("OnClick", function() frame:Hide() end)

-- The Emblem balance, top left.
local balance = CreateFrame("Frame", nil, frame)
balance:SetWidth(120)
balance:SetHeight(28)
balance:SetPoint("TOPLEFT", 16, -14)
Box(balance, PANEL_FILL, PANEL_EDGE, true)
local balanceIcon = balance:CreateTexture(nil, "ARTWORK")
balanceIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
balanceIcon:SetWidth(20)
balanceIcon:SetHeight(20)
balanceIcon:SetPoint("LEFT", 5, 0)
local balanceText = Text(balance, 13, { 1, 1, 1 })
balanceText:SetPoint("LEFT", balanceIcon, "RIGHT", 6, 0)
balance:EnableMouse(true)
balance:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_BOTTOMRIGHT")
    GameTooltip:AddLine("Emblem of Heroism", 0.64, 0.21, 0.93)
    GameTooltip:AddLine("Every heroic dungeon boss gives 1, its last boss 3.", 1, 1, 1, true)
    GameTooltip:Show()
end)
balance:SetScript("OnLeave", function() GameTooltip:Hide() end)

-- The piece: its icon (click: pick another), name and rank; "Upgrade To:" on the right.
local header = Panel(frame, 20, -58, WIDTH - 40, 82)
local itemButton = CreateFrame("Button", "EmberforgeUpgradeItem", header)
itemButton:SetWidth(54)
itemButton:SetHeight(54)
itemButton:SetPoint("LEFT", 14, 0)
local itemIcon = itemButton:CreateTexture(nil, "ARTWORK")
itemIcon:SetAllPoints()
itemIcon:SetTexture("Interface\\PaperDoll\\UI-Backpack-EmptySlot")
itemButton:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
local itemBorder = itemButton:CreateTexture(nil, "OVERLAY")
itemBorder:SetTexture("Interface\\Buttons\\UI-ActionButton-Border")
itemBorder:SetBlendMode("ADD")
itemBorder:SetWidth(96)
itemBorder:SetHeight(96)
itemBorder:SetPoint("CENTER")
itemBorder:Hide()
local itemName = Text(header, 15, { 1, 1, 1 })
itemName:SetPoint("TOPLEFT", itemButton, "TOPRIGHT", 12, -4)
itemName:SetWidth(250)
itemName:SetJustifyH("LEFT")
local itemRank = Text(header, 12, GREEN)
itemRank:SetPoint("TOPLEFT", itemName, "BOTTOMLEFT", 0, -6)
itemRank:SetJustifyH("LEFT")

local toLabel = Text(header, 12, SUBTEXT)
toLabel:SetPoint("TOPRIGHT", -16, -14)
toLabel:SetText("Upgrade To:")
local rankButton = CreateFrame("Button", "EmberforgeUpgradeRank", header)
rankButton:SetWidth(190)
rankButton:SetHeight(28)
rankButton:SetPoint("TOPRIGHT", toLabel, "BOTTOMRIGHT", 0, -6)
Box(rankButton, PANEL_FILL, PANEL_EDGE, true)
rankButton:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
local rankText = Text(rankButton, 12, GREEN)
rankText:SetPoint("LEFT", 10, 0)
local rankArrow = rankButton:CreateTexture(nil, "ARTWORK")
rankArrow:SetTexture("Interface\\ChatFrame\\UI-ChatIcon-ScrollDown-Up")
rankArrow:SetWidth(22)
rankArrow:SetHeight(22)
rankArrow:SetPoint("RIGHT", -3, 0)

-- Current and Upgrade: the piece's numbers now and at the rank picked.
local COLUMN_WIDTH, COLUMN_HEIGHT, ROWS = (WIDTH - 52) / 2, 220, 11
local function Column(x, heading)
    local panel = Panel(frame, x, -152, COLUMN_WIDTH, COLUMN_HEIGHT)
    local head = Text(panel, 15, GOLD, "Fonts\\MORPHEUS.TTF")
    head:SetPoint("TOP", 0, -10)
    head:SetText(heading)
    panel.rows = {}
    for index = 1, ROWS do
        local label = Text(panel, 12, { 1, 1, 1 })
        label:SetPoint("TOPLEFT", 16, -22 - index * 17)
        label:SetJustifyH("LEFT")
        local value = Text(panel, 12, { 1, 1, 1 })
        value:SetPoint("TOPRIGHT", -16, -22 - index * 17)
        value:SetJustifyH("RIGHT")
        panel.rows[index] = { label = label, value = value }
    end
    return panel
end
local current = Column(20, "Current")
local upgrade = Column(32 + COLUMN_WIDTH, "Upgrade")
local arrow = frame:CreateTexture(nil, "OVERLAY")
arrow:SetTexture("Interface\\ChatFrame\\ChatFrameExpandArrow")
arrow:SetWidth(20)
arrow:SetHeight(20)
arrow:SetPoint("TOP", frame, "TOPLEFT", WIDTH / 2, -152 - COLUMN_HEIGHT / 2 + 10)

local hint = Text(frame, 13, SUBTEXT)
hint:SetPoint("TOP", 0, -152 - COLUMN_HEIGHT / 2 + 8)
hint:SetWidth(WIDTH - 80)

-- Cost and the button.
local costText = Text(frame, 14, { 1, 1, 1 })
costText:SetPoint("BOTTOMLEFT", 26, 34)
local costIcon = frame:CreateTexture(nil, "ARTWORK")
costIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
costIcon:SetWidth(18)
costIcon:SetHeight(18)
costIcon:SetPoint("LEFT", costText, "RIGHT", 5, 0)
local haveText = Text(frame, 11, SUBTEXT)
haveText:SetPoint("TOPLEFT", costText, "BOTTOMLEFT", 0, -4)

local button = CreateFrame("Button", "EmberforgeUpgradeButton", frame)
button:SetWidth(170)
button:SetHeight(40)
button:SetPoint("BOTTOMRIGHT", -20, 20)
Box(button, BUTTON_FILL, BUTTON_EDGE)
button:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
local buttonText = Text(button, 18, GOLD, "Fonts\\MORPHEUS.TTF")
buttonText:SetPoint("CENTER", 0, 0)
buttonText:SetText("Upgrade")

-- Pickers ----------------------------------------------------------------------------------------------------------

local function Popup(name, anchor, width)
    local popup = CreateFrame("Frame", name, frame)
    popup:SetFrameStrata("DIALOG")
    popup:SetWidth(width)
    popup:SetHeight(60)
    popup:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -4)
    popup:EnableMouse(true)
    Box(popup, POPUP_FILL, WINDOW_EDGE, true)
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
local rankPicker = Popup("EmberforgeUpgradeRanks", rankButton, 260)
rankPicker:ClearAllPoints()
rankPicker:SetPoint("TOPRIGHT", rankButton, "BOTTOMRIGHT", 0, -4)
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
    row:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
    row.name = Text(row, 12, GREEN)
    row.name:SetPoint("LEFT", 6, 0)
    row.level = Text(row, 11, SUBTEXT)
    row.level:SetPoint("LEFT", 44, 0)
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
        row.name:SetText(rank .. "/" .. state.ranks)
        row.level:SetText("Item Level " .. (state.baseLevel + rank * state.levelStep))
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

-- A column's rows: item level, rank, armor, damage a second, stats; `base` (the current numbers) shows the gains.
local function FillColumn(column, numbers, rank, base)
    local rows = {}
    local function Row(label, value, gain)
        rows[#rows + 1] = { label, value, gain }
    end
    local function Gain(now, before)
        return base and before and now > before and (" |cff1eff00(+" .. (now - before) .. ")|r") or ""
    end
    if numbers then
        Row("Item Level", numbers.level, Gain(numbers.level, base and base.level))
        Row("Upgrade Level", rank .. "/" .. state.ranks, "")
        if numbers.armor > 0 then
            Row("Armor", numbers.armor, Gain(numbers.armor, base and base.armor))
        end
        if numbers.dps > 0 then
            local before = base and base.dps
            local gain = base and before and numbers.dps > before
                and string.format(" |cff1eff00(+%.1f)|r", (numbers.dps - before) / 10) or ""
            Row("Damage per Second", string.format("%.1f", numbers.dps / 10), gain)
        end
        for _, stat in ipairs(SortedStats(numbers.stats)) do
            local value = numbers.stats[stat]
            Row(STAT_NAMES[stat] or ("Stat " .. stat), "+" .. value, Gain(value, base and base.stats[stat]))
        end
    end
    for index, slot in ipairs(column.rows) do
        local row = rows[index]
        if row then
            slot.label:SetText(row[1])
            slot.value:SetText(row[2] .. row[3])
            slot.label:Show()
            slot.value:Show()
        else
            slot.label:Hide()
            slot.value:Hide()
        end
    end
end

local function SetButton(enabled)
    if enabled then
        BoxColor(button, BUTTON_FILL, BUTTON_EDGE)
        buttonText:SetTextColor(unpack(GOLD))
        button:Enable()
    else
        BoxColor(button, OFF_FILL, OFF_EDGE)
        buttonText:SetTextColor(unpack(GREY))
        button:Disable()
    end
end

function Refresh()
    balanceIcon:SetTexture(EmblemIcon())
    costIcon:SetTexture(EmblemIcon())
    balanceText:SetText(state.emblems)
    haveText:SetText("You have " .. state.emblems .. " Emblems of Heroism")
    hint:ClearAllPoints()
    hint:SetPoint("TOP", 0, -152 - COLUMN_HEIGHT / 2 + 8)
    hint:SetWidth(WIDTH - 80)
    if not selected then
        itemIcon:SetTexture("Interface\\PaperDoll\\UI-Backpack-EmptySlot")
        itemBorder:Hide()
        itemName:SetText("Choose a piece")
        itemName:SetTextColor(1, 1, 1)
        itemRank:SetText("Click the slot for your Heroic Dungeon gear.")
        itemRank:SetTextColor(unpack(SUBTEXT))
        rankText:SetText("--")
        FillColumn(current, nil)
        FillColumn(upgrade, nil)
        current:Hide()
        upgrade:Hide()
        arrow:Hide()
        hint:SetText("Heroic dungeon bosses drop Heroic Dungeon gear at item level " .. state.baseLevel
            .. ".\nEach upgrade adds " .. state.levelStep .. " item levels, up to " .. state.ranks .. "/"
            .. state.ranks .. ".")
        hint:Show()
        costText:SetText("Total Cost: --")
        SetButton(false)
        return
    end
    hint:Hide()
    current:Show()
    upgrade:Show()
    arrow:Show()
    local name = GetItemInfo(selected.link)
    itemIcon:SetTexture(GetItemIcon(selected.entry) or select(10, GetItemInfo(selected.link)))
    itemBorder:SetVertexColor(QualityColor(selected.link))
    itemBorder:Show()
    itemName:SetText(name or selected.link:match("%[(.-)%]") or "?")
    itemName:SetTextColor(QualityColor(selected.link))
    itemRank:SetText("Heroic Dungeon " .. selected.rank .. "/" .. state.ranks .. "   |cffffd100Item Level "
        .. (state.baseLevel + selected.rank * state.levelStep) .. "|r")
    itemRank:SetTextColor(unpack(GREEN))
    local maxed = selected.rank >= state.ranks
    local target = selected.target
    local now = preview[selected.rank]
    FillColumn(current, now, selected.rank)
    if maxed then
        rankText:SetText("Fully upgraded")
        FillColumn(upgrade, nil)
        upgrade:Hide()
        arrow:Hide()
        hint:SetText("|cff1eff00This piece is fully upgraded.|r")
        hint:ClearAllPoints()
        hint:SetPoint("TOP", upgrade, "TOP", 0, -COLUMN_HEIGHT / 2 + 8)
        hint:SetWidth(COLUMN_WIDTH - 20)
        hint:Show()
        costText:SetText("Total Cost: --")
        SetButton(false)
        return
    end
    rankText:SetText("Heroic Dungeon " .. target .. "/" .. state.ranks)
    FillColumn(upgrade, preview[target], target, now)
    local cost = Cost(selected.rank, target)
    costText:SetText("Total Cost: " .. (cost <= state.emblems and "" or "|cffff4d40") .. cost
        .. (cost <= state.emblems and "" or "|r"))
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
            "levelStep", "firstCost", "costStep" }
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
