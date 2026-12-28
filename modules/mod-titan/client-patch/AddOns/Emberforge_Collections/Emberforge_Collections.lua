-- Emberforge Collections: every mount, companion pet, heirloom and transmog appearance in the game, and which of
-- them your account has. Opened with /collections (or its key: Key Bindings, Project Emberforge).
--
--   Mounts, Pets   the journal: a list on the left (favorites, then the rest of yours, then every other one in the
--                  game, each alphabetical; right-click one of yours to make it a favorite), the one picked on the
--                  right on its backdrop: where it comes from, its flavor text, its model (turn it with the round
--                  buttons or by dragging). Mount / Summon under the list; Summon Random Favorite top right.
--   Heirlooms      item cards by kind of piece; collected ones in full color, the rest greyed out. Left-click a
--                  collected one to create a copy: on, if its slot is empty, else into your bags. As many as you like.
--   Appearances    round slot buttons (armor, then main and off hand with a weapon type menu), eighteen looks a page,
--                  each on your own character with the camera on that piece; collected first, the rest dimmed blue.
--                  A look shared by several items is one entry: its tooltip lists them with where each comes from
--                  (Tab cycles through them on the model). Browse only (change looks at the Transmogrifier). Its
--                  catalog is the load-on-demand Emberforge_Collections_Looks.
--
-- Drawn after the later Collections journal with this add-on's own art (Art/, drawn by
-- client-patch/build_collections_art.py, which also composes mockups of each tab from the same numbers as L below).
-- Nothing is borrowed from other add-ons, so it looks the same with or without a UI replacement.
--
-- The catalogs are generated (client-patch/build_collections.py: Data.lua, and DataLooks.lua in the Looks add-on).
-- Mounts and pets you have come from the game's companion list (the server teaches the account's to every
-- character: src/account_mounts.cpp). Favorites are the account's, in EmberforgeCollectionsDB (SavedVariables).
-- The server (src/collections.cpp) talks in addon whispers, prefix EFCO:
--   to server     HELLO (the window opened)   MAKE,<item> (create a collected heirloom)
--                 PREVIEW,<creature> (send me that creature, so its model can be shown)
--   from server   H,<item>,... collected heirlooms   A,<item>,... collected appearances (in parts)   E (the end)
--                 P,<creature> (it is in the client's cache now)

local PREFIX = "EFCO"
local LOOKS_ADDON = "Emberforge_Collections_Looks"
local ART = "Interface\\AddOns\\Emberforge_Collections\\Art\\"
local WIDTH, HEIGHT = 703, 606
local ROWS, ROW_STEP = 11, 46
local GRID_COLUMNS, GRID_ROWS = 6, 3
local QUALITY_HEX = { [0] = "ff9d9d9d", [1] = "ffffffff", [2] = "ff1eff00", [3] = "ff0070dd", [4] = "ffa335ee",
    [5] = "ffff8000", [7] = "ffe6cc80" }
local GOLD, WHITE, GREY = { 1, 0.82, 0 }, { 1, 1, 1 }, { 0.5, 0.5, 0.5 }
local HEIRLOOM = { 0.9, 0.8, 0.5 }
local SOURCE_NAMES = { Q = "Quest", V = "Vendor", D = "Drop", W = "World Drop" }

-- The layout (x right, y down from the window's top left), shared with client-patch/collections_preview.py.
local L = {
    portrait = { -6, -6, 62 }, close = { WIDTH - 26, 1, 24 },
    total = { 72, 37, 128, 20 }, random = { WIDTH - 40, 28, 34 },
    list = { 5, 64, 263, 514 }, scroll = { 270, 64, 16, 514 }, display = { 288, 64, WIDTH - 293, 514 },
    search = { 14, 73, 148, 19 }, filter = { 168, 73, 88, 19 },
    rows = { 10, 100 }, icon = 37, rowBody = { 47, 0, 208, 46 },
    action = { 7, 582, 138, 20 },
    inset = { 5, 64, WIDTH - 10, 536 }, bar = { 250, 40, 170, 14 },
    lookSearch = { 470, 38, 116, 19 }, lookFilter = { 592, 38, 92, 19 },
    slotY = 86, slotSize = 28, dropdown = { 514, 89, 160, 20 },
    cells = { 66, 146, 82, 114, 94, 126 }, page = { WIDTH / 2, 551 },
}
-- The slot buttons' x, in groups: head .. wrist | hands .. feet | main hand, off hand.
local SLOT_X = {
    HEAD = 32, SHOULDER = 66, BACK = 99, CHEST = 131, SHIRT = 163, TABARD = 197, WRIST = 230,
    HANDS = 283, WAIST = 317, LEGS = 349, FEET = 382, MAINHAND = 436, OFFHAND = 470,
}
local PORTRAIT = {
    Mounts = "Interface\\Icons\\Ability_Mount_RidingHorse", Pets = "Interface\\Icons\\INV_Box_PetCarrier_01",
    Heirlooms = "Interface\\Icons\\INV_Shoulder_29", Appearances = "Interface\\Icons\\INV_Misc_Gem_Amethyst_02",
}

local DATA = EmberforgeCollectionsData or {}

-- What the account has: heirloom and appearance item entries from the server.
local collected = { heirlooms = {}, appearances = {} }
local incoming                                          -- the lists being received (HELLO ... E)
local collectedListeners = {}                           -- called with the lists each time a whole one is in
local previewAsked = {}                                 -- creatures asked for with PREVIEW this session

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function Sound(name)
    if PlaySound then
        PlaySound(name)
    end
end

local function Lower(text)
    return (text or ""):lower()
end

local function SortByName(a, b)
    return Lower(a.name) < Lower(b.name)
end

-- The account's favorite mounts and pets: { MOUNT = { [spell] = true }, CRITTER = { ... } }. SavedVariables load
-- after this file runs, so it is looked up each time.
local function Favorites(kind)
    EmberforgeCollectionsDB = EmberforgeCollectionsDB or {}
    local db = EmberforgeCollectionsDB
    db.favorites = db.favorites or {}
    db.favorites[kind] = db.favorites[kind] or {}
    return db.favorites[kind]
end

-- Building blocks --------------------------------------------------------------------------------------------------
local function Place(region, parent, box)
    region:SetPoint("TOPLEFT", parent, "TOPLEFT", box[1], -box[2])
    if box[3] then
        region:SetWidth(box[3])
        region:SetHeight(box[4] or box[3])
    end
end

local function Art(parent, name, layer, box)
    local texture = parent:CreateTexture(nil, layer or "ARTWORK")
    texture:SetTexture(ART .. name)
    if box then
        Place(texture, parent, box)
    end
    return texture
end

local function Text(parent, font, layer)
    return parent:CreateFontString(nil, layer or "OVERLAY", font or "GameFontHighlight")
end

local function Round(texture, path)
    if SetPortraitToTexture then
        SetPortraitToTexture(texture, path)
    else
        texture:SetTexture(path)
    end
end

-- A grey stone button (Filter, Mount): its label, an optional gold arrow on the right.
local function GreyButton(parent, box, label, arrow)
    local button = CreateFrame("Button", nil, parent)
    Place(button, parent, box)
    button:SetNormalTexture(ART .. "ButtonGrey")
    button:SetPushedTexture(ART .. "ButtonGreyLit")
    button:SetHighlightTexture(ART .. "ButtonGreyLit", "ADD")
    local text = Text(button, "GameFontNormalSmall")
    text:SetPoint("CENTER", arrow and -4 or 0, 0)
    text:SetText(label)
    button.label = text
    if arrow then
        local tip = Art(button, "Arrow", "OVERLAY")
        tip:SetWidth(14)
        tip:SetHeight(14)
        tip:SetPoint("RIGHT", -3, 0)
    end
    function button:SetText(value) text:SetText(value) end
    function button:GetText() return text:GetText() end
    return button
end

-- A dark rounded box with a magnifier and a grey "Search" hint.
local function SearchBox(parent, box, onChange)
    local edit = CreateFrame("EditBox", nil, parent)
    Place(edit, parent, box)
    edit:SetAutoFocus(false)
    edit:SetFontObject(GameFontHighlightSmall)
    edit:SetTextInsets(22, 6, 0, 0)
    local back = edit:CreateTexture(nil, "BACKGROUND")
    back:SetTexture(ART .. "Box")
    back:SetAllPoints()
    local glass = Art(edit, "Magnifier", "ARTWORK")
    glass:SetWidth(14)
    glass:SetHeight(14)
    glass:SetPoint("LEFT", 5, 0)
    local hint = Text(edit, "GameFontDisableSmall")
    hint:SetPoint("LEFT", 22, 0)
    hint:SetText("Search")
    edit:SetScript("OnTextChanged", function(self) onChange(Lower(self:GetText())) end)
    edit:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    edit:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    edit:SetScript("OnEditFocusGained", function() hint:Hide() end)
    edit:SetScript("OnEditFocusLost", function(self)
        if self:GetText() == "" then
            hint:Show()
        end
    end)
    return edit
end

-- A menu of options (Filter, the weapon types): the stock drop-down menu, built fresh each time it opens.
local menuFrame
local function Menu(anchor, items)
    if not EasyMenu then
        return
    end
    menuFrame = menuFrame or CreateFrame("Frame", "EmberforgeCollectionsMenu", UIParent, "UIDropDownMenuTemplate")
    EasyMenu(items, menuFrame, anchor, 0, 0, "MENU")
end

-- The gold filigree in an inset's bottom corners.
local function Corners(parent)
    local right = Art(parent, "Corner", "BORDER")
    right:SetWidth(96)
    right:SetHeight(96)
    right:SetPoint("BOTTOMRIGHT", -2, 2)
    local left = Art(parent, "Corner", "BORDER")
    left:SetWidth(96)
    left:SetHeight(96)
    left:SetPoint("BOTTOMLEFT", 2, 2)
    left:SetTexCoord(1, 0, 0, 1)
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
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeCollections")

local back = frame:CreateTexture(nil, "BACKGROUND")
back:SetTexture(ART .. "Frame")
back:SetAllPoints()
back:SetTexCoord(0, WIDTH / 1024, 0, HEIGHT / 1024)
local portraitBox = L.portrait
local portrait = frame:CreateTexture(nil, "ARTWORK")
local inner = math.floor(portraitBox[3] * 0.84)
local offset = math.floor((portraitBox[3] - inner) / 2)
Place(portrait, frame, { portraitBox[1] + offset, portraitBox[2] + offset, inner })
Art(frame, "PortraitRing", "OVERLAY", portraitBox)
local title = Text(frame, "GameFontNormal")
title:SetPoint("TOP", 0, -6)
title:SetText("Collections")

local close = CreateFrame("Button", nil, frame)
Place(close, frame, L.close)
close:SetNormalTexture(ART .. "Close")
close:SetPushedTexture(ART .. "CloseDown")
close:SetHighlightTexture(ART .. "Close", "ADD")
close:SetScript("OnClick", function() frame:Hide() end)

local pages, tabs, current = {}, {}, nil
local TABS = { { "Mounts", "Mounts" }, { "Pets", "Pet Journal" }, { "Heirlooms", "Heirlooms" },
    { "Appearances", "Appearances" } }

local function Page()
    local page = CreateFrame("Frame", nil, frame)
    page:SetAllPoints()
    page:Hide()
    return page
end

local function ShowPage(name)
    current = name
    for index, tab in ipairs(tabs) do
        local picked = tab.key == name
        tab.normal:SetTexture(ART .. (picked and "TabPicked" or "Tab"))
        tab:SetHeight(picked and 36 or 32)
        tab.text:SetTextColor(unpack(picked and WHITE or GOLD))
        if picked then
            frame.selectedTab = index
            title:SetText(tab.label)
        end
    end
    Round(portrait, PORTRAIT[name])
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
end

-- The tabs along the bottom edge; the picked one taller, with a gold rim.
for index, entry in ipairs(TABS) do
    local tab = CreateFrame("Button", "EmberforgeCollectionsTab" .. index, frame)
    tab.key, tab.label = entry[1], entry[2]
    tab.normal = tab:CreateTexture(nil, "BACKGROUND")
    tab.normal:SetAllPoints()
    tab.normal:SetTexture(ART .. "Tab")
    tab.text = Text(tab, "GameFontNormalSmall")
    tab.text:SetPoint("CENTER", 0, 1)
    tab.text:SetText(entry[2])
    tab:SetWidth((tab.text:GetStringWidth() or 60) + 34)
    tab:SetHeight(32)
    if index == 1 then
        tab:SetPoint("TOPLEFT", frame, "BOTTOMLEFT", 12, 2)
    else
        tab:SetPoint("TOPLEFT", tabs[index - 1], "TOPRIGHT", 2, 0)
    end
    tab:SetScript("OnClick", function()
        Sound("igCharacterInfoTab")
        ShowPage(entry[1])
    end)
    tabs[index] = tab
end
frame.numTabs = #TABS

-- Mounts and Pets --------------------------------------------------------------------------------------------------
-- Where a mount or pet comes from: the catalog's "Kind|where" ("Vendor|Breanni"), else the item that teaches it.
local function SourceLine(item)
    local kind, where = (item.where or ""):match("^([^|]*)|(.*)$")
    if kind and kind ~= "" then
        return "|cffffd100" .. kind .. ":|r " .. where
    end
    if item.source and item.source ~= "" then
        return "|cffffd100Item:|r " .. item.source
    end
    return ""
end

local function SourceKind(item)
    local kind = (item.where or ""):match("^([^|]*)|")
    if kind == "Vendor" or kind == "Quest" or kind == "Drop" then
        return kind
    end
    return "Other"
end

-- The list: your favorites, then the rest of yours (the game's companion list), then the catalog's others, each
-- alphabetical. filter (optional): { collected, missing, sources = { Vendor = true, ... } } (nil: all shown).
local function Companions(kind, search, filter)
    local catalog = kind == "MOUNT" and DATA.mounts or DATA.pets
    local favorites = Favorites(kind)
    local owned, favored, have, others = {}, {}, {}, {}
    local info = {}
    for _, entry in ipairs(catalog or {}) do
        info[entry[1]] = entry
    end
    for index = 1, GetNumCompanions(kind) do
        local creature, name, spell, icon, active = GetCompanionInfo(kind, index)
        if spell then
            owned[spell] = true
            local entry = info[spell] or {}
            local item = { spell = spell, creature = creature, name = name, icon = icon, active = active,
                index = index, owned = true, source = entry[3], where = entry[4], flavor = entry[5],
                favorite = favorites[spell] or nil }
            local into = item.favorite and favored or have
            into[#into + 1] = item
        end
    end
    for _, entry in ipairs(catalog or {}) do
        if not owned[entry[1]] then
            local name, _, icon = GetSpellInfo(entry[1])
            if name then
                others[#others + 1] = { spell = entry[1], creature = entry[2], name = name, icon = icon,
                    source = entry[3], where = entry[4], flavor = entry[5] }
            end
        end
    end
    local function Keep(item)
        if search and search ~= "" and not Lower(item.name):find(search, 1, true) then
            return false
        end
        if filter then
            if (item.owned and not filter.collected) or (not item.owned and not filter.missing) then
                return false
            end
            if filter.sources and not filter.sources[SourceKind(item)] then
                return false
            end
        end
        return true
    end
    local list = {}
    for _, group in ipairs({ favored, have, others }) do
        table.sort(group, SortByName)
        for _, item in ipairs(group) do
            if Keep(item) then
                list[#list + 1] = item
            end
        end
    end
    return list, #favored + #have, #favored + #have + #others
end

-- Summons a random favorite, or any of yours if there are none.
local function SummonRandom(kind)
    local favorites, mine = {}, {}
    local chosen = Favorites(kind)
    for index = 1, GetNumCompanions(kind) do
        local _, _, spell = GetCompanionInfo(kind, index)
        if spell then
            mine[#mine + 1] = index
            if chosen[spell] then
                favorites[#favorites + 1] = index
            end
        end
    end
    local pool = #favorites > 0 and favorites or mine
    if #pool > 0 then
        CallCompanion(kind, pool[math.random(#pool)])
    end
end

-- Shows a creature on a model. One the client hasn't met isn't in its cache and shows nothing: the server is asked
-- for it (PREVIEW, once a session), and P,<creature> sets it again (OnCached below). A short retry covers the cache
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

local function RotateButton(parent, model, art, step)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(26)
    button:SetHeight(26)
    button:SetNormalTexture(ART .. art)
    button:SetHighlightTexture(ART .. art, "ADD")
    button:SetScript("OnUpdate", function(self, elapsed)
        if self:GetButtonState() == "PUSHED" then
            model.rotation = (model.rotation or 0) + step * elapsed
            model:SetFacing(model.rotation)
        end
    end)
    return button
end

-- A vertical scroll bar: the dark track, a stone thumb, round arrow buttons. onScroll(offset) in whole rows.
local function ScrollBar(parent, name, box, onScroll)
    local holder = CreateFrame("Frame", nil, parent)
    Place(holder, parent, box)
    local up = CreateFrame("Button", nil, holder)
    up:SetPoint("TOP")
    up:SetWidth(box[3])
    up:SetHeight(box[3])
    up:SetNormalTexture(ART .. "ScrollUp")
    up:SetHighlightTexture(ART .. "ScrollUp", "ADD")
    local down = CreateFrame("Button", nil, holder)
    down:SetPoint("BOTTOM")
    down:SetWidth(box[3])
    down:SetHeight(box[3])
    down:SetNormalTexture(ART .. "ScrollDown")
    down:SetHighlightTexture(ART .. "ScrollDown", "ADD")
    local bar = CreateFrame("Slider", name, holder)
    bar:SetPoint("TOPLEFT", 0, -box[3])
    bar:SetPoint("BOTTOMRIGHT", 0, box[3])
    bar:SetOrientation("VERTICAL")
    bar:SetValueStep(1)
    bar:SetMinMaxValues(0, 0)
    bar:SetValue(0)
    local track = bar:CreateTexture(nil, "BACKGROUND")
    track:SetTexture(ART .. "ScrollTrack")
    track:SetAllPoints()
    bar:SetThumbTexture(ART .. "ScrollThumb")
    local thumb = bar.GetThumbTexture and bar:GetThumbTexture()
    if thumb then
        thumb:SetWidth(box[3] - 2)
        thumb:SetHeight(22)
    end
    bar:SetScript("OnValueChanged", function(_, value) onScroll(math.floor((value or 0) + 0.5)) end)
    up:SetScript("OnClick", function() bar:SetValue((bar:GetValue() or 0) - 1) end)
    down:SetScript("OnClick", function() bar:SetValue((bar:GetValue() or 0) + 1) end)
    return bar
end

local function CompanionPage(kind, totalLabel, actionLabels, scrollName)
    local page = Page()
    page.offset, page.rows = 0, {}
    page.filter = { collected = true, missing = true, sources = { Vendor = true, Quest = true, Drop = true,
        Other = true } }

    -- totals, and the random favorite button
    Art(page, "Box", "ARTWORK", L.total)
    local totalText = Text(page, "GameFontNormalSmall")
    totalText:SetPoint("LEFT", page, "TOPLEFT", L.total[1] + 10, -(L.total[2] + L.total[4] / 2))
    totalText:SetText(totalLabel)
    local total = Text(page, "GameFontHighlightSmall")
    total:SetPoint("RIGHT", page, "TOPLEFT", L.total[1] + L.total[3] - 10, -(L.total[2] + L.total[4] / 2))
    page.total = total
    local random = CreateFrame("Button", nil, page)
    Place(random, page, L.random)
    random.icon = random:CreateTexture(nil, "ARTWORK")
    random.icon:SetPoint("TOPLEFT", 2, -2)
    random.icon:SetPoint("BOTTOMRIGHT", -2, 2)
    random.icon:SetTexture(kind == "MOUNT" and "Interface\\Icons\\Ability_Mount_WhiteDireWolf"
        or "Interface\\Icons\\INV_Box_PetCarrier_01")
    local randomEdge = Art(random, "IconFrameGold", "OVERLAY")
    randomEdge:SetPoint("TOPLEFT", -2, 2)
    randomEdge:SetPoint("BOTTOMRIGHT", 2, -2)
    random:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    random:SetScript("OnClick", function() SummonRandom(kind) end)
    local randomText = Text(page, "GameFontHighlight")
    randomText:SetPoint("RIGHT", random, "LEFT", -8, 0)
    randomText:SetJustifyH("RIGHT")
    randomText:SetText("Summon Random\nFavorite " .. (kind == "MOUNT" and "Mount" or "Pet"))
    page.random = random

    -- the list's inset, search and filter
    local list = page:CreateTexture(nil, "BORDER")
    Place(list, page, L.list)
    list:SetTexture(0.04, 0.035, 0.03, 1)
    SearchBox(page, L.search, function(text)
        page.search = text
        page.offset = 0
        page:Refresh()
    end)
    local filter = GreyButton(page, L.filter, "Filter", true)
    filter:SetScript("OnClick", function(self)
        local f = page.filter
        local function Toggle(key, sub)
            return function()
                if sub then
                    f.sources[sub] = not f.sources[sub]
                else
                    f[key] = not f[key]
                end
                page.offset = 0
                page:Refresh()
            end
        end
        Menu(self, {
            { text = "Collected", checked = f.collected, func = Toggle("collected") },
            { text = "Not Collected", checked = f.missing, func = Toggle("missing") },
            { text = "Sources", isTitle = true, notCheckable = true },
            { text = "Vendor", checked = f.sources.Vendor, func = Toggle(nil, "Vendor") },
            { text = "Quest", checked = f.sources.Quest, func = Toggle(nil, "Quest") },
            { text = "Drop", checked = f.sources.Drop, func = Toggle(nil, "Drop") },
            { text = "Other", checked = f.sources.Other, func = Toggle(nil, "Other") },
        })
    end)
    page.filterButton = filter

    -- the display: its backdrop, the picked one's icon, name, source, flavor and model
    local display = CreateFrame("Frame", nil, page)
    Place(display, page, L.display)
    local backdrop = display:CreateTexture(nil, "BACKGROUND")
    backdrop:SetTexture(ART .. "MountBackdrop")
    backdrop:SetAllPoints()
    local icon = display:CreateTexture(nil, "ARTWORK")
    Place(icon, display, { 28, 34, 34 })
    Art(display, "IconFrame", "OVERLAY", { 27, 33, 36 })
    local name = Text(display, "GameFontHighlightLarge")
    name:SetPoint("LEFT", display, "TOPLEFT", 74, -51)
    name:SetWidth(L.display[3] - 90)
    name:SetJustifyH("LEFT")
    local source = Text(display, "GameFontHighlight")
    source:SetPoint("TOPLEFT", 26, -78)
    source:SetWidth(L.display[3] - 52)
    source:SetJustifyH("LEFT")
    local flavor = Text(display, "GameFontNormal")
    flavor:SetPoint("TOPLEFT", source, "BOTTOMLEFT", 0, -2)
    flavor:SetWidth(L.display[3] - 52)
    flavor:SetJustifyH("LEFT")

    local model = CreateFrame("PlayerModel", nil, display)
    model:SetPoint("TOPLEFT", 10, -130)
    model:SetPoint("BOTTOMRIGHT", -10, 40)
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
    local left = RotateButton(display, model, "RotateLeft", 2)
    left:SetPoint("BOTTOM", display, "BOTTOM", -17, 8)
    local right = RotateButton(display, model, "RotateRight", -2)
    right:SetPoint("LEFT", left, "RIGHT", 8, 0)

    -- Mount / Summon under the list
    local action = GreyButton(page, L.action, actionLabels[1])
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
    page.model, page.name, page.source, page.flavor, page.action = model, name, source, flavor, action

    function page:Pick(item)
        local again = self.picked and item and self.picked.spell == item.spell
        self.picked = item
        if not item then
            name:SetText("")
            source:SetText("")
            flavor:SetText("")
            icon:SetTexture(nil)
            action:Disable()
            action.label:SetTextColor(unpack(GREY))
            model.creature = nil
            model:ClearModel()
            self:Draw()
            return
        end
        icon:SetTexture(item.icon)
        icon:SetDesaturated(not item.owned)
        name:SetText(item.name)
        source:SetText(SourceLine(item) .. (item.owned and "" or "\n|cff808080Not collected|r"))
        flavor:SetText(item.flavor or "")
        if item.owned then
            action:Enable()
            action.label:SetTextColor(unpack(GOLD))
            action:SetText(item.active and actionLabels[2] or actionLabels[1])
        else
            action:Disable()
            action.label:SetTextColor(unpack(GREY))
            action:SetText(actionLabels[1])
        end
        if not again or model.creature ~= item.creature then
            model.rotation = 0
            model:SetFacing(0)
            ShowCreature(model, item.creature)
        end
        self:Draw()
    end

    -- The rows: a square icon with a favorite star on its corner, the name on a dark body (gold edged if picked).
    -- The list clips the last, part-shown row.
    local clip = CreateFrame("ScrollFrame", nil, page)
    clip:SetPoint("TOPLEFT", page, "TOPLEFT", L.list[1], -(L.rows[2] - 4))
    clip:SetWidth(L.list[3])
    clip:SetHeight(L.list[2] + L.list[4] - L.rows[2] + 2)
    local child = CreateFrame("Frame", nil, clip)
    child:SetWidth(L.list[3])
    child:SetHeight(ROWS * ROW_STEP + 8)
    clip:SetScrollChild(child)
    local bx, by, bw, bh = unpack(L.rowBody)
    for index = 1, ROWS do
        local row = CreateFrame("Button", nil, child)
        row:SetPoint("TOPLEFT", L.rows[1] - L.list[1], -4 - (index - 1) * ROW_STEP)
        row:SetWidth(bx + bw)
        row:SetHeight(bh)
        row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
        row.body = Art(row, "Row", "BACKGROUND", { bx, by, bw, bh })
        row.hilite = Art(row, "RowHilite", "HIGHLIGHT", { bx, by, bw, bh })
        row.icon = row:CreateTexture(nil, "ARTWORK")
        Place(row.icon, row, { 0, 4, L.icon })
        Art(row, "IconFrame", "OVERLAY", { -1, 3, L.icon + 2 })
        row.star = Art(row, "Star", "OVERLAY", { -6, -3, 18 })
        row.text = Text(row, "GameFontNormal")
        row.text:SetPoint("LEFT", row, "LEFT", bx + 9, 0)
        row.text:SetWidth(bw - 18)
        row.text:SetHeight(bh - 8)
        row.text:SetJustifyH("LEFT")
        row:SetScript("OnClick", function(self, button)
            local item = self.item
            if not item then
                return
            end
            if button == "RightButton" then
                if item.owned then
                    local favorites = Favorites(kind)
                    favorites[item.spell] = not favorites[item.spell] or nil
                    page:Refresh()
                end
                return
            end
            page:Pick(item)
        end)
        row:SetScript("OnEnter", function(self)
            if self.item and self.item.owned then
                GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
                GameTooltip:SetText(self.item.name)
                GameTooltip:AddLine(self.item.favorite and "Right-click to remove from favorites."
                    or "Right-click to add to favorites.", 0.5, 0.5, 0.5)
                GameTooltip:Show()
            end
        end)
        row:SetScript("OnLeave", function() GameTooltip:Hide() end)
        page.rows[index] = row
    end
    page.list = { rows = page.rows }
    page:EnableMouseWheel(true)
    page:SetScript("OnMouseWheel", function(_, delta)
        if page.bar then
            page.bar:SetValue((page.bar:GetValue() or 0) - delta * 3)
        end
    end)
    page.bar = ScrollBar(page, scrollName, L.scroll, function(value)
        page.offset = value
        page:Draw()
    end)

    function page:Draw()
        local items = self.items or {}
        for index, row in ipairs(self.rows) do
            local item = items[index + self.offset]
            row.item = item
            if item then
                row:Show()
                row.icon:SetTexture(item.icon)
                row.icon:SetDesaturated(not item.owned)
                row.text:SetText(item.name)
                row.text:SetTextColor(unpack(item.owned and GOLD or GREY))
                local picked = self.picked and self.picked.spell == item.spell
                row.body:SetTexture(ART .. (picked and "RowPicked" or "Row"))
                if item.favorite then row.star:Show() else row.star:Hide() end
            else
                row:Hide()
            end
        end
    end

    function page:Refresh()
        local items, have = Companions(kind, self.search, self.filter)
        self.items = items
        total:SetText(have)
        local most = math.max(0, #items - (ROWS - 1))
        self.offset = math.min(self.offset, most)
        self.bar:SetMinMaxValues(0, most)
        -- The one picked stays picked (its state may have changed), else the first.
        local picked, again = self.picked, nil
        for _, item in ipairs(items) do
            if picked and item.spell == picked.spell then
                again = item
                break
            end
            again = again or item
        end
        self:Pick(again)
    end
    return page
end

pages.Mounts = CompanionPage("MOUNT", "Total Mounts", { "Mount", "Dismount" }, "EmberforgeCollectionsMountScroll")
pages.Pets = CompanionPage("CRITTER", "Total Pets", { "Summon", "Dismiss" }, "EmberforgeCollectionsPetScroll")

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

-- The stone inset the Heirlooms and Appearances pages sit on, with the gold corners.
local function StoneInset(page)
    local inset = CreateFrame("Frame", nil, page)
    Place(inset, page, L.inset)
    local stone = inset:CreateTexture(nil, "BACKGROUND")
    stone:SetTexture(ART .. "Stone")
    stone:SetAllPoints()
    Corners(inset)
    return inset
end

-- A green progress bar with "have/total" on it.
local function ProgressBar(page)
    Art(page, "Bar", "ARTWORK", L.bar)
    local fill = Art(page, "BarFill", "OVERLAY", { L.bar[1] + 2, L.bar[2] + 2, 2, L.bar[4] - 4 })
    local text = Text(page, "GameFontHighlightSmall")
    text:SetPoint("CENTER", page, "TOPLEFT", L.bar[1] + L.bar[3] / 2, -(L.bar[2] + L.bar[4] / 2))
    return function(have, total)
        text:SetText(have .. "/" .. total)
        fill:SetWidth(math.max(1, (L.bar[3] - 4) * (total > 0 and have / total or 0)))
        if have > 0 then fill:Show() else fill:Hide() end
    end, text
end

local function PageButtons(page, onTurn)
    local status = Text(page, "GameFontHighlight")
    status:SetPoint("CENTER", page, "TOPLEFT", L.page[1] - 22, -L.page[2])
    local function Button(art, x, step)
        local button = CreateFrame("Button", nil, page)
        Place(button, page, { L.page[1] + x, L.page[2] - 11, 22 })
        button:SetNormalTexture(ART .. art)
        button:SetDisabledTexture(ART .. art .. "Off")
        button:SetHighlightTexture(ART .. art, "ADD")
        button:SetScript("OnClick", function()
            Sound("igAbiliityPageTurn")
            onTurn(step)
        end)
        return button
    end
    return status, Button("PagePrev", 28, -1), Button("PageNext", 54, 1)
end

-- Heirlooms --------------------------------------------------------------------------------------------------------
local CARD_COLUMNS, CARD_W, CARD_H, HEADER_H = 3, 210, 50, 26
local CARDS_TOP, CARDS_BOTTOM = 100, 530

local function HeirloomPage()
    local page = Page()
    page.page = 1
    StoneInset(page)
    page.SetProgress = ProgressBar(page)
    SearchBox(page, L.lookSearch, function(text)
        page.search = text
        page.page = 1
        page:Refresh()
    end)
    local cells, headers = {}, {}
    page.cells = cells
    local status, previous, nextPage = PageButtons(page, function(step)
        page.page = page.page + step
        page:Refresh()
    end)
    page:EnableMouseWheel(true)
    page:SetScript("OnMouseWheel", function(_, delta)
        page.page = page.page - delta
        page:Refresh()
    end)

    -- A card: the item's icon in a gold edge, its name beside it.
    local function Cell()
        local cell = CreateFrame("Button", nil, page)
        cell:SetWidth(CARD_W - 8)
        cell:SetHeight(CARD_H - 6)
        cell.icon = cell:CreateTexture(nil, "ARTWORK")
        Place(cell.icon, cell, { 4, 4, 36 })
        Art(cell, "IconFrameGold", "OVERLAY", { 1, 1, 42 })
        local hilight = cell:CreateTexture(nil, "HIGHLIGHT")
        hilight:SetTexture("Interface\\Buttons\\ButtonHilight-Square")
        hilight:SetBlendMode("ADD")
        hilight:SetAllPoints(cell.icon)
        cell.text = Text(cell, "GameFontHighlightSmall")
        cell.text:SetPoint("LEFT", cell.icon, "RIGHT", 10, 0)
        cell.text:SetWidth(CARD_W - 64)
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

    -- Laid out in lines (a header per kind of piece, then its cards three to a line), cut into pages.
    function page:Refresh()
        local groups, have, total = {}, 0, 0
        for _, entry in ipairs(DATA.heirlooms or {}) do
            total = total + 1
            have = have + (collected.heirlooms[entry[1]] and 1 or 0)
            if not self.search or self.search == "" or Lower(entry[3]):find(self.search, 1, true) then
                local group = groups[entry[2]] or {}
                groups[entry[2]] = group
                group[#group + 1] = { entry = entry[1], name = entry[3] }
            end
        end
        self.SetProgress(have, total)
        local lines = {}
        for index, label in ipairs(DATA.heirloomGroups or {}) do
            local group = groups[index]
            if group then
                table.sort(group, SortByName)
                lines[#lines + 1] = { header = label }
                for first = 1, #group, CARD_COLUMNS do
                    local line = {}
                    for k = first, math.min(#group, first + CARD_COLUMNS - 1) do
                        line[#line + 1] = group[k]
                    end
                    lines[#lines + 1] = line
                end
            end
        end
        local pageOf, pageCount, y = {}, 1, CARDS_TOP
        for index, line in ipairs(lines) do
            local h = line.header and HEADER_H or CARD_H
            -- a header never ends a page
            local need = line.header and h + CARD_H or h
            if y + need > CARDS_BOTTOM and y > CARDS_TOP then
                pageCount, y = pageCount + 1, CARDS_TOP
            end
            pageOf[index] = { pageCount, y }
            y = y + h
        end
        self.page = math.max(1, math.min(self.page, pageCount))
        status:SetText(string.format("Page %d / %d", self.page, pageCount))
        if self.page > 1 then previous:Enable() else previous:Disable() end
        if self.page < pageCount then nextPage:Enable() else nextPage:Disable() end
        for _, cell in ipairs(cells) do
            cell:Hide()
        end
        for _, header in ipairs(headers) do
            header:Hide()
        end
        local usedCells, usedHeaders = 0, 0
        for index, line in ipairs(lines) do
            local at = pageOf[index]
            if at[1] == self.page then
                if line.header then
                    usedHeaders = usedHeaders + 1
                    local header = headers[usedHeaders] or Text(page, "GameFontNormalLarge")
                    headers[usedHeaders] = header
                    header:ClearAllPoints()
                    header:SetPoint("TOPLEFT", page, "TOPLEFT", 36, -at[2] - 4)
                    header:SetText(line.header)
                    header:Show()
                else
                    for column, item in ipairs(line) do
                        usedCells = usedCells + 1
                        local cell = cells[usedCells] or Cell()
                        cells[usedCells] = cell
                        cell:ClearAllPoints()
                        cell:SetPoint("TOPLEFT", page, "TOPLEFT", 36 + (column - 1) * (CARD_W + 4), -at[2])
                        cell.entry = item.entry
                        local owned = collected.heirlooms[item.entry]
                        cell.icon:SetTexture(GetItemIcon(item.entry) or "Interface\\Icons\\INV_Misc_QuestionMark")
                        cell.icon:SetDesaturated(not owned)
                        cell.text:SetText(item.name)
                        cell.text:SetTextColor(unpack(owned and HEIRLOOM or GREY))
                        cell.owned = owned
                        cell:Show()
                    end
                end
            end
        end
    end
    return page
end

pages.Heirlooms = HeirloomPage()

-- Appearances ------------------------------------------------------------------------------------------------------
-- The camera on each slot's piece. The cells show your own character (DressUpModel:SetUnit("player")), undressed but
-- for the one item. Per slot: { x, y, z, facing }: x moves the model toward the camera (zoom), y sideways, z up
-- (negative brings a high piece such as the head down into view), facing in radians (pi: its back to the camera).
-- The numbers are for a human-sized model in an 82x114 cell and are scaled by the race's height below (the model's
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

-- The slot buttons' art: armor uses the paperdoll's empty slot art, the hands an icon of the weapon type picked.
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
    FISHING = "INV_Fishingpole_02", MISCWEAPON = "INV_Misc_Wrench_01",
}
local OFF_HAND = { SHIELD = true, HELD = true }

local function SlotIcon(key)
    if ARMOR_SLOT[key] then
        local _, texture = GetInventorySlotInfo(ARMOR_SLOT[key])
        return texture or "Interface\\PaperDoll\\UI-PaperDoll-Slot-Chest"
    end
    return "Interface\\Icons\\" .. (WEAPON_ICON[key] or "INV_Misc_QuestionMark")
end

local lookOf, keyOf                                       -- item entry -> its look, its section (once loaded)

local function LoadLooks()
    if not DATA.looks then
        LoadAddOn(LOOKS_ADDON)
    end
    if DATA.looks and not lookOf then
        lookOf, keyOf = {}, {}
        for key, looks in pairs(DATA.looks) do
            for _, look in ipairs(looks) do
                for index = 4, #look do
                    lookOf[look[index]] = look
                    keyOf[look[index]] = key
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

-- A look's named items: { name, source word, item }, the catalog's "name~S|name~S" paired with its first ids.
local function LookItems(look)
    local items = {}
    for part in ((look[3] or "") .. "|"):gmatch("([^|]*)|") do
        if part ~= "" then
            local name, code = part:match("^(.-)~(%a)$")
            local item = look[3 + #items + 1]
            items[#items + 1] = { name = name or part, source = SOURCE_NAMES[code or "W"] or "World Drop",
                item = item, collected = item and collected.appearances[item] or false }
        end
    end
    return items
end

-- A look's tooltip (also the Transmogrifier's, through EmberforgeCollections_API): the item picked (pick, 1 ..),
-- Collected or not, the other items with this look and where each comes from, and how to cycle them. Returns the pick
-- (clamped to the items there are).
local function FillLookTooltip(tooltip, look, pick, isCollected)
    local items = LookItems(look)
    pick = math.max(1, math.min(pick or 1, #items))
    local hex = QUALITY_HEX[look[2]] or "ffffffff"
    local shown = items[pick]
    tooltip:AddLine("|c" .. hex .. (shown and shown.name or "?") .. "|r")
    if isCollected then
        tooltip:AddLine("Collected", 0.1, 1, 0.1)
    else
        tooltip:AddLine("Not collected", 0.5, 0.5, 0.5)
    end
    if #items > 0 then
        tooltip:AddLine(" ")
        tooltip:AddLine("Other items using this appearance:", 1, 0.82, 0)
        for index, item in ipairs(items) do
            local mark = index == pick and "|TInterface\\AddOns\\Emberforge_Collections\\Art\\Arrow:10|t " or "     "
            if item.collected then
                tooltip:AddDoubleLine(mark .. "|c" .. hex .. item.name .. "|r", "Collected", 1, 1, 1, 0.1, 1, 0.1)
            else
                tooltip:AddDoubleLine(mark .. "|c" .. hex .. item.name .. "|r", item.source, 1, 1, 1, 1, 1, 1)
            end
        end
        local more = #look - 3 - #items
        if more > 0 then
            tooltip:AddLine("... and " .. more .. " more.", 0.5, 0.5, 0.5)
        end
    end
    if #items > 1 then
        tooltip:AddLine(" ")
        tooltip:AddLine("Press Tab to cycle through items.", 0.5, 0.5, 0.5)
    end
    return pick
end

local function AppearancePage()
    local page = Page()
    page.slot, page.page, page.cells = "HEAD", 1, {}
    page.filter = { collected = true, missing = true }
    local slotButtons = {}
    StoneInset(page)
    local setProgress = ProgressBar(page)

    local missing = Text(page, "GameFontDisable")
    missing:SetPoint("CENTER", 0, 0)
    missing:SetWidth(520)
    page.missing = missing

    SearchBox(page, L.lookSearch, function(text)
        page.search = text
        page.page = 1
        page:Refresh()
    end)
    local filter = GreyButton(page, L.lookFilter, "Filter", true)
    filter:SetScript("OnClick", function(self)
        local f = page.filter
        local function Toggle(key)
            return function()
                f[key] = not f[key]
                page.page = 1
                page:Refresh()
            end
        end
        Menu(self, {
            { text = "Collected", checked = f.collected, func = Toggle("collected") },
            { text = "Not Collected", checked = f.missing, func = Toggle("missing") },
        })
    end)

    -- the weapon type menu beside the hand buttons
    local dropdown = CreateFrame("Button", nil, page)
    Place(dropdown, page, L.dropdown)
    local dropBack = dropdown:CreateTexture(nil, "BACKGROUND")
    dropBack:SetTexture(ART .. "Box")
    dropBack:SetPoint("TOPLEFT")
    dropBack:SetPoint("BOTTOMRIGHT", -20, 0)
    local dropArrow = Art(dropdown, "DropArrow", "ARTWORK")
    dropArrow:SetWidth(L.dropdown[4])
    dropArrow:SetHeight(L.dropdown[4])
    dropArrow:SetPoint("RIGHT")
    local dropText = Text(dropdown, "GameFontHighlightSmall")
    dropText:SetPoint("LEFT", 8, 0)
    dropText:SetWidth(L.dropdown[3] - 32)
    dropText:SetJustifyH("LEFT")
    page.dropdown, page.dropText = dropdown, dropText

    -- the selected cell (its blue glow) and the item its tooltip points at (Tab cycles)
    -- (a 1x1 button with no art: a CLICK binding needs a shown button; Tab is taken only while over a look and out
    -- of combat, where override bindings are allowed)
    local cycler = CreateFrame("Button", "EmberforgeCollectionsCycle", page)
    cycler:SetWidth(1)
    cycler:SetHeight(1)
    cycler:SetPoint("TOPLEFT")
    local function InCombat()
        return InCombatLockdown and InCombatLockdown()
    end

    local function ShowTooltip(cell)
        if not cell.look then
            return
        end
        GameTooltip:SetOwner(cell, "ANCHOR_RIGHT")
        cell.pick = FillLookTooltip(GameTooltip, cell.look, cell.pick, cell.collected)
        GameTooltip:Show()
    end
    page.ShowTooltip = ShowTooltip

    cycler:SetScript("OnClick", function()
        local cell = page.hovered
        if cell and cell.look then
            local count = #LookItems(cell.look)
            if count > 1 then
                cell.pick = (cell.pick or 1) % count + 1
                local item = LookItems(cell.look)[cell.pick].item or cell.look[4]
                cell.model:Undress()
                cell.model:TryOn("item:" .. item)
                ShowTooltip(cell)
            end
        end
    end)

    local cx, cy, cw, ch, xs, ys = unpack(L.cells)
    for index = 1, GRID_COLUMNS * GRID_ROWS do
        local cell = CreateFrame("Button", nil, page)
        local column, row = (index - 1) % GRID_COLUMNS, math.floor((index - 1) / GRID_COLUMNS)
        Place(cell, page, { cx + column * xs, cy + row * ys, cw, ch })
        cell.back = Art(cell, "Cell", "BACKGROUND")
        cell.back:SetAllPoints()
        cell.edge = Art(cell, "CellMissing", "BACKGROUND")    -- not collected: a blue-grey cell
        cell.edge:SetAllPoints()
        cell.model = CreateFrame("DressUpModel", nil, cell)
        cell.model:SetPoint("TOPLEFT", 4, -4)
        cell.model:SetPoint("BOTTOMRIGHT", -4, 4)
        cell.model:EnableMouse(false)
        -- over the model: the dimming blue wash, the picked glow
        local over = CreateFrame("Frame", nil, cell)
        over:SetAllPoints()
        over:SetFrameLevel(cell.model:GetFrameLevel() + 2)
        cell.tint = over:CreateTexture(nil, "OVERLAY")
        cell.tint:SetPoint("TOPLEFT", 4, -4)
        cell.tint:SetPoint("BOTTOMRIGHT", -4, 4)
        cell.tint:SetTexture(0.08, 0.12, 0.22, 0.5)
        cell.glow = Art(over, "CellPicked", "OVERLAY")
        cell.glow:SetPoint("TOPLEFT", -4, 4)
        cell.glow:SetPoint("BOTTOMRIGHT", 4, -4)
        cell.glow:Hide()
        cell.hilite = Art(over, "CellHilite", "OVERLAY")
        cell.hilite:SetAllPoints()
        cell.hilite:Hide()
        cell:SetScript("OnClick", function(self)
            page.selected = self.look
            page:Refresh()
        end)
        cell:SetScript("OnEnter", function(self)
            page.hovered = self
            self.hilite:Show()
            if SetOverrideBindingClick and not InCombat() then
                SetOverrideBindingClick(cycler, true, "TAB", "EmberforgeCollectionsCycle")
            end
            ShowTooltip(self)
        end)
        cell:SetScript("OnLeave", function(self)
            page.hovered = nil
            self.hilite:Hide()
            if ClearOverrideBindings and not InCombat() then
                ClearOverrideBindings(cycler)
            end
            GameTooltip:Hide()
        end)
        page.cells[index] = cell
    end

    local status, previous, nextPage = PageButtons(page, function(step)
        page.page = page.page + step
        page:Refresh()
    end)
    page.status, page.previous, page.next = status, previous, nextPage
    page:EnableMouseWheel(true)
    page:SetScript("OnMouseWheel", function(_, delta)
        page.page = page.page - delta
        page:Refresh()
    end)

    -- The slot's looks: collected first, then the rest (each as the catalog has them: alphabetical).
    function page:Looks()
        local mine, others = {}, {}
        local f = self.filter
        for _, look in ipairs((DATA.looks or {})[self.slot] or {}) do
            if not self.search or self.search == "" or Lower(look[3]):find(self.search, 1, true) then
                if LookCollected(look) then
                    if f.collected then
                        mine[#mine + 1] = look
                    end
                elseif f.missing then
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

    -- The weapon types the hand buttons pick from, in the catalog's order.
    local function HandTypes(hand)
        local types = {}
        for _, slot in ipairs(DATA.slots or {}) do
            if not ARMOR_SLOT[slot[1]] and (OFF_HAND[slot[1]] or false) == (hand == "OFFHAND") then
                types[#types + 1] = slot
            end
        end
        return types
    end

    local function PickSlot(key)
        Sound("igMainMenuOptionCheckBoxOn")
        if key == "MAINHAND" or key == "OFFHAND" then
            page.hand = key
            local types = HandTypes(key)
            local keep = page.weapon and page.weapon[key]
            page.weapon = page.weapon or {}
            page.weapon[key] = keep or (types[1] and types[1][1])
            page.slot = page.weapon[key]
        else
            page.hand = nil
            page.slot = key
        end
        page.page, page.selected = 1, nil
        page:Refresh()
    end

    dropdown:SetScript("OnClick", function(self)
        local hand = page.hand or "MAINHAND"
        local items = {}
        for _, slot in ipairs(HandTypes(hand)) do
            items[#items + 1] = { text = slot[2], checked = page.slot == slot[1], func = function()
                page.hand = hand
                page.weapon = page.weapon or {}
                page.weapon[hand] = slot[1]
                page.slot, page.page, page.selected = slot[1], 1, nil
                page:Refresh()
            end }
        end
        Menu(self, items)
    end)

    -- The round slot buttons, made with the catalog the first time the page opens: the armor slots it has, then a
    -- main hand and an off hand button if it has weapons or off-hands.
    local function MakeSlotBar()
        local keys, labels, hasMain, hasOff = {}, {}, false, false
        for _, slot in ipairs(DATA.slots or {}) do
            if ARMOR_SLOT[slot[1]] then
                keys[#keys + 1] = slot[1]
                labels[slot[1]] = slot[2]
            elseif OFF_HAND[slot[1]] then
                hasOff = true
            else
                hasMain = true
            end
        end
        if hasMain then
            keys[#keys + 1] = "MAINHAND"
            labels.MAINHAND = "Main Hand"
        end
        if hasOff then
            keys[#keys + 1] = "OFFHAND"
            labels.OFFHAND = "Off Hand"
        end
        for index, key in ipairs(keys) do
            local button = CreateFrame("Button", nil, page)
            local size = L.slotSize
            Place(button, page, { SLOT_X[key], L.slotY, size })
            button.icon = button:CreateTexture(nil, "BACKGROUND")
            button.icon:SetPoint("TOPLEFT", 3, -3)
            button.icon:SetPoint("BOTTOMRIGHT", -3, 3)
            button.ring = Art(button, "SlotRing", "ARTWORK")
            button.ring:SetAllPoints()
            button.selected = Art(button, "SlotRingPicked", "OVERLAY")
            button.selected:SetAllPoints()
            button:SetHighlightTexture(ART .. "SlotRingPicked", "ADD")
            button.slot, button.label = key, labels[key]
            button:SetScript("OnClick", function() PickSlot(key) end)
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
        local open = self.hand or self.slot
        for _, button in ipairs(slotButtons) do
            local key = button.slot
            local icon = key == "MAINHAND" and SlotIcon((self.weapon or {}).MAINHAND or "SWORD1H")
                or key == "OFFHAND" and SlotIcon((self.weapon or {}).OFFHAND or "SHIELD") or SlotIcon(key)
            Round(button.icon, icon)
            if key == open then button.selected:Show() else button.selected:Hide() end
        end
        local label = ""
        for _, slot in ipairs(DATA.slots or {}) do
            if slot[1] == self.slot then
                label = slot[2]
            end
        end
        dropText:SetText(self.hand and label or "")
        if self.hand then dropdown:Enable() else dropdown:Disable() end
        local looks, mine = self:Looks()
        local perPage = GRID_COLUMNS * GRID_ROWS
        local pagesTotal = math.max(1, math.ceil(#looks / perPage))
        self.page = math.max(1, math.min(self.page, pagesTotal))
        status:SetText(string.format("Page %d / %d", self.page, pagesTotal))
        if self.page > 1 then previous:Enable() else previous:Disable() end
        if self.page < pagesTotal then nextPage:Enable() else nextPage:Disable() end
        setProgress(mine, #looks)
        local x, y, z, facing = Camera(self.slot)
        for index, cell in ipairs(self.cells) do
            local look = looks[(self.page - 1) * perPage + index]
            if cell.look ~= look then
                cell.pick = 1
            end
            cell.look = look
            if look then
                cell:Show()
                cell.collected = LookCollected(look)
                if cell.collected then
                    cell.back:Show()
                    cell.edge:Hide()
                    cell.tint:Hide()
                else
                    cell.back:Hide()
                    cell.edge:Show()
                    cell.tint:Show()
                end
                if self.selected == look then cell.glow:Show() else cell.glow:Hide() end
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
frame:SetScript("OnHide", function()
    Sound("igCharacterInfoClose")
    -- closed while over a look: give Tab back
    if ClearOverrideBindings and EmberforgeCollectionsCycle and not (InCombatLockdown and InCombatLockdown()) then
        ClearOverrideBindings(EmberforgeCollectionsCycle)
    end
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
        for _, listener in ipairs(collectedListeners) do
            listener(collected)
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

-- What the Transmogrifier's window (Emberforge_Transmog) reuses: the looks catalog, its cameras and tooltip, and the
-- account's collected appearances (asked for with HELLO; OnCollected listeners run each time a whole list is in).
EmberforgeCollections_API = {
    ART = ART,
    WEAPON_ICON = WEAPON_ICON,
    Camera = Camera,
    LoadLooks = LoadLooks,
    LookOf = function(entry) return LoadLooks() and lookOf[entry] or nil end,
    KeyOf = function(entry) return LoadLooks() and keyOf[entry] or nil end,
    LookCollected = LookCollected,
    LookItems = LookItems,
    FillLookTooltip = FillLookTooltip,
    Data = function() LoadLooks() return DATA end,
    Collected = function() return collected end,
    Request = function() Send("HELLO") end,
    OnCollected = function(listener) collectedListeners[#collectedListeners + 1] = listener end,
}

-- For the tests.
EmberforgeCollections_Pages = pages
EmberforgeCollections_Collected = function() return collected end
EmberforgeCollections_Companions = Companions
EmberforgeCollections_Camera = Camera
EmberforgeCollections_SummonRandom = SummonRandom
