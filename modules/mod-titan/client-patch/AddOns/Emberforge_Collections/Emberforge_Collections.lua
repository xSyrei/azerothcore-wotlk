-- Emberforge Collections: every mount, companion pet, heirloom and transmog appearance in the game, and which of
-- them your account has. Opened with /collections (or its key: Key Bindings, Project Emberforge).
--
--   Mounts, Pets   a directory on the left (yours first, then every other one in the game, each alphabetical), the
--                  one picked on the right: its model, where it comes from, and Summon for yours.
--   Heirlooms      by kind of piece; collected ones in full color, the rest greyed out. Left-click a collected one to
--                  create a copy: on, if its slot is empty, else into your bags. As many as you like.
--   Appearances    by slot, each look on your own character; collected first, the rest tinted blue. A look shared
--                  by several items is one entry: its tooltip lists them. Browse only (change looks at the
--                  Transmogrifier). Its catalog is the load-on-demand Emberforge_Collections_Looks.
--
-- The catalogs are generated (client-patch/build_collections.py: Data.lua, and DataLooks.lua in the Looks add-on).
-- Mounts and pets you have come from the game's companion list (the server teaches the account's to every
-- character: src/account_mounts.cpp). The server (src/collections.cpp) talks in addon whispers, prefix EFCO:
--   to server     HELLO (the window opened)   MAKE,<item> (create a collected heirloom)
--   from server   H,<item>,... collected heirlooms   A,<item>,... collected appearances (in parts)   E (the end)
-- The look is the Darkmoon window's (Emberforge_Darkmoon's EmberforgeChrome) when it is there, else a plain frame.

local PREFIX = "EFCO"
local LOOKS_ADDON = "Emberforge_Collections_Looks"
local WIDTH, HEIGHT = 860, 580
local GOLD, WHITE, GREY = { 1, 0.82, 0 }, { 1, 1, 1 }, { 0.5, 0.5, 0.5 }
local SUBTEXT = { 0.86, 0.64, 0.32 }
local BLUE = { 0.28, 0.6, 1 }
local DISPLAY_FONT, BODY_FONT = "Fonts\\MORPHEUS.TTF", "Fonts\\FRIZQT__.TTF"
local LIST_ROWS = 15
local GRID_COLUMNS, GRID_ROWS = 6, 3
local HEIRLOOM_COLUMNS = 3
local QUALITY_HEX = { [2] = "ff1eff00", [3] = "ff0070dd", [4] = "ffa335ee", [5] = "ffff8000", [7] = "ffe6cc80" }

local DATA = EmberforgeCollectionsData or {}
local CHROME = EmberforgeChrome

-- What the account has: heirloom and appearance item entries from the server.
local collected = { heirlooms = {}, appearances = {} }
local incoming                                          -- the lists being received (HELLO ... E)

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function Text(parent, size, color, font)
    local text = parent:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    text:SetFont(font or BODY_FONT, size)
    text:SetShadowOffset(1, -1)
    text:SetTextColor(unpack(color or WHITE))
    return text
end

-- A box: the chrome's nine-slice (Panel, Button, ButtonHot, Pill...), else a plain backdrop.
local function Skin(target, look)
    if CHROME then
        CHROME.Slice9(target, look or "Panel", (look == "Panel" or look == nil) and 14 or 10)
        return
    end
    target:SetBackdrop({ bgFile = "Interface\\ChatFrame\\ChatFrameBackground",
        edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 12,
        insets = { left = 3, right = 3, top = 3, bottom = 3 } })
    local hot = look == "ButtonHot"
    target:SetBackdropColor(hot and 0.3 or 0.04, hot and 0.13 or 0.03, hot and 0.03 or 0.02, 0.9)
    target:SetBackdropBorderColor(0.55, 0.41, 0.2, 1)
end

local function Panel(parent, x, y, width, height)
    local panel = CreateFrame("Frame", nil, parent)
    panel:SetPoint("TOPLEFT", x, y)
    panel:SetWidth(width)
    panel:SetHeight(height)
    Skin(panel, "Panel")
    return panel
end

local function Button(parent, label, width, onClick)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(width)
    button:SetHeight(26)
    Skin(button, "Button")
    button.label = Text(button, 12, GOLD)
    button.label:SetPoint("CENTER", 0, 0)
    button.label:SetText(label)
    button:SetHighlightTexture("Interface\\Buttons\\UI-Common-MouseHilight", "ADD")
    button:SetScript("OnClick", onClick)
    return button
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
frame:SetPoint("CENTER", 0, 20)
frame:SetFrameStrata("HIGH")
frame:SetToplevel(true)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", frame.StartMoving)
frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeCollections")
if CHROME then
    CHROME.Dress(frame)
else
    Skin(frame, "Panel")
end

local title = Text(frame, 22, GOLD, DISPLAY_FONT)
title:SetPoint("TOP", 0, -40)
title:SetText("Collections")
local close = CreateFrame("Button", nil, frame, "UIPanelCloseButton")
close:SetPoint("TOPRIGHT", -36, -16)
close:SetFrameLevel(frame:GetFrameLevel() + 32)         -- over the chrome's border (+30)
close:SetScript("OnClick", function() frame:Hide() end)
local count = Text(frame, 12, SUBTEXT)
count:SetPoint("TOPRIGHT", -30, -82)

local pages, tabs, current = {}, {}, nil
local TAB_NAMES = { "Mounts", "Pets", "Heirlooms", "Appearances" }

local function Page()
    local page = CreateFrame("Frame", nil, frame)
    page:SetPoint("TOPLEFT", 26, -104)
    page:SetPoint("BOTTOMRIGHT", -26, 26)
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
    for _, tab in ipairs(tabs) do
        Skin(tab, tab.name == name and "ButtonHot" or "Button")
        tab.label:SetTextColor(unpack(tab.name == name and WHITE or GOLD))
    end
end

for index, name in ipairs(TAB_NAMES) do
    local tab = Button(frame, name, 120, function() ShowPage(name) end)
    tab.name = name
    tab:SetPoint("TOPLEFT", 30 + (index - 1) * 126, -72)
    tabs[index] = tab
end

-- A scrolling list: a pool of rows, the mouse wheel and a slider.
local function List(parent, x, y, width, rowHeight, rows, onRow)
    local list = CreateFrame("Frame", nil, parent)
    list:SetPoint("TOPLEFT", x, y)
    list:SetWidth(width)
    list:SetHeight(rowHeight * rows)
    list.items, list.offset, list.rows = {}, 0, {}
    local slider = CreateFrame("Slider", nil, list)
    slider:SetPoint("TOPRIGHT", 14, 0)
    slider:SetPoint("BOTTOMRIGHT", 14, 0)
    slider:SetWidth(10)
    slider:SetOrientation("VERTICAL")
    slider:SetThumbTexture("Interface\\Buttons\\UI-ScrollBar-Knob")
    slider:SetValueStep(1)
    list.slider = slider
    for index = 1, rows do
        local row = CreateFrame("Button", nil, list)
        row:SetPoint("TOPLEFT", 0, -(index - 1) * rowHeight)
        row:SetWidth(width)
        row:SetHeight(rowHeight)
        row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
        onRow(row)
        list.rows[index] = row
    end
    function list:Draw()
        local most = math.max(0, #self.items - rows)
        self.offset = math.max(0, math.min(self.offset, most))
        slider:SetMinMaxValues(0, most)
        slider:SetValue(self.offset)
        if most == 0 then
            slider:Hide()
        else
            slider:Show()
        end
        for index, row in ipairs(self.rows) do
            local item = self.items[index + self.offset]
            row.item = item
            if item then
                row:Show()
                self:DrawRow(row, item)
            else
                row:Hide()
            end
        end
    end
    function list:Scroll(delta)
        self.offset = self.offset - delta * 3
        self:Draw()
    end
    list:EnableMouseWheel(true)
    list:SetScript("OnMouseWheel", function(self, delta) self:Scroll(delta) end)
    slider:SetScript("OnValueChanged", function(_, value)
        value = math.floor(value + 0.5)
        if value ~= list.offset then
            list.offset = value
            list:Draw()
        end
    end)
    return list
end

local function SearchBox(parent, x, y, width, onChange)
    local box = CreateFrame("EditBox", nil, parent, "InputBoxTemplate")
    box:SetPoint("TOPLEFT", x, y)
    box:SetWidth(width)
    box:SetHeight(22)
    box:SetAutoFocus(false)
    box:SetFontObject(ChatFontNormal)
    box:SetScript("OnTextChanged", function(self) onChange(Lower(self:GetText())) end)
    box:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    box:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    local hint = Text(box, 11, GREY)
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
-- The directory: the companions you have (the game's list) first, then the catalog's others, each alphabetical, with
-- a "Not collected" line between.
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

local function CompanionPage(kind, noun)
    local page = Page()
    local directory = Panel(page, 0, 0, 300, 450)
    local search
    local display = Panel(page, 312, 0, 496, 450)

    local model = CreateFrame("PlayerModel", nil, display)
    model:SetPoint("TOPLEFT", 12, -12)
    model:SetPoint("BOTTOMRIGHT", -12, 110)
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
        -- A creature the client hasn't seen yet shows once the server has answered its query: set it again.
        if self.retry then
            self.retry = self.retry - elapsed
            if self.retry <= 0 then
                self.retry = nil
                self:SetCreature(self.creature)
            end
        end
    end)
    local name = Text(display, 20, GOLD, DISPLAY_FONT)
    name:SetPoint("BOTTOMLEFT", 20, 74)
    local source = Text(display, 12, WHITE)
    source:SetPoint("TOPLEFT", name, "BOTTOMLEFT", 0, -6)
    source:SetWidth(330)
    source:SetJustifyH("LEFT")
    local action = Button(display, "Summon", 130, function(self)
        local item = page.picked
        if item and item.owned then
            if item.active then
                DismissCompanion(kind)
            else
                CallCompanion(kind, item.index)
            end
        end
    end)
    action:SetPoint("BOTTOMRIGHT", -20, 24)
    page.model, page.name, page.source, page.action = model, name, source, action

    function page:Pick(item)
        self.picked = item
        if not item then
            name:SetText("")
            source:SetText("")
            action:Hide()
            model:ClearModel()
            return
        end
        name:SetText(item.name)
        name:SetTextColor(unpack(item.owned and GOLD or GREY))
        local from = item.source and item.source ~= "" and item.source
        if item.owned then
            source:SetText(from and ("|cffffd100From:|r " .. from) or "Collected")
        else
            source:SetText((from and ("|cffffd100From:|r " .. from .. "\n") or "") .. "|cff808080Not collected|r")
        end
        if item.owned then
            action:Show()
            action.label:SetText(item.active and "Dismiss" or "Summon")
        else
            action:Hide()
        end
        model.creature = item.creature
        model:SetCreature(item.creature)
        model.rotation = 0
        model:SetFacing(0)
        model.retry = 0.6
        self.list:Draw()
    end

    local list = List(directory, 10, -40, 266, 26, LIST_ROWS, function(row)
        row.icon = row:CreateTexture(nil, "ARTWORK")
        row.icon:SetWidth(22)
        row.icon:SetHeight(22)
        row.icon:SetPoint("LEFT", 2, 0)
        row.text = Text(row, 12, WHITE)
        row.text:SetPoint("LEFT", row.icon, "RIGHT", 8, 0)
        row.text:SetWidth(220)
        row.text:SetJustifyH("LEFT")
        row.picked = row:CreateTexture(nil, "BACKGROUND")
        row.picked:SetAllPoints()
        row.picked:SetTexture(1, 0.82, 0, 0.12)
        row:SetScript("OnClick", function(self)
            if self.item and not self.item.divider then
                page:Pick(self.item)
            end
        end)
    end)
    function list:DrawRow(row, item)
        if item.divider then
            row.icon:Hide()
            row.text:SetText("|cff808080--  " .. item.name .. "  --|r")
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

    search = SearchBox(directory, 16, -12, 256, function(text)
        page.search = text
        page:Refresh()
    end)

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

pages.Mounts = CompanionPage("MOUNT", "mounts")
pages.Pets = CompanionPage("CRITTER", "pets")

-- Heirlooms --------------------------------------------------------------------------------------------------------
local function HeirloomPage()
    local page = Page()
    local panel = Panel(page, 0, 0, 808, 450)
    local cells, headers = {}, {}
    page.cells = cells
    local scroll = 0

    local function Cell()
        local cell = CreateFrame("Button", nil, panel)
        cell:SetWidth(250)
        cell:SetHeight(40)
        cell.icon = cell:CreateTexture(nil, "ARTWORK")
        cell.icon:SetWidth(34)
        cell.icon:SetHeight(34)
        cell.icon:SetPoint("LEFT", 2, 0)
        cell.text = Text(cell, 12, WHITE)
        cell.text:SetPoint("LEFT", cell.icon, "RIGHT", 8, 0)
        cell.text:SetWidth(200)
        cell.text:SetJustifyH("LEFT")
        cell:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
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

    local function Header()
        local header = Text(panel, 14, GOLD, DISPLAY_FONT)
        header:SetJustifyH("LEFT")
        return header
    end

    -- Laid out top to bottom: a header per kind with pieces, then the pieces three to a row.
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
        for _, header in ipairs(headers) do
            header:Hide()
        end
        local y, used, shown = -14 + scroll, 0, 0
        for index, label in ipairs(DATA.heirloomGroups or {}) do
            local group = groups[index]
            if group then
                table.sort(group, SortByName)
                shown = shown + 1
                local header = headers[shown] or Header()
                headers[shown] = header
                header:ClearAllPoints()
                header:SetPoint("TOPLEFT", 18, y)
                header:SetText(label)
                local visible = y <= 0 and y > -430
                if visible then
                    header:Show()
                end
                y = y - 22
                for position, item in ipairs(group) do
                    used = used + 1
                    local cell = cells[used] or Cell()
                    cells[used] = cell
                    local column = (position - 1) % HEIRLOOM_COLUMNS
                    if position > 1 and column == 0 then
                        y = y - 44
                    end
                    cell:ClearAllPoints()
                    cell:SetPoint("TOPLEFT", 16 + column * 262, y)
                    cell.entry = item.entry
                    local owned = collected.heirlooms[item.entry]
                    cell.icon:SetTexture(GetItemIcon(item.entry))
                    cell.icon:SetDesaturated(not owned)
                    cell.text:SetText(item.name)
                    cell.text:SetTextColor(unpack(owned and { 0.9, 0.8, 0.5 } or GREY))
                    cell.owned = owned
                    if y <= 0 and y > -410 then
                        cell:Show()
                    end
                end
                y = y - 52
            end
        end
        page.height = scroll - y                        -- everything's height, however far it is scrolled
    end
    panel:EnableMouseWheel(true)
    panel:SetScript("OnMouseWheel", function(_, delta)
        scroll = math.max(0, math.min(scroll - delta * 44, math.max(0, (page.height or 0) - 430)))
        page:Refresh()
    end)
    return page
end

pages.Heirlooms = HeirloomPage()

-- Appearances ------------------------------------------------------------------------------------------------------
-- How each slot's look is framed on the character: portrait zoom (0..1, toward the head), then the model moved
-- (toward the camera, sideways, up), and turned (radians; the back faces away).
local FRAMING = {
    HEAD = { 0.9, 0, 0, 0 }, SHOULDER = { 0.7, 0, 0, 0 }, BACK = { 0.4, 0, 0, 0, math.pi },
    CHEST = { 0.45, 0, 0, 0 }, SHIRT = { 0.45, 0, 0, 0 }, TABARD = { 0.45, 0, 0, 0 }, WRIST = { 0.3, 0, 0, 0 },
    HANDS = { 0.25, 0, 0, 0 }, WAIST = { 0.2, 0.6, 0, 0.25 }, LEGS = { 0, 0.6, 0, 0.5 }, FEET = { 0, 1, 0, 0.9 },
}
local WEAPON_FRAMING = { 0, 0, 0, 0 }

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

local function AppearancePage()
    local page = Page()
    local slots = Panel(page, 0, 0, 180, 450)
    local grid = Panel(page, 192, 0, 616, 450)
    page.slot, page.page, page.cells = "HEAD", 1, {}
    local slotButtons = {}

    local status = Text(grid, 12, SUBTEXT)
    status:SetPoint("BOTTOM", 0, 16)
    local missing = Text(grid, 13, GREY)
    missing:SetPoint("CENTER", 0, 0)
    missing:SetWidth(520)
    page.status, page.missing = status, missing

    local CELL_W, CELL_H = 92, 116
    for index = 1, GRID_COLUMNS * GRID_ROWS do
        local cell = CreateFrame("Button", nil, grid)
        local column, row = (index - 1) % GRID_COLUMNS, math.floor((index - 1) / GRID_COLUMNS)
        cell:SetPoint("TOPLEFT", 14 + column * (CELL_W + 6), -44 - row * (CELL_H + 8))
        cell:SetWidth(CELL_W)
        cell:SetHeight(CELL_H)
        Skin(cell, "Panel")
        cell.model = CreateFrame("DressUpModel", nil, cell)
        cell.model:SetPoint("TOPLEFT", 4, -4)
        cell.model:SetPoint("BOTTOMRIGHT", -4, 4)
        cell.model:EnableMouse(false)
        -- Not collected: a blue wash and a blue edge around the cell.
        cell.tint = cell:CreateTexture(nil, "OVERLAY")
        cell.tint:SetPoint("TOPLEFT", 3, -3)
        cell.tint:SetPoint("BOTTOMRIGHT", -3, 3)
        cell.tint:SetTexture(BLUE[1], BLUE[2], BLUE[3], 0.18)
        cell.edge = CreateFrame("Frame", nil, cell)
        cell.edge:SetAllPoints()
        cell.edge:SetFrameLevel(cell.model:GetFrameLevel() + 2)
        cell.edge:SetBackdrop({ edgeFile = "Interface\\Buttons\\WHITE8X8", edgeSize = 2 })
        cell.edge:SetBackdropBorderColor(BLUE[1], BLUE[2], BLUE[3], 0.9)
        cell:SetScript("OnEnter", function(self)
            local look = self.look
            if not look then
                return
            end
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:AddLine(self.collected and "Collected appearance" or "Appearance not collected",
                unpack(self.collected and GOLD or BLUE))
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

    local previous = Button(grid, "<", 32, function()
        page.page = page.page - 1
        page:Refresh()
    end)
    previous:SetPoint("BOTTOMLEFT", 16, 10)
    local nextPage = Button(grid, ">", 32, function()
        page.page = page.page + 1
        page:Refresh()
    end)
    nextPage:SetPoint("BOTTOMRIGHT", -16, 10)
    page.previous, page.next = previous, nextPage
    grid:EnableMouseWheel(true)
    grid:SetScript("OnMouseWheel", function(_, delta)
        page.page = page.page - delta
        page:Refresh()
    end)

    SearchBox(grid, 18, -12, 220, function(text)
        page.search = text
        page.page = 1
        page:Refresh()
    end)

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

    function page:Refresh()
        if not LoadLooks() then
            missing:SetText("The appearance catalog (Emberforge_Collections_Looks) is not installed.")
            missing:Show()
            for _, cell in ipairs(self.cells) do
                cell:Hide()
            end
            return
        end
        missing:Hide()
        for _, button in ipairs(slotButtons) do
            Skin(button, button.slot == self.slot and "ButtonHot" or "Button")
        end
        local looks, mine = self:Looks()
        local perPage = GRID_COLUMNS * GRID_ROWS
        local pagesTotal = math.max(1, math.ceil(#looks / perPage))
        self.page = math.max(1, math.min(self.page, pagesTotal))
        status:SetText(string.format("Page %d of %d", self.page, pagesTotal))
        count:SetText(string.format("%d of %d looks collected", mine, #looks))
        local framing = FRAMING[self.slot] or WEAPON_FRAMING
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
                if model.SetPortraitZoom then
                    model:SetPortraitZoom(framing[1])
                end
                model:SetPosition(framing[2], framing[3], framing[4])
                model:SetFacing(framing[5] or 0)
                model:TryOn("item:" .. look[4])
            else
                cell:Hide()
            end
        end
    end

    -- The slot list comes with the catalog: made the first time the page is opened.
    local refresh = page.Refresh
    function page:Refresh()
        if #slotButtons == 0 and LoadLooks() then
            for index, slot in ipairs(DATA.slots or {}) do
                local button = Button(slots, slot[2], 160, function()
                    page.slot, page.page = slot[1], 1
                    page:Refresh()
                end)
                button.slot = slot[1]
                button:SetHeight(15)
                button.label:SetFont(BODY_FONT, 11)
                button:SetPoint("TOPLEFT", 10, -10 - (index - 1) * 15.5)
                slotButtons[index] = button
            end
        end
        refresh(self)
    end
    page.slotButtons = slotButtons
    return page
end

pages.Appearances = AppearancePage()

-- Opening, the server's lists, and the game's companion events ----------------------------------------------------
frame:SetScript("OnShow", function()
    Send("HELLO")
    ShowPage(current or "Mounts")
end)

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
SlashCmdList.EMBERFORGECOLLECTIONS = EmberforgeCollections_Toggle

-- For the tests.
EmberforgeCollections_Pages = pages
EmberforgeCollections_Collected = function() return collected end
EmberforgeCollections_Companions = Companions
