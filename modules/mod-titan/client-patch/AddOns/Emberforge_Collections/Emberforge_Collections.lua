-- Emberforge Collections: every mount, companion pet, heirloom and transmog appearance in the game, and which of
-- them your account has. Opened with /collections (or its key: Key Bindings, Project Emberforge).
--
--   Mounts, Pets   a list on the left (yours first, then every other one in the game, each alphabetical), the one
--                  picked on the right: its model (turn it with the arrows or by dragging), where it comes from, and
--                  Summon / Dismiss for yours.
--   Heirlooms      item buttons by kind of piece; collected ones in full color, the rest greyed out. Left-click a
--                  collected one to create a copy: on, if its slot is empty, else into your bags. As many as you like.
--   Appearances    a slot bar (armor, then weapons), and eighteen looks a page, each on your own character with the
--                  camera on that piece; collected first, the rest tinted. A look shared by several items is one
--                  entry: its tooltip lists them. Browse only (change looks at the Transmogrifier). Its catalog is the
--                  load-on-demand Emberforge_Collections_Looks.
--
-- Built only from the stock 3.3.5 interface: the dialog box frame, the character frame's bottom tabs, faux scroll
-- lists, the paperdoll slot icons and the spellbook's page buttons.
--
-- The catalogs are generated (client-patch/build_collections.py: Data.lua, and DataLooks.lua in the Looks add-on).
-- Mounts and pets you have come from the game's companion list (the server teaches the account's to every
-- character: src/account_mounts.cpp). The server (src/collections.cpp) talks in addon whispers, prefix EFCO:
--   to server     HELLO (the window opened)   MAKE,<item> (create a collected heirloom)
--                 PREVIEW,<creature> (send me that creature, so its model can be shown)
--   from server   H,<item>,... collected heirlooms   A,<item>,... collected appearances (in parts)   E (the end)
--                 P,<creature> (it is in the client's cache now)

local PREFIX = "EFCO"
local LOOKS_ADDON = "Emberforge_Collections_Looks"
local WIDTH, HEIGHT = 840, 560
local LIST_ROWS, ROW_HEIGHT = 20, 22
local GRID_COLUMNS, GRID_ROWS = 6, 3
local HEIRLOOM_COLUMNS = 4
local QUALITY_HEX = { [2] = "ff1eff00", [3] = "ff0070dd", [4] = "ffa335ee", [5] = "ffff8000", [7] = "ffe6cc80" }
local WHITE, GREY = { 1, 1, 1 }, { 0.5, 0.5, 0.5 }
local HEIRLOOM = { 0.9, 0.8, 0.5 }

local DATA = EmberforgeCollectionsData or {}

-- What the account has: heirloom and appearance item entries from the server.
local collected = { heirlooms = {}, appearances = {} }
local incoming                                          -- the lists being received (HELLO ... E)
local previewAsked = {}                                 -- creatures asked for with PREVIEW this session

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function Text(parent, font, layer)
    return parent:CreateFontString(nil, layer or "ARTWORK", font or "GameFontHighlight")
end

local function Sound(name)
    if PlaySound then
        PlaySound(name)
    end
end

-- A dark inset with a thin grey edge, the look of the stock panels' insets.
local function Inset(parent, x, y, width, height)
    local inset = CreateFrame("Frame", nil, parent)
    inset:SetPoint("TOPLEFT", x, y)
    inset:SetWidth(width)
    inset:SetHeight(height)
    inset:SetBackdrop({ bgFile = "Interface\\ChatFrame\\ChatFrameBackground",
        edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", tile = true, tileSize = 16, edgeSize = 16,
        insets = { left = 4, right = 4, top = 4, bottom = 4 } })
    inset:SetBackdropColor(0, 0, 0, 0.55)
    inset:SetBackdropBorderColor(0.6, 0.6, 0.6, 1)
    return inset
end

local function Lower(text)
    return (text or ""):lower()
end

local function SortByName(a, b)
    return Lower(a.name) < Lower(b.name)
end

-- The window -------------------------------------------------------------------------------------------------------
local frame = CreateFrame("Frame", "EmberforgeCollections", UIParent)
frame:SetWidth(WIDTH)
frame:SetHeight(HEIGHT)
frame:SetPoint("CENTER", 0, 30)
frame:SetFrameStrata("HIGH")
frame:SetToplevel(true)
frame:SetMovable(true)
frame:SetClampedToScreen(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", frame.StartMoving)
frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
frame:SetBackdrop({ bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
    edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border", tile = true, tileSize = 32, edgeSize = 32,
    insets = { left = 11, right = 12, top = 12, bottom = 11 } })
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeCollections")

local header = frame:CreateTexture(nil, "ARTWORK")
header:SetTexture("Interface\\DialogFrame\\UI-DialogBox-Header")
header:SetWidth(300)
header:SetHeight(64)
header:SetPoint("TOP", 0, 12)
local title = Text(frame, "GameFontNormal", "OVERLAY")
title:SetPoint("TOP", header, "TOP", 0, -14)
title:SetText("Collections")
local close = CreateFrame("Button", nil, frame, "UIPanelCloseButton")
close:SetPoint("TOPRIGHT", -6, -6)
close:SetScript("OnClick", function() frame:Hide() end)
local count = Text(frame, "GameFontNormal")
count:SetPoint("TOPRIGHT", -24, -32)

local pages, tabs, current = {}, {}, nil
local TAB_NAMES = { "Mounts", "Pets", "Heirlooms", "Appearances" }

local function Page()
    local page = CreateFrame("Frame", nil, frame)
    page:SetPoint("TOPLEFT", 20, -54)
    page:SetPoint("BOTTOMRIGHT", -20, 18)
    page:Hide()
    return page
end

local function ShowPage(name)
    current = name
    for key, page in pairs(pages) do
        if key == name then
            page:Show()
            if page.Refresh then
                page:Refresh()
            end
        else
            page:Hide()
        end
    end
    for index, tabName in ipairs(TAB_NAMES) do
        if tabName == name then
            PanelTemplates_SetTab(frame, index)
        end
    end
end

-- The character frame's tabs, along the bottom edge.
for index, name in ipairs(TAB_NAMES) do
    local tab = CreateFrame("Button", "EmberforgeCollectionsTab" .. index, frame, "CharacterFrameTabButtonTemplate")
    tab:SetID(index)
    tab:SetText(name)
    tab.name = name
    if index == 1 then
        tab:SetPoint("TOPLEFT", frame, "BOTTOMLEFT", 12, 7)
    else
        tab:SetPoint("LEFT", tabs[index - 1], "RIGHT", -15, 0)
    end
    tab:SetScript("OnClick", function()
        Sound("igCharacterInfoTab")
        ShowPage(name)
    end)
    PanelTemplates_TabResize(tab, 0)
    tabs[index] = tab
end
PanelTemplates_SetNumTabs(frame, #TAB_NAMES)
PanelTemplates_SetTab(frame, 1)

-- A list of rows over a faux scroll frame (the stock scroll bar with its arrows; the mouse wheel scrolls it).
local function List(parent, name, x, y, width, onRow)
    local list = CreateFrame("Frame", nil, parent)
    list:SetPoint("TOPLEFT", x, y)
    list:SetWidth(width)
    list:SetHeight(ROW_HEIGHT * LIST_ROWS)
    list.items, list.rows = {}, {}
    local scroll = CreateFrame("ScrollFrame", name, list, "FauxScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", 0, 0)
    scroll:SetPoint("BOTTOMRIGHT", -26, 0)
    scroll:SetScript("OnVerticalScroll", function(self, offset)
        FauxScrollFrame_OnVerticalScroll(self, offset, ROW_HEIGHT, function() list:Draw() end)
    end)
    list.scroll = scroll
    list:EnableMouseWheel(true)
    list:SetScript("OnMouseWheel", function(_, delta)
        local bar = _G[name .. "ScrollBar"]
        if bar then
            bar:SetValue(bar:GetValue() - delta * ROW_HEIGHT * 3)
        end
    end)
    for index = 1, LIST_ROWS do
        local row = CreateFrame("Button", nil, list)
        row:SetPoint("TOPLEFT", 0, -(index - 1) * ROW_HEIGHT)
        row:SetWidth(width - 28)
        row:SetHeight(ROW_HEIGHT)
        row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
        onRow(row)
        list.rows[index] = row
    end
    function list:Draw()
        FauxScrollFrame_Update(scroll, #self.items, LIST_ROWS, ROW_HEIGHT)
        local offset = FauxScrollFrame_GetOffset(scroll) or 0
        for index, row in ipairs(self.rows) do
            local item = self.items[index + offset]
            row.item = item
            if item then
                row:Show()
                self:DrawRow(row, item)
            else
                row:Hide()
            end
        end
    end
    function list:Top()
        FauxScrollFrame_SetOffset(scroll, 0)
        local bar = _G[name .. "ScrollBar"]
        if bar then
            bar:SetValue(0)
        end
    end
    return list
end

local function SearchBox(parent, onChange)
    local box = CreateFrame("EditBox", nil, parent, "InputBoxTemplate")
    box:SetWidth(150)
    box:SetHeight(20)
    box:SetAutoFocus(false)
    box:SetScript("OnTextChanged", function(self) onChange(Lower(self:GetText())) end)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    local hint = Text(box, "GameFontDisable")
    hint:SetPoint("LEFT", 2, 0)
    hint:SetText("Search")
    box:SetScript("OnEditFocusGained", function() hint:Hide() end)
    box:SetScript("OnEditFocusLost", function(self)
        if self:GetText() == "" then
            hint:Show()
        end
    end)
    return box
end

-- Mounts and Pets --------------------------------------------------------------------------------------------------
-- The list: the companions you have (the game's list) first, then the catalog's others, each alphabetical, with a
-- "Not collected" line between.
local function Companions(kind, search)
    local catalog = kind == "MOUNT" and DATA.mounts or DATA.pets
    local owned, have, others = {}, {}, {}
    for index = 1, GetNumCompanions(kind) do
        local creature, name, spell, icon, active = GetCompanionInfo(kind, index)
        if spell then
            owned[spell] = true
            have[#have + 1] = { spell = spell, creature = creature, name = name, icon = icon, active = active,
                index = index, owned = true }
        end
    end
    local sources = {}
    for _, entry in ipairs(catalog or {}) do
        sources[entry[1]] = entry[3]
        if not owned[entry[1]] then
            local name, _, icon = GetSpellInfo(entry[1])
            if name then
                others[#others + 1] = { spell = entry[1], creature = entry[2], name = name, icon = icon,
                    source = entry[3] }
            end
        end
    end
    local function Keep(item)
        return not search or search == "" or Lower(item.name):find(search, 1, true)
    end
    local list = {}
    table.sort(have, SortByName)
    table.sort(others, SortByName)
    for _, item in ipairs(have) do
        item.source = sources[item.spell]
        if Keep(item) then
            list[#list + 1] = item
        end
    end
    local divider = false
    for _, item in ipairs(others) do
        if Keep(item) then
            if not divider then
                list[#list + 1] = { divider = true, name = "Not collected" }
                divider = true
            end
            list[#list + 1] = item
        end
    end
    return list, #have, #have + #others
end

-- Shows a creature on a model. One the client hasn't met isn't in its cache and shows nothing: the server is asked
-- for it (PREVIEW, once a session), and P,<creature> sets it again (onCached below). A short retry covers the cache
-- filling a frame after SetCreature.
local function ShowCreature(model, creature)
    model.creature = creature
    model:SetCreature(creature)
    model.retry = 0.6
    if creature and not previewAsked[creature] then
        local path = model.GetModel and model:GetModel()
        if type(path) ~= "string" or path == "" then
            previewAsked[creature] = true
            Send("PREVIEW," .. creature)
        end
    end
end

local function RotateButton(parent, model, side, step)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(35)
    button:SetHeight(35)
    button:SetNormalTexture("Interface\\Buttons\\UI-Rotation" .. side .. "-Button-Up")
    button:SetPushedTexture("Interface\\Buttons\\UI-Rotation" .. side .. "-Button-Down")
    button:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Round", "ADD")
    button:SetScript("OnUpdate", function(self, elapsed)
        if self:GetButtonState() == "PUSHED" then
            model.rotation = (model.rotation or 0) + step * elapsed
            model:SetFacing(model.rotation)
        end
    end)
    return button
end

local function CompanionPage(kind, noun, scrollName)
    local page = Page()
    local directory = Inset(page, 0, 0, 290, 486)
    local display = Inset(page, 300, 0, 500, 486)

    local model = CreateFrame("PlayerModel", nil, display)
    model:SetPoint("TOPLEFT", 6, -6)
    model:SetPoint("BOTTOMRIGHT", -6, 96)
    model:EnableMouse(true)
    model.rotation = 0
    model:SetScript("OnMouseDown", function(self) self.dragX = GetCursorPosition() end)
    model:SetScript("OnMouseUp", function(self) self.dragX = nil end)
    model:SetScript("OnUpdate", function(self, elapsed)
        if self.dragX then
            local x = GetCursorPosition()
            self.rotation = self.rotation + (x - self.dragX) * 0.02
            self.dragX = x
            self:SetFacing(self.rotation)
        end
        if self.retry then
            self.retry = self.retry - elapsed
            if self.retry <= 0 then
                self.retry = nil
                self:SetCreature(self.creature)
                self:SetFacing(self.rotation)
            end
        end
    end)
    local left = RotateButton(display, model, "Left", 2)
    left:SetPoint("TOPLEFT", 10, -10)
    local right = RotateButton(display, model, "Right", -2)
    right:SetPoint("LEFT", left, "RIGHT", 0, 0)

    local name = Text(display, "GameFontNormalLarge")
    name:SetPoint("BOTTOMLEFT", 18, 66)
    name:SetJustifyH("LEFT")
    local source = Text(display, "GameFontHighlight")
    source:SetPoint("TOPLEFT", name, "BOTTOMLEFT", 0, -6)
    source:SetWidth(320)
    source:SetJustifyH("LEFT")
    local action = CreateFrame("Button", nil, display, "UIPanelButtonTemplate")
    action:SetWidth(120)
    action:SetHeight(22)
    action:SetPoint("BOTTOMRIGHT", -14, 14)
    action:SetText("Summon")
    action:SetScript("OnClick", function()
        local item = page.picked
        if item and item.owned then
            if item.active then
                DismissCompanion(kind)
            else
                CallCompanion(kind, item.index)
            end
        end
    end)
    page.model, page.name, page.source, page.action = model, name, source, action

    function page:Pick(item)
        local again = self.picked and item and self.picked.spell == item.spell
        self.picked = item
        if not item then
            name:SetText("")
            source:SetText("")
            action:Hide()
            model.creature = nil
            model:ClearModel()
            return
        end
        name:SetText(item.name)
        name:SetTextColor(unpack(item.owned and { 1, 0.82, 0 } or GREY))
        local from = item.source and item.source ~= "" and item.source
        if item.owned then
            source:SetText(from and ("|cffffd100From:|r " .. from) or "Collected")
            action:Show()
            action:SetText(item.active and "Dismiss" or "Summon")
        else
            source:SetText((from and ("|cffffd100From:|r " .. from .. "\n") or "") .. "|cff808080Not collected|r")
            action:Hide()
        end
        if not again or model.creature ~= item.creature then
            model.rotation = 0
            model:SetFacing(0)
            ShowCreature(model, item.creature)
        end
        self.list:Draw()
    end

    local list = List(directory, scrollName, 8, -38, 274, function(row)
        row.icon = row:CreateTexture(nil, "ARTWORK")
        row.icon:SetWidth(18)
        row.icon:SetHeight(18)
        row.icon:SetPoint("LEFT", 4, 0)
        row.text = Text(row, "GameFontHighlight")
        row.text:SetPoint("LEFT", row.icon, "RIGHT", 6, 0)
        row.text:SetWidth(214)
        row.text:SetJustifyH("LEFT")
        row.picked = row:CreateTexture(nil, "BACKGROUND")
        row.picked:SetAllPoints()
        row.picked:SetTexture("Interface\\QuestFrame\\UI-QuestLogTitleHighlight")
        row.picked:SetBlendMode("ADD")
        row.picked:SetVertexColor(1, 0.82, 0, 0.7)
        row:SetScript("OnClick", function(self)
            if self.item and not self.item.divider then
                page:Pick(self.item)
            end
        end)
    end)
    function list:DrawRow(row, item)
        if item.divider then
            row.icon:Hide()
            row.text:SetText("|cff808080" .. item.name .. "|r")
            row.picked:Hide()
            return
        end
        row.icon:Show()
        row.icon:SetTexture(item.icon)
        row.icon:SetDesaturated(not item.owned)
        row.text:SetText(item.name)
        row.text:SetTextColor(unpack(item.owned and WHITE or GREY))
        if page.picked and page.picked.spell == item.spell then
            row.picked:Show()
        else
            row.picked:Hide()
        end
    end
    page.list = list

    local search = SearchBox(directory, function(text)
        page.search = text
        list:Top()
        page:Refresh()
    end)
    search:SetPoint("TOPLEFT", 16, -10)
    search:SetWidth(256)

    function page:Refresh()
        local items, have, total = Companions(kind, self.search)
        list.items = items
        count:SetText(string.format("%d of %d %s collected", have, total, noun))
        -- The one picked stays picked (its state may have changed), else the first.
        local picked, again = self.picked, nil
        for _, item in ipairs(items) do
            if not item.divider then
                if picked and item.spell == picked.spell then
                    again = item
                    break
                end
                again = again or item
            end
        end
        list:Draw()
        self:Pick(again)
    end
    return page
end

pages.Mounts = CompanionPage("MOUNT", "mounts", "EmberforgeCollectionsMountScroll")
pages.Pets = CompanionPage("CRITTER", "pets", "EmberforgeCollectionsPetScroll")

-- The server has sent a creature asked for with PREVIEW: show it now if it is still the one picked.
local function OnCached(creature)
    for _, key in ipairs({ "Mounts", "Pets" }) do
        local model = pages[key].model
        if model.creature == creature then
            model:SetCreature(creature)
            model:SetFacing(model.rotation or 0)
            model.retry = 0.3
        end
    end
end

-- Heirlooms --------------------------------------------------------------------------------------------------------
local function HeirloomPage()
    local page = Page()
    local inset = Inset(page, 0, 0, 800, 486)
    local scroll = CreateFrame("ScrollFrame", "EmberforgeCollectionsHeirloomScroll", inset,
        "UIPanelScrollFrameTemplate")
    scroll:SetPoint("TOPLEFT", 8, -8)
    scroll:SetPoint("BOTTOMRIGHT", -30, 8)
    local content = CreateFrame("Frame", nil, scroll)
    content:SetWidth(760)
    content:SetHeight(470)
    scroll:SetScrollChild(content)
    local cells, headers = {}, {}
    page.cells, page.content = cells, content
    local CELL_W, CELL_H = 188, 46

    -- An item button (the bag slot's border) with its name beside it.
    local function Cell()
        local cell = CreateFrame("Button", nil, content)
        cell:SetWidth(CELL_W - 6)
        cell:SetHeight(40)
        cell.icon = cell:CreateTexture(nil, "BORDER")
        cell.icon:SetWidth(36)
        cell.icon:SetHeight(36)
        cell.icon:SetPoint("LEFT", 2, 0)
        cell.border = cell:CreateTexture(nil, "ARTWORK")
        cell.border:SetTexture("Interface\\Buttons\\UI-Quickslot2")
        cell.border:SetWidth(62)
        cell.border:SetHeight(62)
        cell.border:SetPoint("CENTER", cell.icon, "CENTER", 0, -1)
        local hilight = cell:CreateTexture(nil, "HIGHLIGHT")
        hilight:SetTexture("Interface\\Buttons\\ButtonHilight-Square")
        hilight:SetBlendMode("ADD")
        hilight:SetAllPoints(cell.icon)
        cell.text = Text(cell, "GameFontHighlightSmall")
        cell.text:SetPoint("LEFT", cell.icon, "RIGHT", 8, 0)
        cell.text:SetWidth(CELL_W - 56)
        cell.text:SetJustifyH("LEFT")
        cell:RegisterForClicks("LeftButtonUp")
        cell:SetScript("OnClick", function(self)
            if self.entry and collected.heirlooms[self.entry] then
                Send("MAKE," .. self.entry)
            end
        end)
        cell:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetHyperlink("item:" .. self.entry)
            if collected.heirlooms[self.entry] then
                GameTooltip:AddLine("Left-click to create one.", 0.25, 1, 0.25)
            else
                GameTooltip:AddLine("Own this heirloom once to collect it for your account.", 0.5, 0.5, 0.5, true)
            end
            GameTooltip:Show()
        end)
        cell:SetScript("OnLeave", function() GameTooltip:Hide() end)
        return cell
    end

    -- Laid out top to bottom in the scroll child: a header per kind with pieces, then the pieces four to a row.
    function page:Refresh()
        local groups, have, total = {}, 0, 0
        for _, entry in ipairs(DATA.heirlooms or {}) do
            local group = groups[entry[2]] or {}
            groups[entry[2]] = group
            group[#group + 1] = { entry = entry[1], name = entry[3] }
            total = total + 1
            have = have + (collected.heirlooms[entry[1]] and 1 or 0)
        end
        count:SetText(string.format("%d of %d heirlooms collected", have, total))
        for _, cell in ipairs(cells) do
            cell:Hide()
        end
        for _, line in ipairs(headers) do
            line:Hide()
        end
        local y, used, shown = -6, 0, 0
        for index, label in ipairs(DATA.heirloomGroups or {}) do
            local group = groups[index]
            if group then
                table.sort(group, SortByName)
                shown = shown + 1
                local line = headers[shown] or Text(content, "GameFontNormalLarge")
                headers[shown] = line
                line:ClearAllPoints()
                line:SetPoint("TOPLEFT", 6, y)
                line:SetText(label)
                line:Show()
                y = y - 24
                for position, item in ipairs(group) do
                    used = used + 1
                    local cell = cells[used] or Cell()
                    cells[used] = cell
                    local column = (position - 1) % HEIRLOOM_COLUMNS
                    if position > 1 and column == 0 then
                        y = y - CELL_H
                    end
                    cell:ClearAllPoints()
                    cell:SetPoint("TOPLEFT", 6 + column * CELL_W, y)
                    cell.entry = item.entry
                    local owned = collected.heirlooms[item.entry]
                    cell.icon:SetTexture(GetItemIcon(item.entry) or "Interface\\Icons\\INV_Misc_QuestionMark")
                    cell.icon:SetDesaturated(not owned)
                    cell.text:SetText(item.name)
                    cell.text:SetTextColor(unpack(owned and HEIRLOOM or GREY))
                    cell.owned = owned
                    cell:Show()
                end
                y = y - CELL_H - 10
            end
        end
        content:SetHeight(math.max(470, -y))
        if scroll.UpdateScrollChildRect then
            scroll:UpdateScrollChildRect()
        end
    end
    return page
end

pages.Heirlooms = HeirloomPage()

-- Appearances ------------------------------------------------------------------------------------------------------
-- The camera on each slot's piece. The cells show your own character (DressUpModel:SetUnit("player")), undressed but
-- for the one item. Per slot: { x, y, z, facing }: x moves the model toward the camera (zoom), y sideways, z up
-- (negative brings a high piece such as the head down into view), facing in radians (pi: its back to the camera).
-- The numbers are for a human-sized model in a 128x110 cell and are scaled by the race's height below (the model's
-- own camera is fitted to its size, so every distance scales). Tune them from screenshots: with the Appearances tab
-- open, /collections camera <x> <y> <z> [facing] tries values on the open slot, and plain /collections camera prints
-- the slot's current ones.
local CAMERA = {
    HEAD     = { 2.00, 0, -0.80, 0 },          -- the face, filling the cell
    SHOULDER = { 1.50, 0, -0.60, 0 },          -- shoulders and upper chest
    BACK     = { 0.90, 0, -0.25, math.pi },    -- turned around: the cloak
    CHEST    = { 1.20, 0, -0.35, 0 },          -- the torso
    SHIRT    = { 1.20, 0, -0.35, 0 },
    TABARD   = { 1.10, 0, -0.25, 0 },          -- the torso, down to the tabard's hem
    WRIST    = { 1.10, 0, 0.00, 0.35 },        -- arms and hands, a little turned
    HANDS    = { 1.10, 0, 0.05, 0.35 },
    WAIST    = { 1.30, 0, 0.00, 0 },           -- the belt
    LEGS     = { 0.80, 0, 0.45, 0 },           -- hips to ankles
    FEET     = { 1.30, 0, 0.85, 0 },           -- shins and boots
}
-- Weapons are in the hands: the model turns its weapon side to the camera, zoomed on the hand but wide enough for a
-- two-hander. Most are in the right hand; shields, off-hands and bows in the left.
local CAMERA_RIGHT_HAND = { 0.60, 0, 0.05, 0.9 }
local CAMERA_LEFT_HAND  = { 0.60, 0, 0.05, -0.9 }
local CAMERA_LEFT_HAND_SLOTS = { SHIELD = true, HELD = true, BOW = true }
-- How tall each race's model is beside a human's (UnitRace's file name), and a woman's beside a man's.
local RACE_HEIGHT = {
    Human = 1, Orc = 1, Dwarf = 0.78, NightElf = 1.15, Scourge = 0.92, Tauren = 1.2, Gnome = 0.55, Troll = 1.1,
    BloodElf = 0.97, Draenei = 1.12, VoidElf = 0.97,
}
local FEMALE_HEIGHT = 0.95
local cameraOverride = {}                                 -- /collections camera, this session

local function Camera(slot)
    local values = cameraOverride[slot] or CAMERA[slot]
        or (CAMERA_LEFT_HAND_SLOTS[slot] and CAMERA_LEFT_HAND or CAMERA_RIGHT_HAND)
    local _, race = UnitRace("player")
    local scale = (RACE_HEIGHT[race or ""] or 1) * (UnitSex("player") == 3 and FEMALE_HEIGHT or 1)
    if cameraOverride[slot] then
        scale = 1
    end
    return values[1] * scale, values[2] * scale, values[3] * scale, values[4] or 0
end

-- The slot bar's icons: armor uses the paperdoll's empty slot art, weapons an icon of their kind.
local ARMOR_SLOT = {
    HEAD = "HeadSlot", SHOULDER = "ShoulderSlot", BACK = "BackSlot", CHEST = "ChestSlot", SHIRT = "ShirtSlot",
    TABARD = "TabardSlot", WRIST = "WristSlot", HANDS = "HandsSlot", WAIST = "WaistSlot", LEGS = "LegsSlot",
    FEET = "FeetSlot",
}
local WEAPON_ICON = {
    AXE1H = "INV_Axe_01", AXE2H = "INV_Axe_09", MACE1H = "INV_Mace_01", MACE2H = "INV_Hammer_09",
    SWORD1H = "INV_Sword_04", SWORD2H = "INV_Sword_06", DAGGER = "INV_Weapon_ShortBlade_05",
    FIST = "INV_Gauntlets_04", POLEARM = "INV_Spear_04", STAFF = "INV_Staff_08", BOW = "INV_Weapon_Bow_07",
    CROSSBOW = "INV_Weapon_Crossbow_01", GUN = "INV_Weapon_Rifle_01", WAND = "INV_Wand_01",
    THROWN = "INV_ThrowingKnife_02", SHIELD = "INV_Shield_04", HELD = "INV_Misc_Book_09",
}

local function SlotIcon(key)
    if ARMOR_SLOT[key] then
        local _, texture = GetInventorySlotInfo(ARMOR_SLOT[key])
        return texture or "Interface\\PaperDoll\\UI-PaperDoll-Slot-Chest"
    end
    return "Interface\\Icons\\" .. (WEAPON_ICON[key] or "INV_Misc_QuestionMark")
end

local lookOf                                              -- item entry -> its look (built once the catalog loads)

local function LoadLooks()
    if not DATA.looks then
        LoadAddOn(LOOKS_ADDON)
    end
    if DATA.looks and not lookOf then
        lookOf = {}
        for _, looks in pairs(DATA.looks) do
            for _, look in ipairs(looks) do
                for index = 4, #look do
                    lookOf[look[index]] = look
                end
            end
        end
    end
    return DATA.looks ~= nil
end

local function LookCollected(look)
    for index = 4, #look do
        if collected.appearances[look[index]] then
            return true
        end
    end
    return false
end

local function PageButton(parent, side)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(32)
    button:SetHeight(32)
    button:SetNormalTexture("Interface\\Buttons\\UI-SpellbookIcon-" .. side .. "Page-Up")
    button:SetPushedTexture("Interface\\Buttons\\UI-SpellbookIcon-" .. side .. "Page-Down")
    button:SetDisabledTexture("Interface\\Buttons\\UI-SpellbookIcon-" .. side .. "Page-Disabled")
    button:SetHighlightTexture("Interface\\Buttons\\UI-Common-MouseHilight", "ADD")
    return button
end

local function AppearancePage()
    local page = Page()
    page.slot, page.page, page.cells = "HEAD", 1, {}
    local slotButtons = {}
    local SLOT_SIZE, SLOT_STEP = 32, 36

    local slotName = Text(page, "GameFontNormalLarge")
    slotName:SetPoint("TOPLEFT", 2, -80)
    local status = Text(page, "GameFontNormal")
    status:SetPoint("BOTTOM", 0, 12)
    local missing = Text(page, "GameFontDisable")
    missing:SetPoint("CENTER", 0, 0)
    missing:SetWidth(520)
    page.status, page.missing, page.slotName = status, missing, slotName

    local CELL_W, CELL_H, GAP = 128, 110, 6
    for index = 1, GRID_COLUMNS * GRID_ROWS do
        local cell = CreateFrame("Button", nil, page)
        local column, row = (index - 1) % GRID_COLUMNS, math.floor((index - 1) / GRID_COLUMNS)
        cell:SetPoint("TOPLEFT", column * (CELL_W + GAP), -102 - row * (CELL_H + GAP))
        cell:SetWidth(CELL_W)
        cell:SetHeight(CELL_H)
        cell:SetBackdrop({ bgFile = "Interface\\ChatFrame\\ChatFrameBackground",
            edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", tile = true, tileSize = 16, edgeSize = 12,
            insets = { left = 3, right = 3, top = 3, bottom = 3 } })
        cell:SetBackdropColor(0.08, 0.08, 0.1, 0.9)
        cell:SetBackdropBorderColor(0.6, 0.6, 0.6, 1)
        cell.model = CreateFrame("DressUpModel", nil, cell)
        cell.model:SetPoint("TOPLEFT", 4, -4)
        cell.model:SetPoint("BOTTOMRIGHT", -4, 4)
        cell.model:EnableMouse(false)
        -- Not collected: the look dimmed under a blue wash, and a blue edge.
        cell.tint = cell:CreateTexture(nil, "OVERLAY")
        cell.tint:SetPoint("TOPLEFT", 4, -4)
        cell.tint:SetPoint("BOTTOMRIGHT", -4, 4)
        cell.tint:SetTexture(0.05, 0.12, 0.3, 0.45)
        cell.edge = CreateFrame("Frame", nil, cell)
        cell.edge:SetAllPoints()
        cell.edge:SetFrameLevel(cell.model:GetFrameLevel() + 2)
        cell.edge:SetBackdrop({ edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 12 })
        cell.edge:SetBackdropBorderColor(0.3, 0.55, 1, 1)
        local hilight = cell:CreateTexture(nil, "HIGHLIGHT")
        hilight:SetTexture("Interface\\Buttons\\ButtonHilight-Square")
        hilight:SetBlendMode("ADD")
        hilight:SetPoint("TOPLEFT", 3, -3)
        hilight:SetPoint("BOTTOMRIGHT", -3, 3)
        hilight:SetAlpha(0.35)
        cell:SetScript("OnEnter", function(self)
            local look = self.look
            if not look then
                return
            end
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            if self.collected then
                GameTooltip:AddLine("Collected appearance", 1, 0.82, 0)
            else
                GameTooltip:AddLine("Appearance not collected", 0.3, 0.55, 1)
            end
            local hex = QUALITY_HEX[look[2]] or "ffffffff"
            for name in (look[3] .. "|"):gmatch("([^|]+)|") do
                GameTooltip:AddLine("|c" .. hex .. name .. "|r")
            end
            local items = #look - 3
            GameTooltip:AddLine(items == 1 and "Learned from 1 item." or ("Learned from any of " .. items
                .. " items."), 0.7, 0.7, 0.7)
            GameTooltip:AddLine("Change your looks at the Transmogrifier.", 0.5, 0.5, 0.5)
            GameTooltip:Show()
        end)
        cell:SetScript("OnLeave", function() GameTooltip:Hide() end)
        page.cells[index] = cell
    end

    local previous = PageButton(page, "Prev")
    previous:SetPoint("BOTTOM", -90, 2)
    previous:SetScript("OnClick", function()
        Sound("igAbiliityPageTurn")
        page.page = page.page - 1
        page:Refresh()
    end)
    local nextPage = PageButton(page, "Next")
    nextPage:SetPoint("BOTTOM", 90, 2)
    nextPage:SetScript("OnClick", function()
        Sound("igAbiliityPageTurn")
        page.page = page.page + 1
        page:Refresh()
    end)
    page.previous, page.next = previous, nextPage
    page:EnableMouseWheel(true)
    page:SetScript("OnMouseWheel", function(_, delta)
        page.page = page.page - delta
        page:Refresh()
    end)

    local search = SearchBox(page, function(text)
        page.search = text
        page.page = 1
        page:Refresh()
    end)
    search:SetPoint("TOPRIGHT", -4, -6)
    search:SetWidth(170)

    -- The slot's looks: collected first, then the rest (each as the catalog has them: alphabetical).
    function page:Looks()
        local mine, others = {}, {}
        for _, look in ipairs((DATA.looks or {})[self.slot] or {}) do
            if not self.search or self.search == "" or Lower(look[3]):find(self.search, 1, true) then
                if LookCollected(look) then
                    mine[#mine + 1] = look
                else
                    others[#others + 1] = look
                end
            end
        end
        local mineCount = #mine
        for _, look in ipairs(others) do
            mine[#mine + 1] = look
        end
        return mine, mineCount
    end

    -- The slot bar: armor along the top, weapons (and shields, off-hands) below. Made with the catalog, the first
    -- time the page opens.
    local function MakeSlotBar()
        local armor, weapons = 0, 0
        for index, slot in ipairs(DATA.slots or {}) do
            local button = CreateFrame("Button", nil, page)
            button:SetWidth(SLOT_SIZE)
            button:SetHeight(SLOT_SIZE)
            if ARMOR_SLOT[slot[1]] then
                button:SetPoint("TOPLEFT", armor * SLOT_STEP, -2)
                armor = armor + 1
            else
                button:SetPoint("TOPLEFT", weapons * SLOT_STEP, -40)
                weapons = weapons + 1
            end
            button.icon = button:CreateTexture(nil, "BACKGROUND")
            button.icon:SetAllPoints()
            button.icon:SetTexture(SlotIcon(slot[1]))
            button.border = button:CreateTexture(nil, "ARTWORK")
            button.border:SetTexture("Interface\\Buttons\\UI-Quickslot2")
            button.border:SetWidth(SLOT_SIZE * 1.72)
            button.border:SetHeight(SLOT_SIZE * 1.72)
            button.border:SetPoint("CENTER", 0, -1)
            button.selected = button:CreateTexture(nil, "OVERLAY")
            button.selected:SetTexture("Interface\\Buttons\\CheckButtonHilight")
            button.selected:SetBlendMode("ADD")
            button.selected:SetAllPoints()
            button:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
            button:SetPushedTexture("Interface\\Buttons\\UI-Quickslot-Depress")
            button.slot, button.label = slot[1], slot[2]
            button:SetScript("OnClick", function()
                Sound("igMainMenuOptionCheckBoxOn")
                page.slot, page.page = slot[1], 1
                page:Refresh()
            end)
            button:SetScript("OnEnter", function(self)
                GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
                GameTooltip:SetText(self.label)
                GameTooltip:Show()
            end)
            button:SetScript("OnLeave", function() GameTooltip:Hide() end)
            slotButtons[index] = button
        end
    end

    function page:Refresh()
        if not LoadLooks() then
            missing:SetText("The appearance catalog (Emberforge_Collections_Looks) is not installed.")
            missing:Show()
            for _, cell in ipairs(self.cells) do
                cell:Hide()
            end
            return
        end
        if #slotButtons == 0 then
            MakeSlotBar()
        end
        missing:Hide()
        for _, button in ipairs(slotButtons) do
            if button.slot == self.slot then
                button.selected:Show()
                slotName:SetText(button.label)
            else
                button.selected:Hide()
            end
        end
        local looks, mine = self:Looks()
        local perPage = GRID_COLUMNS * GRID_ROWS
        local pagesTotal = math.max(1, math.ceil(#looks / perPage))
        self.page = math.max(1, math.min(self.page, pagesTotal))
        status:SetText(string.format("Page %d of %d", self.page, pagesTotal))
        if self.page > 1 then previous:Enable() else previous:Disable() end
        if self.page < pagesTotal then nextPage:Enable() else nextPage:Disable() end
        count:SetText(string.format("%d of %d looks collected", mine, #looks))
        local x, y, z, facing = Camera(self.slot)
        for index, cell in ipairs(self.cells) do
            local look = looks[(self.page - 1) * perPage + index]
            cell.look = look
            if look then
                cell:Show()
                cell.collected = LookCollected(look)
                if cell.collected then
                    cell.tint:Hide()
                    cell.edge:Hide()
                else
                    cell.tint:Show()
                    cell.edge:Show()
                end
                local model = cell.model
                model:SetUnit("player")
                model:Undress()
                model:TryOn("item:" .. look[4])
                model:SetFacing(facing)
                model:SetPosition(x, y, z)
            else
                cell:Hide()
            end
        end
    end
    page.slotButtons = slotButtons
    return page
end

pages.Appearances = AppearancePage()

-- /collections camera [x y z [facing]]: tries a camera on the open appearance slot, or prints the one in use.
local function CameraCommand(args)
    local page = pages.Appearances
    local x, y, z, facing = args:match("^(%S+)%s+(%S+)%s+(%S+)%s*(%S*)")
    x, y, z, facing = tonumber(x), tonumber(y), tonumber(z), tonumber(facing)
    if x and y and z then
        cameraOverride[page.slot] = { x, y, z, facing or select(4, Camera(page.slot)) }
        if page:IsShown() then
            page:Refresh()
        end
    end
    local cx, cy, cz, cf = Camera(page.slot)
    DEFAULT_CHAT_FRAME:AddMessage(string.format("Collections camera, %s: %.2f %.2f %.2f %.2f%s", page.slot, cx, cy,
        cz, cf, cameraOverride[page.slot] and " (tried; unscaled)" or ""))
end

-- Opening, the server's lists, and the game's companion events ----------------------------------------------------
frame:SetScript("OnShow", function()
    Sound("igCharacterInfoOpen")
    Send("HELLO")
    ShowPage(current or "Mounts")
end)
frame:SetScript("OnHide", function() Sound("igCharacterInfoClose") end)

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("COMPANION_LEARNED")
events:RegisterEvent("COMPANION_UPDATE")
events:SetScript("OnEvent", function(_, event, prefix, message, channel, sender)
    if event ~= "CHAT_MSG_ADDON" then
        if frame:IsShown() and (current == "Mounts" or current == "Pets") then
            pages[current]:Refresh()
        end
        return
    end
    if prefix ~= PREFIX or channel ~= "WHISPER" or sender ~= UnitName("player") then
        return
    end
    local tag = message:sub(1, 1)
    if tag == "H" or tag == "A" then
        incoming = incoming or { heirlooms = {}, appearances = {} }
        local into = tag == "H" and incoming.heirlooms or incoming.appearances
        for entry in message:sub(3):gmatch("%d+") do
            into[tonumber(entry)] = true
        end
    elseif tag == "P" then
        local creature = tonumber(message:match("^P,(%d+)"))
        if creature then
            OnCached(creature)
        end
    elseif tag == "E" then
        collected = incoming or { heirlooms = {}, appearances = {} }
        incoming = nil
        if frame:IsShown() and current and pages[current] then
            pages[current]:Refresh()
        end
    end
end)

function EmberforgeCollections_Toggle()
    if frame:IsShown() then
        frame:Hide()
    else
        frame:Show()
    end
end

BINDING_HEADER_EMBERFORGE = BINDING_HEADER_EMBERFORGE or "Project Emberforge"
BINDING_NAME_EMBERFORGE_COLLECTIONS_TOGGLE = "Collections"
SLASH_EMBERFORGECOLLECTIONS1 = "/collections"
SLASH_EMBERFORGECOLLECTIONS2 = "/collection"
SlashCmdList.EMBERFORGECOLLECTIONS = function(message)
    local command, rest = (message or ""):match("^%s*(%S*)%s*(.-)%s*$")
    if Lower(command) == "camera" then
        CameraCommand(rest)
    else
        EmberforgeCollections_Toggle()
    end
end

-- For the tests.
EmberforgeCollections_Pages = pages
EmberforgeCollections_Collected = function() return collected end
EmberforgeCollections_Companions = Companions
EmberforgeCollections_Camera = Camera
