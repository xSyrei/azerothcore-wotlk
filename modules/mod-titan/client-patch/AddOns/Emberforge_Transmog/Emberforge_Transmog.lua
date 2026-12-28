-- Emberforge Transmog: the Transmogrifier's window. Talking to the Transmogrifier (or `.transmog portable`) opens it
-- in place of the old gossip menu; walking away (or Escape, or the X) closes it.
--
--   left     "Show currently equipped gear" (drops every change not applied yet), your outfits (click: wear its
--            looks as pending changes; right-click: rename or delete), New Outfit, Save Outfit (over the outfit
--            picked, else as a new one) and your money. Outfits are free: as many as the server allows (CFG).
--   middle   your character in the looks picked (drag to turn it, the wheel or the buttons to zoom), the slot
--            buttons (purple: transmogrified, gold glow: the slot picked, green check: a change not applied yet,
--            the round arrow undoes it; right-click a slot to undo too) and Apply with what it all costs.
--   right    Items: the looks for the slot picked, on your own character with Collections' camera for that piece
--            (purple frame: the look picked, eye: the look worn now, the first cell hides the slot); Sources picks
--            what shows (collected, not collected, where they come from); Tab cycles a look's items in its tooltip.
--            Sets: the game's item sets with how many pieces you have (click: wear the pieces you have).
--            Custom Sets: your outfits on your character.
--
-- No restriction but the collection: any look you have fits any slot of its kind (src/transmog_window.cpp checks it
-- all again with mod-transmog's rules). The looks, cameras, tooltip and collected list are Emberforge_Collections'
-- (EmberforgeCollections_API); the state and its rules are Logic.lua (tested by tests/transmog_test.lua).
--
-- Drawn after the later retail Transmogrify window with this add-on's own art (Art/, client-patch/
-- build_transmog_art.py, which reads L below and composes a mockup from it), its own fonts (the client's Friz
-- Quadrata), menus, dialogs and tooltip, so it looks the same with or without a UI replacement.

local T = EmberforgeTransmogLogic
local API = EmberforgeCollections_API
local PREFIX = "EFTM"
local ART = "Interface\\AddOns\\Emberforge_Transmog\\Art\\"
local FONT = "Fonts\\FRIZQT__.TTF"
local COLUMNS, ROWS = 5, 4
local OUTFIT_ROWS = 13
local CARD_COLUMNS, CARD_ROWS = 3, 2
local ZOOM_MAX = 2.4
local SCALE_MAX = 1.3

local WIDTH, HEIGHT = 950, 516
-- The layout (x right, y down from the window's top left; x, y, width, height or size), read by
-- client-patch/build_transmog_art.py (the frame's insets are drawn where these say) and its preview. Integers only.
local L = {
    portrait = {-5, -6, 40},
    close = {931, 0, 17},
    column = {3, 18, 179, 495},
    equipped = {9, 33, 168, 32},
    separator = {9, 70, 166, 2},
    rows = {12, 77, 22, 28},
    rowBody = {27, 0, 126, 24},
    scroll = {166, 77, 12, 372},
    newOutfit = {9, 460, 163, 21},
    footer = {3, 487, 179, 26},
    save = {9, 491, 72, 18},
    money = {85, 492, 90, 16},
    backdrop = {185, 18, 387, 495},
    model = {190, 22, 378, 470},
    tools = {336, 24, 17, 21},
    tools2 = {517, 50, 17, 21},
    slotsLeft = {206, 112, 32, 44},
    slotsRight = {520, 178, 32, 44},
    weapons = {317, 448, 32, 46},
    apply = {484, 487, 82, 20},
    panel = {574, 35, 371, 475},
    tabs = {591, 18, 17, 3},
    search = {784, 45, 90, 17},
    sources = {880, 45, 56, 17},
    header = {586, 62, 300, 20},
    headerLine = {584, 82, 170, 4},
    weaponType = {716, 61, 160, 18},
    chips = {588, 92, 118, 20, 124},
    cells = {587, 125, 62, 80, 71, 88},
    cards = {589, 96, 110, 186, 118, 192},
    page = {718, 493, 18, 22},
}

local GOLD = { 1, 0.82, 0 }

-- Fonts of our own, so a UI replacement changing the stock ones changes nothing here.
local function Font(name, size, color, flags)
    local font = CreateFont(name)
    font:SetFont(FONT, size, flags or "")
    font:SetTextColor(unpack(color))
    font:SetShadowColor(0, 0, 0, 1)
    font:SetShadowOffset(1, -1)
    return font
end
local FONT_TITLE = Font("EmberforgeTransmogFontTitle", 12, { 0.96, 0.93, 0.86 })
local FONT_GOLD = Font("EmberforgeTransmogFontGold", 11, GOLD)
local FONT_GOLD_SMALL = Font("EmberforgeTransmogFontGoldSmall", 10, GOLD)
local FONT_WHITE = Font("EmberforgeTransmogFontWhite", 11, { 1, 1, 1 })
local FONT_WHITE_SMALL = Font("EmberforgeTransmogFontWhiteSmall", 10, { 1, 1, 1 })
local FONT_GREY = Font("EmberforgeTransmogFontGrey", 10, { 0.55, 0.55, 0.55 })
local FONT_GREEN = Font("EmberforgeTransmogFontGreen", 11, { 0.25, 1, 0.25 })
local FONT_HEADER = Font("EmberforgeTransmogFontHeader", 15, { 0.97, 0.95, 0.9 })
local FONT_DISABLED = Font("EmberforgeTransmogFontDisabled", 11, { 0.45, 0.42, 0.38 })

local state = T.New()
local ui = {
    slot = 0, tab = "Items", page = 1, cardPage = 1, search = "", zoom = 0, facing = 0, outfitScroll = 0,
    weapon = {}, picks = {},
    filter = { collected = true, missing = true, Q = true, V = true, D = true, W = true },
}

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function Sound(name)
    if PlaySound then
        PlaySound(name)
    end
end

local function Complain(text)
    if UIErrorsFrame then
        UIErrorsFrame:AddMessage(text, 1, 0.1, 0.1, 1)
    end
end

local function Collected()
    return API.Collected().appearances
end

local function ItemIcon(entry)
    return entry and entry > T.HIDDEN and GetItemIcon(entry) or "Interface\\Icons\\INV_Misc_QuestionMark"
end

local function MoneyText(copper)
    local gold, silver, cop = T.Money(copper)
    local coin = "|TInterface\\MoneyFrame\\UI-%sIcon:10:10:1:0|t"
    local parts = {}
    if gold > 0 then
        parts[#parts + 1] = gold .. coin:format("Gold")
    end
    if gold > 0 or silver > 0 then
        parts[#parts + 1] = silver .. coin:format("Silver")
    end
    parts[#parts + 1] = cop .. coin:format("Copper")
    return table.concat(parts, " ")
end

-- Building blocks -----------------------------------------------------------------------------------------------------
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
    local text = parent:CreateFontString(nil, layer or "OVERLAY")
    text:SetFontObject(font or FONT_GOLD)
    return text
end

-- A button drawn from our art: normal, lit (hover and pushed) and off textures; an optional label.
local function ArtButton(parent, box, normal, lit, off, label, font)
    local button = CreateFrame("Button", nil, parent)
    button:SetFrameLevel(parent:GetFrameLevel() + 5)      -- over the character's model, which spans the middle
    Place(button, parent, box)
    button:SetNormalTexture(ART .. normal)
    button:SetPushedTexture(ART .. (lit or normal))
    if lit then
        button:SetHighlightTexture(ART .. lit)
    end
    if off then
        button:SetDisabledTexture(ART .. off)
    end
    if label then
        local text = Text(button, font or FONT_GOLD)
        text:SetPoint("CENTER", 0, 0)
        text:SetText(label)
        button.label = text
    end
    return button
end

-- A flat dark plate with a thin bronze line around it (menus, dialogs).
local function Plate(frame)
    local back = frame:CreateTexture(nil, "BACKGROUND")
    back:SetAllPoints()
    back:SetTexture(0.04, 0.03, 0.025, 0.97)
    local function Line(point1, point2, horizontal)
        local line = frame:CreateTexture(nil, "BORDER")
        line:SetTexture(0.42, 0.32, 0.18, 1)
        line:SetPoint(point1)
        line:SetPoint(point2)
        if horizontal then line:SetHeight(1) else line:SetWidth(1) end
    end
    Line("TOPLEFT", "TOPRIGHT", true)
    Line("BOTTOMLEFT", "BOTTOMRIGHT", true)
    Line("TOPLEFT", "BOTTOMLEFT")
    Line("TOPRIGHT", "BOTTOMRIGHT")
end

-- Every model in the window (each is set to the player again when the window opens).
local models = {}
local function NewModel(parent)
    local dressed = CreateFrame("DressUpModel", nil, parent)
    models[#models + 1] = dressed
    return dressed
end

-- Our own tooltip (a private GameTooltip), so a UI replacement's tooltip skin isn't on it.
local tip = CreateFrame("GameTooltip", "EmberforgeTransmogTooltip", UIParent, "GameTooltipTemplate")

-- The window ----------------------------------------------------------------------------------------------------------
local frame = CreateFrame("Frame", "EmberforgeTransmogFrame", UIParent)
frame:SetWidth(WIDTH)
frame:SetHeight(HEIGHT)
frame:SetPoint("CENTER", 0, 20)
frame:SetFrameStrata("HIGH")
frame:SetToplevel(true)
frame:EnableMouse(true)
frame:SetMovable(true)
frame:SetClampedToScreen(true)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeTransmogFrame")

local back = frame:CreateTexture(nil, "BACKGROUND")
back:SetTexture(ART .. "Frame")
back:SetAllPoints()
back:SetTexCoord(0, WIDTH / 1024, 0, HEIGHT / 1024)

local titleBar = CreateFrame("Frame", nil, frame)
Place(titleBar, frame, { 0, 0, WIDTH, 16 })
titleBar:EnableMouse(true)
titleBar:RegisterForDrag("LeftButton")
titleBar:SetScript("OnDragStart", function() frame:StartMoving() end)
titleBar:SetScript("OnDragStop", function() frame:StopMovingOrSizing() end)
local title = Text(titleBar, FONT_TITLE)
title:SetPoint("TOP", frame, "TOP", 0, -2)
title:SetText("Transmogrify")

local top = CreateFrame("Frame", nil, frame)                 -- over everything: the portrait, the close button
top:SetAllPoints()
top:SetFrameLevel(frame:GetFrameLevel() + 20)
local px, py, psize = unpack(L.portrait)
local portrait = top:CreateTexture(nil, "ARTWORK")
Place(portrait, top, { px + 6, py + 6, psize - 12 })
if SetPortraitToTexture then
    SetPortraitToTexture(portrait, "Interface\\Icons\\INV_Misc_Gem_Amethyst_02")
else
    portrait:SetTexture("Interface\\Icons\\INV_Misc_Gem_Amethyst_02")
end
Art(top, "PortraitRing", "OVERLAY", L.portrait)
local close = ArtButton(top, L.close, "Close", "CloseDown")
close:SetHighlightTexture(ART .. "Close", "ADD")
close:SetScript("OnClick", function() frame:Hide() end)

local Refresh                                                -- everything below redraws through it

-- Menus and dialogs ---------------------------------------------------------------------------------------------------
local catcher = CreateFrame("Button", nil, UIParent)         -- a click anywhere else closes the open menu
catcher:SetAllPoints(UIParent)
catcher:SetFrameStrata("FULLSCREEN")
catcher:Hide()
local menu = CreateFrame("Frame", nil, UIParent)
menu:SetFrameStrata("FULLSCREEN_DIALOG")
menu:SetWidth(150)
menu:Hide()
Plate(menu)
menu.lines = {}
catcher:SetScript("OnClick", function() menu:Hide() end)
menu:SetScript("OnHide", function() catcher:Hide() end)

-- items: { text, checked (nil: no box), func, keepOpen }
local function Menu(anchor, items)
    for index, item in ipairs(items) do
        local line = menu.lines[index]
        if not line then
            line = CreateFrame("Button", nil, menu)
            line:SetHeight(16)
            line:SetPoint("TOPLEFT", 6, -6 - (index - 1) * 16)
            line:SetPoint("RIGHT", -6, 0)
            line:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
            line.check = line:CreateTexture(nil, "ARTWORK")
            line.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
            line.check:SetWidth(14)
            line.check:SetHeight(14)
            line.check:SetPoint("LEFT", 0, 0)
            line.text = Text(line, FONT_WHITE)
            line.text:SetPoint("LEFT", 16, 0)
            menu.lines[index] = line
        end
        line.text:SetText(item.text)
        if item.checked then line.check:Show() else line.check:Hide() end
        line:SetScript("OnClick", function()
            Sound("igMainMenuOptionCheckBoxOn")
            if not item.keepOpen then
                menu:Hide()
            end
            item.func()
        end)
        line:Show()
    end
    for index = #items + 1, #menu.lines do
        menu.lines[index]:Hide()
    end
    menu:SetHeight(12 + #items * 16)
    menu:ClearAllPoints()
    menu:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -2)
    catcher:Show()
    menu:Show()
end

-- The name box (new outfit, rename) and the yes/no question (delete).
local dialog = CreateFrame("Frame", nil, frame)
dialog:SetFrameStrata("DIALOG")
dialog:SetWidth(280)
dialog:SetHeight(104)
dialog:SetPoint("CENTER", frame, "CENTER", 0, 40)
dialog:EnableMouse(true)
dialog:Hide()
Plate(dialog)
local dialogText = Text(dialog, FONT_GOLD)
dialogText:SetPoint("TOP", 0, -14)
dialogText:SetWidth(250)
local nameBox = CreateFrame("EditBox", nil, dialog)
nameBox:SetWidth(220)
nameBox:SetHeight(22)
nameBox:SetPoint("TOP", 0, -38)
nameBox:SetFontObject(FONT_WHITE)
nameBox:SetAutoFocus(false)
nameBox:SetMaxLetters(T.NAME_MAX)
nameBox:SetTextInsets(8, 8, 0, 0)
local nameBack = nameBox:CreateTexture(nil, "BACKGROUND")
nameBack:SetTexture(ART .. "Box")
nameBack:SetAllPoints()
local dialogOk = ArtButton(dialog, { 46, 72, 90, 20 }, "ButtonDark", "ButtonDarkLit", nil, "Okay")
local dialogCancel = ArtButton(dialog, { 144, 72, 90, 20 }, "ButtonDark", "ButtonDarkLit", nil, "Cancel")
local dialogAction
local function DialogDone(accept)
    local action, value = dialogAction, nameBox:GetText()
    dialog:Hide()
    if accept and action then
        action(value)
    end
end
dialogOk:SetScript("OnClick", function() DialogDone(true) end)
dialogCancel:SetScript("OnClick", function() DialogDone(false) end)
nameBox:SetScript("OnEnterPressed", function() DialogDone(true) end)
nameBox:SetScript("OnEscapePressed", function() DialogDone(false) end)
dialog:SetScript("OnHide", function()
    dialogAction = nil
    nameBox:ClearFocus()
end)

local function Ask(question, withName, name, action)
    dialogText:SetText(question)
    dialogAction = action
    if withName then
        nameBox:SetText(name or "")
        nameBox:Show()
        nameBox:SetFocus()
        nameBox:HighlightText()
    else
        nameBox:Hide()
    end
    dialog:Show()
end

local function SaveAsNew()
    if #state.outfits >= state.cfg.outfits then
        return Complain("You have no outfit slot left.")
    end
    Ask("Name your new outfit:", true, "", function(name)
        name = T.CleanName(name)
        if name ~= "" then
            Send(T.EncodeSave(T.NEW_OUTFIT, T.CurrentLook(state), name))
        end
    end)
end

local function OutfitMenu(anchor, outfit)
    Menu(anchor, {
        { text = "Load", func = function()
            ui.outfit = outfit.id
            T.LoadOutfit(state, outfit)
            Refresh()
        end },
        { text = "Save current look here", func = function()
            Send(T.EncodeSave(outfit.id, T.CurrentLook(state), outfit.name))
        end },
        { text = "Rename", func = function()
            Ask("Rename " .. outfit.name .. ":", true, outfit.name, function(name)
                name = T.CleanName(name)
                if name ~= "" then
                    Send("ORENAME," .. outfit.id .. "," .. name)
                end
            end)
        end },
        { text = "Delete", func = function()
            Ask("Delete the outfit " .. outfit.name .. "?", false, nil, function()
                if ui.outfit == outfit.id then
                    ui.outfit = nil
                end
                Send("ODEL," .. outfit.id)
            end)
        end },
    })
end

-- Left: outfits -------------------------------------------------------------------------------------------------------
local equipped = CreateFrame("Button", nil, frame)
Place(equipped, frame, L.equipped)
equipped:SetHighlightTexture(ART .. "RowHilite")
local equippedIcon = equipped:CreateTexture(nil, "ARTWORK")
Place(equippedIcon, equipped, { 3, 4, 24 })
equippedIcon:SetTexture("Interface\\Icons\\INV_Chest_Chain_15")
Art(equipped, "IconFrame", "OVERLAY", { 1, 2, 28 })
local equippedText = Text(equipped, FONT_GOLD)
equippedText:SetPoint("LEFT", 36, 0)
equippedText:SetText("Show currently equipped gear")
equipped:SetScript("OnClick", function()
    Sound("igMainMenuOptionCheckBoxOn")
    ui.outfit = nil
    T.RevertAll(state)
    Refresh()
end)

local rowX, rowY, rowIcon, rowStep = unpack(L.rows)
local outfitRows = {}
for index = 1, OUTFIT_ROWS do
    local row = CreateFrame("Button", nil, frame)
    Place(row, frame, { rowX, rowY + (index - 1) * rowStep, L.rowBody[1] + L.rowBody[3], rowIcon + 2 })
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row.icon = row:CreateTexture(nil, "ARTWORK")
    Place(row.icon, row, { 1, 1, rowIcon - 2 })
    row.frame = Art(row, "IconFrame", "OVERLAY", { -1, -1, rowIcon + 2 })
    row.body = Art(row, "Row", "BACKGROUND", L.rowBody)
    row.hilite = Art(row, "RowHilite", "HIGHLIGHT", L.rowBody)
    row.name = Text(row, FONT_GOLD)
    row.name:SetPoint("LEFT", row.body, "LEFT", 10, 0)
    row.name:SetWidth(L.rowBody[3] - 16)
    row.name:SetJustifyH("LEFT")
    row.sub = Text(row, FONT_GREY)
    row.sub:SetPoint("TOPLEFT", row.body, "LEFT", 10, -1)
    row:SetScript("OnClick", function(self, button)
        if not self.outfit then
            return
        end
        if button == "RightButton" then
            return OutfitMenu(self, self.outfit)
        end
        Sound("igMainMenuOptionCheckBoxOn")
        ui.outfit = self.outfit.id
        T.RevertAll(state)
        T.LoadOutfit(state, self.outfit)
        Refresh()
    end)
    outfitRows[index] = row
end

local noOutfits = Text(frame, FONT_GREY)                    -- the list while it is empty
noOutfits:SetPoint("TOPLEFT", frame, "TOPLEFT", rowX + 4, -(rowY + 8))
noOutfits:SetWidth(L.rowBody[1] + L.rowBody[3] - 8)
noOutfits:SetJustifyH("LEFT")
noOutfits:SetText("No outfits yet.\n\nPick the looks you like, then New Outfit saves them under a name. "
    .. "Outfits are free.")

local scrollX, scrollY, scrollW, scrollH = unpack(L.scroll)
local scroll = CreateFrame("Frame", nil, frame)
Place(scroll, frame, L.scroll)
local track = Art(scroll, "ScrollTrack", "BACKGROUND")
track:SetPoint("TOPLEFT", 0, -12)
track:SetPoint("BOTTOMRIGHT", 0, 12)
local thumb = Art(scroll, "ScrollThumb", "ARTWORK")
thumb:SetWidth(scrollW)
local scrollUp = ArtButton(scroll, { 0, 0, scrollW, 12 }, "ScrollUp")
local scrollDown = ArtButton(scroll, { 0, scrollH - 12, scrollW, 12 }, "ScrollDown")
local function ScrollOutfits(step)
    local most = math.max(0, #state.outfits - OUTFIT_ROWS)
    ui.outfitScroll = math.max(0, math.min(most, ui.outfitScroll + step))
    Refresh()
end
scrollUp:SetScript("OnClick", function() ScrollOutfits(-1) end)
scrollDown:SetScript("OnClick", function() ScrollOutfits(1) end)

local newOutfit = ArtButton(frame, L.newOutfit, "ButtonDark", "ButtonDarkLit", nil, nil)
local plus = Art(newOutfit, "Plus", "OVERLAY")
plus:SetWidth(13)
plus:SetHeight(13)
plus:SetPoint("LEFT", 10, 0)
local newText = Text(newOutfit, FONT_GREEN)
newText:SetPoint("LEFT", 28, 0)
newText:SetText("New Outfit")
local newCount = Text(newOutfit, FONT_GREY)
newCount:SetPoint("RIGHT", -10, 0)
newOutfit:SetScript("OnClick", SaveAsNew)

local save = ArtButton(frame, L.save, "ButtonRed", "ButtonRedLit", "ButtonRedOff", "Save Outfit", FONT_GOLD_SMALL)
save:SetScript("OnClick", function()
    local outfit = ui.outfit and T.Outfit(state, ui.outfit)
    if outfit then
        Send(T.EncodeSave(outfit.id, T.CurrentLook(state), outfit.name))
    else
        SaveAsNew()
    end
end)
local money = Art(frame, "Box", "ARTWORK", L.money)
local moneyText = Text(frame, FONT_WHITE_SMALL)
moneyText:SetPoint("RIGHT", money, "RIGHT", -4, 0)

-- Middle: the character -----------------------------------------------------------------------------------------------
local model = NewModel(frame)
Place(model, frame, L.model)
model:EnableMouse(true)
model:EnableMouseWheel(true)
local function PlaceModel()
    model:SetFacing(ui.facing)
    model:SetPosition(ui.zoom, 0, -ui.zoom * 0.25)
end

model:SetScript("OnMouseDown", function(self, button)
    if button == "LeftButton" then
        self.dragX = GetCursorPosition()
    end
end)
model:SetScript("OnMouseUp", function(self) self.dragX = nil end)
model:SetScript("OnHide", function(self) self.dragX = nil end)
model:SetScript("OnUpdate", function(self)
    if self.dragX then
        local x = GetCursorPosition()
        ui.facing = ui.facing + (x - self.dragX) * 0.012
        self.dragX = x
        PlaceModel()
    end
end)
model:SetScript("OnMouseWheel", function(_, delta)
    ui.zoom = math.max(0, math.min(ZOOM_MAX, ui.zoom + delta * 0.3))
    PlaceModel()
end)

-- Dressing a model. The client loads a unit's model a few frames after SetUnit, and what is done to it before
-- (Undress, TryOn, SetPosition, SetFacing) is lost; an item it hasn't cached yet tries on as nothing. So a model is
-- set to the player once per opening, the items asked for (a hidden tooltip queries the server), and the whole
-- dressing done again a few times over the next seconds (RETRY), until the model and the items are surely in.
local RETRY = { 0.05, 0.15, 0.35, 0.7, 1.2, 2, 3.5 }
local scan = CreateFrame("GameTooltip", "EmberforgeTransmogScan", UIParent, "GameTooltipTemplate")
local asked = {}                                         -- items queried this session
local dressing = {}                                      -- model -> its job, while retries are left
local dresser = CreateFrame("Frame")
dresser:Hide()

local function Query(entry)
    if entry > T.HIDDEN and not asked[entry] and not GetItemInfo(entry) then
        asked[entry] = true
        scan:SetOwner(UIParent, "ANCHOR_NONE")
        scan:SetHyperlink("item:" .. entry)
        scan:Hide()
    end
end

local function DressNow(dressed, job)
    if not dressed.unitSet then
        dressed:SetUnit("player")
        dressed.unitSet = true
    end
    dressed:Undress()
    for _, entry in ipairs(job.items) do
        dressed:TryOn("item:" .. entry)
    end
    job.place(dressed)
end

-- items: the entries to wear (nothing else); place(model): its camera. Unchanged jobs aren't restarted.
local function DressModel(dressed, items, place, key)
    key = key .. ":" .. table.concat(items, ",")
    if dressed.dressKey == key and dressed.unitSet then
        place(dressed)
        return
    end
    dressed.dressKey = key
    for _, entry in ipairs(items) do
        Query(entry)
    end
    local job = { items = items, place = place, elapsed = 0, step = 1 }
    DressNow(dressed, job)
    dressing[dressed] = job
    dresser:Show()
end

dresser:SetScript("OnUpdate", function(self, elapsed)
    local busy = false
    for dressed, job in pairs(dressing) do
        job.elapsed = job.elapsed + elapsed
        if job.elapsed >= RETRY[job.step] then
            if dressed:IsVisible() then
                DressNow(dressed, job)
            end
            job.step = job.step + 1
        end
        if job.step > #RETRY then
            dressing[dressed] = nil
        else
            busy = true
        end
    end
    if not busy then
        self:Hide()
    end
end)

-- A look ({ [slot] = entry }) as a list of items to wear (hidden slots left off).
local function LookItems(look)
    local list = {}
    for _, info in ipairs(T.SLOTS) do
        local value = look[info.slot]
        if value and value > T.HIDDEN then
            list[#list + 1] = value
        end
    end
    return list
end

local function FullBody(dressed)
    dressed:SetPosition(0, 0, 0)
    dressed:SetFacing(0)
end

local function Dress(dressed, look)
    DressModel(dressed, LookItems(look), FullBody, "body")
end

-- What the character shows: every worn item in its look (pending over applied), hidden slots left off.
local function ShownLook(outfit)
    local look = {}
    for _, info in ipairs(T.SLOTS) do
        local slotState = state.slots[info.slot]
        if slotState and slotState.item ~= 0 then
            local value = T.Effective(state, info.slot)
            if outfit then
                value = outfit.look[info.slot] or value
            end
            look[info.slot] = value == 0 and slotState.item or value
        end
    end
    return look
end

local function ToolTip(button, text)
    button:SetScript("OnEnter", function(self)
        tip:SetOwner(self, "ANCHOR_RIGHT")
        tip:AddLine(text, 1, 1, 1)
        tip:Show()
    end)
    button:SetScript("OnLeave", function() tip:Hide() end)
end

local function ToolButton(x, y, size, glyph, text, onClick)
    local button = ArtButton(frame, { x, y, size }, "Tool", "ToolLit")
    local icon = Art(button, glyph, "OVERLAY")
    icon:SetPoint("TOPLEFT", 2, -2)
    icon:SetPoint("BOTTOMRIGHT", -2, 2)
    ToolTip(button, text)
    button:SetScript("OnClick", function()
        Sound("igMainMenuOptionCheckBoxOn")
        onClick()
    end)
    return button
end

local toolX, toolY, toolSize, toolStep = unpack(L.tools)
for index, tool in ipairs({
    { "GlyphZoomIn", "Zoom in", function() ui.zoom = math.min(ZOOM_MAX, ui.zoom + 0.4) end },
    { "GlyphZoomOut", "Zoom out", function() ui.zoom = math.max(0, ui.zoom - 0.4) end },
    { "GlyphTurnLeft", "Turn left", function() ui.facing = ui.facing - math.pi / 4 end },
    { "GlyphTurnRight", "Turn right", function() ui.facing = ui.facing + math.pi / 4 end },
    { "GlyphReset", "Reset the view", function() ui.zoom, ui.facing = 0, 0 end },
}) do
    ToolButton(toolX + (index - 1) * toolStep, toolY, toolSize, tool[1], tool[2], function()
        tool[3]()
        PlaceModel()
    end)
end
local tool2X, tool2Y, tool2Size, tool2Step = unpack(L.tools2)
ToolButton(tool2X, tool2Y, tool2Size, "GlyphClear", "Show every slot's own look", function()
    for _, info in ipairs(T.SLOTS) do
        T.SetPending(state, info.slot, 0)
    end
    Refresh()
end)
ToolButton(tool2X + tool2Step, tool2Y, tool2Size, "GlyphReset", "Undo every change not applied yet", function()
    T.RevertAll(state)
    Refresh()
end)

-- The slot buttons.
local slotButtons = {}
local function SlotTooltip(button)
    local info, slotState = button.info, state.slots[button.info.slot]
    tip:SetOwner(button, "ANCHOR_RIGHT")
    tip:AddLine(info.label, 1, 1, 1)
    if not slotState or slotState.item == 0 then
        tip:AddLine("Nothing worn here.", 0.5, 0.5, 0.5)
    else
        local function Name(value)
            if value == T.HIDDEN then
                return "Hidden"
            end
            return GetItemInfo(value == 0 and slotState.item or value) or "?"
        end
        tip:AddLine(Name(T.Applied(state, info.slot)), GOLD[1], GOLD[2], GOLD[3])
        if T.IsPending(state, info.slot) then
            tip:AddLine("Changing to: " .. Name(state.pending[info.slot]), 0.25, 1, 0.25)
            tip:AddLine("Right-click to undo.", 0.5, 0.5, 0.5)
        end
    end
    tip:Show()
end

local function SelectSlot(slot)
    Sound("igMainMenuOptionCheckBoxOn")
    ui.slot, ui.page = slot, 1
    ui.tab = "Items"
    Refresh()
end

local function SlotButton(info, x, y, size)
    local button = CreateFrame("Button", nil, frame)
    button:SetFrameLevel(frame:GetFrameLevel() + 5)
    Place(button, frame, { x, y, size })
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button.info = info
    button.icon = button:CreateTexture(nil, "ARTWORK")
    button.icon:SetPoint("TOPLEFT", 1, -1)
    button.icon:SetPoint("BOTTOMRIGHT", -1, 1)
    button.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)      -- the icon's own border trimmed
    button.frame = Art(button, "Slot", "OVERLAY")
    button.frame:SetPoint("TOPLEFT", -4, 4)
    button.frame:SetPoint("BOTTOMRIGHT", 4, -4)
    button.picked = Art(button, "SlotPicked", "OVERLAY")
    button.picked:SetPoint("TOPLEFT", -8, 8)
    button.picked:SetPoint("BOTTOMRIGHT", 8, -8)
    button:SetHighlightTexture(ART .. "SlotHilite", "ADD")
    local over = CreateFrame("Frame", nil, button)
    over:SetAllPoints()
    over:SetFrameLevel(button:GetFrameLevel() + 2)
    button.check = Art(over, "Check", "OVERLAY", { size - 12, -8, 20 })
    button.hidden = Art(over, "Hidden", "OVERLAY", { size - 14, size - 12, 18 })
    button.undo = ArtButton(over, { -9, -9, 16 }, "Undo")
    button.undo:SetScript("OnClick", function()
        Sound("igMainMenuOptionCheckBoxOff")
        T.Revert(state, info.slot)
        Refresh()
    end)
    button:SetScript("OnClick", function(_, mouse)
        if mouse == "RightButton" then
            T.Revert(state, info.slot)
            return Refresh()
        end
        SelectSlot(info.slot)
    end)
    button:SetScript("OnEnter", SlotTooltip)
    button:SetScript("OnLeave", function() tip:Hide() end)
    slotButtons[#slotButtons + 1] = button
    return button
end

do
    local left, right, bottom = 0, 0, 0
    for _, info in ipairs(T.SLOTS) do
        if info.side == "left" then
            local x, y, size, step = unpack(L.slotsLeft)
            SlotButton(info, x, y + left * step, size)
            left = left + 1
        elseif info.side == "right" then
            local x, y, size, step = unpack(L.slotsRight)
            SlotButton(info, x, y + right * step, size)
            right = right + 1
        else
            local x, y, size, step = unpack(L.weapons)
            SlotButton(info, x + bottom * step, y, size)
            bottom = bottom + 1
        end
    end
end

local apply = ArtButton(frame, L.apply, "ButtonRed", "ButtonRedLit", "ButtonRedOff", "Apply")
apply:SetScript("OnClick", function()
    local message = T.EncodeApply(state)
    if message then
        Send(message)
    end
end)
local applyCost = Text(frame, FONT_WHITE)
applyCost:SetPoint("RIGHT", apply, "LEFT", -8, 0)

-- Right: the tabs -----------------------------------------------------------------------------------------------------
local tabButtons = {}
do
    local x, y, height, gap = unpack(L.tabs)
    for _, tab in ipairs({ { "Items", 52 }, { "Sets", 54 }, { "Custom Sets", 70 } }) do
        local button = CreateFrame("Button", nil, frame)
        Place(button, frame, { x, y, tab[2], height })
        button.back = button:CreateTexture(nil, "BACKGROUND")
        button.back:SetAllPoints()
        button.text = Text(button, FONT_GOLD_SMALL)
        button.text:SetPoint("CENTER", 0, 0)
        button.text:SetText(tab[1])
        button.name = tab[1]
        button:SetScript("OnClick", function(self)
            Sound("igCharacterInfoTab")
            ui.tab, ui.cardPage = self.name, 1
            Refresh()
        end)
        tabButtons[#tabButtons + 1] = button
        x = x + tab[2] + gap
    end
end

local search = CreateFrame("EditBox", nil, frame)
Place(search, frame, L.search)
search:SetAutoFocus(false)
search:SetFontObject(FONT_WHITE)
search:SetTextInsets(20, 6, 0, 0)
local searchBack = search:CreateTexture(nil, "BACKGROUND")
searchBack:SetTexture(ART .. "Box")
searchBack:SetAllPoints()
local glass = Art(search, "Magnifier", "ARTWORK")
glass:SetWidth(12)
glass:SetHeight(12)
glass:SetPoint("LEFT", 5, 0)
local searchHint = Text(search, FONT_GREY)
searchHint:SetPoint("LEFT", 20, 0)
searchHint:SetText("Search")
search:SetScript("OnTextChanged", function(self)
    ui.search = (self:GetText() or ""):lower()
    ui.page, ui.cardPage = 1, 1
    Refresh()
end)
search:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
search:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
search:SetScript("OnEditFocusGained", function() searchHint:Hide() end)
search:SetScript("OnEditFocusLost", function(self)
    if self:GetText() == "" then
        searchHint:Show()
    end
end)

-- Items: the looks for the slot picked.
local items = CreateFrame("Frame", nil, frame)
items:SetAllPoints()
local sources = ArtButton(items, L.sources, "ButtonDark", "ButtonDarkLit")
local sourcesText = Text(sources, FONT_GOLD_SMALL)
sourcesText:SetPoint("CENTER", -5, 0)
sourcesText:SetText("Sources")
local sourcesArrow = Art(sources, "Arrow", "OVERLAY")
sourcesArrow:SetWidth(10)
sourcesArrow:SetHeight(10)
sourcesArrow:SetPoint("RIGHT", -4, 0)
sources:SetScript("OnClick", function(self)
    local f = ui.filter
    local function Toggle(key, text)
        return { text = text, checked = f[key], keepOpen = true, func = function()
            f[key] = not f[key]
            ui.page = 1
            Refresh()
            Menu(self, self.items())
        end }
    end
    self.items = function()
        return { Toggle("collected", "Collected"), Toggle("missing", "Not Collected"), Toggle("Q", "Quest"),
            Toggle("V", "Vendor"), Toggle("D", "Drop"), Toggle("W", "World Drop") }
    end
    Menu(self, self.items())
end)

local header = Text(frame, FONT_HEADER)                      -- the slot's name, or the tab's
Place(header, frame, L.header)
header:SetJustifyH("LEFT")
Art(frame, "HeaderLine", "ARTWORK", L.headerLine)

local weaponType = CreateFrame("Button", nil, items)
Place(weaponType, items, L.weaponType)
local weaponBack = weaponType:CreateTexture(nil, "BACKGROUND")
weaponBack:SetTexture(ART .. "ButtonDark")
weaponBack:SetAllPoints()
weaponType:SetHighlightTexture(ART .. "ButtonDarkLit")
local weaponText = Text(weaponType, FONT_GOLD_SMALL)
weaponText:SetPoint("LEFT", 8, 0)
local weaponArrow = Art(weaponType, "Arrow", "OVERLAY")
weaponArrow:SetWidth(10)
weaponArrow:SetHeight(10)
weaponArrow:SetPoint("RIGHT", -5, 0)

local function SectionLabel(key)
    for _, section in ipairs(API.Data().slots or {}) do
        if section[1] == key then
            return section[2]
        end
    end
    return key
end

-- The catalog section the slot shows: armor its own, a weapon slot the type picked (at first, the worn item's).
local function Section(slot)
    local info = T.BY_SLOT[slot]
    if info.key then
        return info.key
    end
    if ui.weapon[slot] then
        return ui.weapon[slot]
    end
    local slotState = state.slots[slot]
    local worn = slotState and T.SectionOf(slotState.class, slotState.subclass, slotState.inv)
    local section = T.Sections(slot)[1]
    for _, key in ipairs(T.Sections(slot)) do
        if key == worn then
            section = key
        end
    end
    if slotState then
        ui.weapon[slot] = section                            -- kept until the window closes
    end
    return section
end

weaponType:SetScript("OnClick", function(self)
    local list = {}
    for _, key in ipairs(T.Sections(ui.slot)) do
        list[#list + 1] = { text = SectionLabel(key), checked = Section(ui.slot) == key, func = function()
            ui.weapon[ui.slot], ui.page = key, 1
            Refresh()
        end }
    end
    Menu(self, list)
end)

local function Chip(index, icon, label, onClick, text)
    local x, y, w, h, step = unpack(L.chips)
    local chip = ArtButton(items, { x + (index - 1) * step, y, w, h }, "Chip", "ChipLit")
    -- the round icon on a frame of its own: on the button itself the button's texture (same layer) could hide it
    local over = CreateFrame("Frame", nil, chip)
    over:SetAllPoints()
    over:SetFrameLevel(chip:GetFrameLevel() + 2)
    local picture = over:CreateTexture(nil, "ARTWORK")
    picture:SetWidth(h + 2)
    picture:SetHeight(h + 2)
    picture:SetPoint("LEFT", -3, 0)
    function chip:SetIcon(path)
        if path == self.iconPath then
            return
        end
        self.iconPath = path
        if SetPortraitToTexture then
            SetPortraitToTexture(picture, path)
        else
            picture:SetTexture(path)
        end
    end
    chip:SetIcon(icon)
    local ring = Art(over, "ChipRing", "OVERLAY")
    ring:SetWidth(h + 6)
    ring:SetHeight(h + 6)
    ring:SetPoint("CENTER", picture, "CENTER")
    local caption = Text(over, FONT_GOLD_SMALL)
    caption:SetPoint("LEFT", h + 6, 0)
    caption:SetText(label)
    ToolTip(chip, text)
    chip:SetScript("OnClick", function()
        Sound("igMainMenuOptionCheckBoxOn")
        onClick()
        Refresh()
    end)
    return chip
end
Chip(1, "Interface\\Icons\\INV_Misc_QuestionMark", "Unassigned", function() T.Revert(state, ui.slot) end,
    "Undo this slot's change: it shows what it wears now.")
local equippedChip = Chip(2, "Interface\\Icons\\INV_Chest_Chain_15", "Show Equipped Gear",
    function() T.SetPending(state, ui.slot, 0) end,
    "This slot shows its item's own look (removes its transmog).")

-- Tab cycles a look's items in its tooltip (an override binding while the mouse is over a cell).
local cycler = CreateFrame("Button", "EmberforgeTransmogCycle", UIParent)
local hovered
local cells = {}

local function ShowCellTooltip(cell)
    tip:SetOwner(cell, "ANCHOR_RIGHT")
    if cell.hidden then
        tip:AddLine("Hidden", 1, 1, 1)
        tip:AddLine("The slot shows nothing.", 0.5, 0.5, 0.5)
    else
        ui.picks[cell.look] = API.FillLookTooltip(tip, cell.look, ui.picks[cell.look], cell.collected)
    end
    tip:Show()
end

-- The item a cell wears on its model and would put on the slot: the one cycled to, if the account has it.
local function CellItem(look)
    local list = API.LookItems(look)
    local picked = list[ui.picks[look] or 1]
    local collected = Collected()
    return T.PickItem(look, collected, picked and picked.item), picked and picked.item or look[4]
end

cycler:SetScript("OnClick", function()
    if hovered and hovered.look then
        ui.picks[hovered.look] = (ui.picks[hovered.look] or 1) + 1
        if ui.picks[hovered.look] > #API.LookItems(hovered.look) then
            ui.picks[hovered.look] = 1
        end
        local _, shown = CellItem(hovered.look)
        local x, y, z, facing = API.Camera(Section(ui.slot))
        DressModel(hovered.model, { shown }, function(dressed)
            dressed:SetFacing(facing)
            dressed:SetPosition(x, y, z)
        end, Section(ui.slot))
        ShowCellTooltip(hovered)
    end
end)

local function CellClick(cell)
    if cell.hidden then
        Sound("igMainMenuOptionCheckBoxOn")
        T.SetPending(state, ui.slot, T.HIDDEN)
        return Refresh()
    end
    if not cell.collected then
        return Complain("You haven't collected this appearance.")
    end
    local slotState = state.slots[ui.slot]
    if not slotState or slotState.item == 0 then
        return Complain("You wear nothing in this slot.")
    end
    Sound("igMainMenuOptionCheckBoxOn")
    local entry = CellItem(cell.look)
    if API.LookOf(slotState.item) == cell.look then
        entry = 0                                            -- the item's own look
    end
    T.SetPending(state, ui.slot, entry)
    Refresh()
end

do
    local cx, cy, cw, ch, xs, ys = unpack(L.cells)
    for index = 1, COLUMNS * ROWS do
        local cell = CreateFrame("Button", nil, items)
        local column, row = (index - 1) % COLUMNS, math.floor((index - 1) / COLUMNS)
        Place(cell, items, { cx + column * xs, cy + row * ys, cw, ch })
        cell.back = Art(cell, "Cell", "BACKGROUND")
        cell.back:SetAllPoints()
        cell.missing = Art(cell, "CellMissing", "BACKGROUND")
        cell.missing:SetAllPoints()
        cell.model = NewModel(cell)
        cell.model:SetPoint("TOPLEFT", 3, -3)
        cell.model:SetPoint("BOTTOMRIGHT", -3, 3)
        cell.model:EnableMouse(false)
        local over = CreateFrame("Frame", nil, cell)
        over:SetAllPoints()
        over:SetFrameLevel(cell.model:GetFrameLevel() + 2)
        cell.tint = over:CreateTexture(nil, "ARTWORK")
        cell.tint:SetPoint("TOPLEFT", 3, -3)
        cell.tint:SetPoint("BOTTOMRIGHT", -3, 3)
        cell.tint:SetTexture(0.02, 0.03, 0.06, 0.6)
        cell.bigEye = Art(over, "Hidden", "OVERLAY")
        cell.bigEye:SetWidth(30)
        cell.bigEye:SetHeight(30)
        cell.bigEye:SetPoint("CENTER")
        cell.glow = Art(over, "CellPicked", "OVERLAY")
        cell.glow:SetPoint("TOPLEFT", -4, 4)
        cell.glow:SetPoint("BOTTOMRIGHT", 4, -4)
        cell.eye = Art(over, "Eye", "OVERLAY", { cw - 18, 3, 15 })
        cell.hilite = Art(over, "CellHilite", "HIGHLIGHT")
        cell.hilite:SetAllPoints()
        cell:SetScript("OnClick", CellClick)
        cell:SetScript("OnEnter", function(self)
            hovered = self
            if SetOverrideBindingClick and not InCombatLockdown() then
                SetOverrideBindingClick(cycler, true, "TAB", "EmberforgeTransmogCycle")
            end
            ShowCellTooltip(self)
        end)
        cell:SetScript("OnLeave", function()
            hovered = nil
            if ClearOverrideBindings and not InCombatLockdown() then
                ClearOverrideBindings(cycler)
            end
            tip:Hide()
        end)
        cells[index] = cell
    end
end

local empty = Text(frame, FONT_GREY)
empty:SetPoint("CENTER", frame, "TOPLEFT", L.panel[1] + L.panel[3] / 2, -(L.panel[2] + L.panel[4] / 2))
empty:SetWidth(L.panel[3] - 40)

local pageX, pageY, pageSize, pageStep = unpack(L.page)
local pageText = Text(frame, FONT_WHITE)
pageText:SetPoint("CENTER", frame, "TOPLEFT", pageX, -(pageY + pageSize / 2))
local pagePrev = ArtButton(frame, { pageX + 50, pageY, pageSize }, "PagePrev", nil, "PagePrevOff")
local pageNext = ArtButton(frame, { pageX + 50 + pageStep, pageY, pageSize }, "PageNext", nil, "PageNextOff")
local function TurnPage(step)
    Sound("igAbiliityPageTurn")
    if ui.tab == "Items" then
        ui.page = ui.page + step
    else
        ui.cardPage = ui.cardPage + step
    end
    Refresh()
end
pagePrev:SetScript("OnClick", function() TurnPage(-1) end)
pageNext:SetScript("OnClick", function() TurnPage(1) end)
-- The wheel: over the outfits it scrolls them, over the right panel it turns pages (the model zooms on its own).
frame:EnableMouseWheel(true)
frame:SetScript("OnMouseWheel", function(_, delta)
    local x = GetCursorPosition() / frame:GetEffectiveScale() - frame:GetLeft()
    if x < L.column[1] + L.column[3] then
        ScrollOutfits(-delta)
    elseif x >= L.panel[1] then
        TurnPage(-delta)
    end
end)

-- Sets and Custom Sets: model cards.
local cards = CreateFrame("Frame", nil, frame)
cards:SetAllPoints()
local cardButtons = {}
do
    local cx, cy, cw, ch, xs, ys = unpack(L.cards)
    for index = 1, CARD_COLUMNS * CARD_ROWS do
        local card = CreateFrame("Button", nil, cards)
        local column, row = (index - 1) % CARD_COLUMNS, math.floor((index - 1) / CARD_COLUMNS)
        Place(card, cards, { cx + column * xs, cy + row * ys, cw, ch })
        card:RegisterForClicks("LeftButtonUp", "RightButtonUp")
        card.back = Art(card, "Cell", "BACKGROUND")
        card.back:SetAllPoints()
        card.model = NewModel(card)
        card.model:SetPoint("TOPLEFT", 3, -3)
        card.model:SetPoint("BOTTOMRIGHT", -3, 40)
        card.model:EnableMouse(false)
        local over = CreateFrame("Frame", nil, card)
        over:SetAllPoints()
        over:SetFrameLevel(card.model:GetFrameLevel() + 2)
        card.glow = Art(over, "CellPicked", "OVERLAY")
        card.glow:SetPoint("TOPLEFT", -4, 4)
        card.glow:SetPoint("BOTTOMRIGHT", 4, -4)
        card.hilite = Art(over, "CellHilite", "HIGHLIGHT")
        card.hilite:SetAllPoints()
        card.name = Text(over, FONT_GOLD_SMALL)
        card.name:SetPoint("BOTTOM", 0, 20)
        card.name:SetWidth(cw - 8)
        card.name:SetHeight(24)
        card.bar = Art(over, "Bar", "ARTWORK", { 10, ch - 16, cw - 20, 9 })
        card.fill = Art(over, "BarFill", "OVERLAY", { 11, ch - 15, 1, 7 })
        card.count = Text(over, FONT_GREY)
        card.count:SetPoint("CENTER", card.bar, "CENTER", 0, 0)
        card:SetScript("OnClick", function(self, mouse)
            if self.outfit then
                if mouse == "RightButton" then
                    return OutfitMenu(self, self.outfit)
                end
                Sound("igMainMenuOptionCheckBoxOn")
                ui.outfit = self.outfit.id
                T.RevertAll(state)
                T.LoadOutfit(state, self.outfit)
            elseif self.pieces then
                if T.ApplySet(state, self.pieces) == 0 then
                    return Complain("You have none of this set's pieces for what you wear.")
                end
                Sound("igMainMenuOptionCheckBoxOn")
            end
            Refresh()
        end)
        card:SetScript("OnEnter", function(self)
            tip:SetOwner(self, "ANCHOR_RIGHT")
            if self.outfit then
                tip:AddLine(self.outfit.name, 1, 1, 1)
                tip:AddLine("Click: wear it as pending changes. Right-click: more.", 0.5, 0.5, 0.5)
            elseif self.pieces then
                tip:AddLine(self.setName, 1, 1, 1)
                for _, piece in ipairs(self.pieces) do
                    local name = GetItemInfo(piece.entry) or ("item " .. piece.entry)
                    if piece.collected then
                        tip:AddLine(name, 0.1, 1, 0.1)
                    else
                        tip:AddLine(name, 0.5, 0.5, 0.5)
                    end
                end
                tip:AddLine("Click: wear the pieces you have.", 0.5, 0.5, 0.5)
            end
            tip:Show()
        end)
        card:SetScript("OnLeave", function() tip:Hide() end)
        cardButtons[index] = card
    end
end

-- Redrawing -----------------------------------------------------------------------------------------------------------
local function RefreshOutfits()
    local worn = T.WornOutfit(state)
    local outfits = state.outfits
    local chest = state.slots[4]
    if chest and chest.item ~= 0 then
        equippedIcon:SetTexture(ItemIcon(T.Effective(state, 4) > T.HIDDEN and T.Effective(state, 4) or chest.item))
    else
        equippedIcon:SetTexture(GetInventoryItemTexture and GetInventoryItemTexture("player", 5)
            or "Interface\\Icons\\INV_Chest_Chain_15")
    end
    if #outfits == 0 then
        noOutfits:Show()
    else
        noOutfits:Hide()
    end
    ui.outfitScroll = math.max(0, math.min(ui.outfitScroll, #outfits - OUTFIT_ROWS))
    for index, row in ipairs(outfitRows) do
        local outfit = outfits[index + ui.outfitScroll]
        row.outfit = outfit
        if outfit then
            row:Show()
            local icon = outfit.look[4] or outfit.look[0] or outfit.look[15]
            for _, info in ipairs(T.SLOTS) do
                icon = icon or outfit.look[info.slot]
            end
            row.icon:SetTexture(ItemIcon(icon))
            row.name:SetText(outfit.name)
            local picked = ui.outfit == outfit.id
            row.body:SetTexture(ART .. (picked and "RowPicked" or "Row"))
            row.frame:SetTexture(ART .. (picked and "IconFrameGold" or "IconFrame"))
            row.name:ClearAllPoints()
            if worn == outfit.id then
                row.name:SetPoint("BOTTOMLEFT", row.body, "LEFT", 10, 0)
                row.sub:SetText("Currently worn")
                row.sub:Show()
            else
                row.name:SetPoint("LEFT", row.body, "LEFT", 10, 0)
                row.sub:Hide()
            end
        else
            row:Hide()
        end
    end
    local most = #outfits - OUTFIT_ROWS
    if most > 0 then
        scroll:Show()
        local room = scrollH - 24 - 40
        thumb:SetHeight(40)
        thumb:ClearAllPoints()
        thumb:SetPoint("TOPLEFT", 0, -12 - room * ui.outfitScroll / most)
    else
        scroll:Hide()
    end
    local room = state.cfg.outfits
    newCount:SetText(#outfits .. " / " .. room)
    if room > 0 and #outfits < room then
        newOutfit:Enable()
        newText:SetFontObject(FONT_GREEN)
    else
        newOutfit:Disable()
        newText:SetFontObject(FONT_DISABLED)
    end
    if room > 0 then save:Enable() else save:Disable() end
    save.label:SetFontObject(room > 0 and FONT_GOLD_SMALL or FONT_DISABLED)
    moneyText:SetText(MoneyText(GetMoney()))
end

local function RefreshSlots()
    for _, button in ipairs(slotButtons) do
        local slot = button.info.slot
        local slotState = state.slots[slot]
        local value = T.Effective(state, slot)
        if slotState and slotState.item ~= 0 then
            button.icon:SetTexture(ItemIcon(value > T.HIDDEN and value or slotState.item))
            button.icon:SetDesaturated(value == T.HIDDEN)
            button.icon:SetVertexColor(1, 1, 1)
        else
            local _, texture = GetInventorySlotInfo(button.info.art)
            button.icon:SetTexture(texture)
            button.icon:SetDesaturated(false)
            button.icon:SetVertexColor(0.6, 0.6, 0.6)
        end
        button.frame:SetTexture(ART .. (value ~= 0 and "SlotApplied" or "Slot"))
        if ui.slot == slot then button.picked:Show() else button.picked:Hide() end
        if T.IsPending(state, slot) then
            button.check:Show()
            button.undo:Show()
        else
            button.check:Hide()
            button.undo:Hide()
        end
        if value == T.HIDDEN then button.hidden:Show() else button.hidden:Hide() end
    end
    local cost = T.Cost(state)
    if T.HasPending(state) then
        applyCost:SetText(MoneyText(cost))
        if GetMoney() >= cost then apply:Enable() else apply:Disable() end
    else
        applyCost:SetText("")
        apply:Disable()
    end
    apply.label:SetFontObject(apply:IsEnabled() and FONT_GOLD or FONT_DISABLED)
end

local function RefreshModel()
    DressModel(model, LookItems(ShownLook()), PlaceModel, "center")
end

-- The cells' list for the slot: Hidden first (if hiding is on), then the looks that pass the search and Sources,
-- collected first.
local function CellList()
    local list, mine, others = {}, {}, {}
    local f = ui.filter
    if state.cfg.hide and ui.search == "" then
        list[1] = { hidden = true }
    end
    for _, look in ipairs((API.Data().looks or {})[Section(ui.slot)] or {}) do
        local names = look[3] or ""
        local fits = ui.search == "" or names:lower():find(ui.search, 1, true)
        if fits then
            local from = false
            for code in names:gmatch("~(%a)") do
                from = from or f[code]
            end
            fits = from or not names:find("~")
        end
        if fits then
            if API.LookCollected(look) then
                if f.collected then
                    mine[#mine + 1] = look
                end
            elseif f.missing then
                others[#others + 1] = look
            end
        end
    end
    for _, look in ipairs(mine) do
        list[#list + 1] = look
    end
    for _, look in ipairs(others) do
        list[#list + 1] = look
    end
    return list
end

local function Pages(count, perPage, page)
    local total = math.max(1, math.ceil(count / perPage))
    page = math.max(1, math.min(page, total))
    pageText:SetText(string.format("Page %d / %d", page, total))
    if page > 1 then pagePrev:Enable() else pagePrev:Disable() end
    if page < total then pageNext:Enable() else pageNext:Disable() end
    return page
end

-- The look a slot shows (value: pending or applied) as the catalog has it, or "hidden".
local function LookShown(slot, value)
    local slotState = state.slots[slot]
    if not slotState or slotState.item == 0 then
        return nil
    end
    if value == T.HIDDEN then
        return "hidden"
    end
    return API.LookOf(value == 0 and slotState.item or value)
end

local function RefreshItems()
    local info = T.BY_SLOT[ui.slot]
    header:SetText(info.label)
    local worn = state.slots[ui.slot]
    if worn and worn.item ~= 0 then
        equippedChip:SetIcon(ItemIcon(worn.item))
    else
        local _, texture = GetInventorySlotInfo(info.art)
        equippedChip:SetIcon(texture or "Interface\\Icons\\INV_Misc_QuestionMark")
    end
    if info.weapon then
        weaponText:SetText(SectionLabel(Section(ui.slot)))
        weaponType:Show()
    else
        weaponType:Hide()
    end
    if not API.LoadLooks() then
        empty:SetText("The appearances catalog (Emberforge_Collections_Looks) is missing.")
        empty:Show()
        for _, cell in ipairs(cells) do
            cell:Hide()
        end
        return
    end
    local list = CellList()
    local perPage = COLUMNS * ROWS
    ui.page = Pages(#list, perPage, ui.page)
    local x, y, z, facing = API.Camera(Section(ui.slot))
    local picked = LookShown(ui.slot, T.Effective(state, ui.slot))
    local worn = LookShown(ui.slot, T.Applied(state, ui.slot))
    for index, cell in ipairs(cells) do
        local entry = list[(ui.page - 1) * perPage + index]
        cell.look, cell.hidden = nil, nil
        if not entry then
            cell:Hide()
        else
            cell:Show()
            if entry.hidden then
                cell.hidden = true
                cell.collected = true
                cell.model:Hide()
                cell.bigEye:Show()
                cell.back:Show()
                cell.missing:Hide()
                cell.tint:Hide()
            else
                cell.look = entry
                cell.collected = API.LookCollected(entry)
                cell.bigEye:Hide()
                cell.model:Show()
                if cell.collected then
                    cell.back:Show()
                    cell.missing:Hide()
                    cell.tint:Hide()
                else
                    cell.back:Hide()
                    cell.missing:Show()
                    cell.tint:Show()
                end
                local _, shown = CellItem(entry)
                DressModel(cell.model, { shown }, function(dressed)
                    dressed:SetFacing(facing)
                    dressed:SetPosition(x, y, z)
                end, Section(ui.slot))
            end
            local key = cell.hidden and "hidden" or cell.look
            if key == picked then cell.glow:Show() else cell.glow:Hide() end
            if key == worn then cell.eye:Show() else cell.eye:Hide() end
        end
    end
    local looks = #list - ((list[1] and list[1].hidden) and 1 or 0)
    if looks > 0 then
        empty:Hide()
    else
        empty:SetText(ui.search ~= "" and "No appearances match." or "No appearances to show here yet.")
        empty:Show()
    end
end

local function SetList()
    local list = {}
    for _, set in ipairs(API.Data().sets or {}) do
        if ui.search == "" or set[2]:lower():find(ui.search, 1, true) then
            list[#list + 1] = set
        end
    end
    return list
end

local function RefreshCards()
    local isSets = ui.tab == "Sets"
    local list
    if isSets then
        API.LoadLooks()
        list = SetList()
    else
        list = {}
        for _, outfit in ipairs(state.outfits) do
            if ui.search == "" or outfit.name:lower():find(ui.search, 1, true) then
                list[#list + 1] = outfit
            end
        end
    end
    local perPage = CARD_COLUMNS * CARD_ROWS
    ui.cardPage = Pages(#list, perPage, ui.cardPage)
    local collected = Collected()
    for index, card in ipairs(cardButtons) do
        local entry = list[(ui.cardPage - 1) * perPage + index]
        card.outfit, card.pieces = nil, nil
        if not entry then
            card:Hide()
        else
            card:Show()
            if isSets then
                local pieces = T.SetPieces(entry, API.LookOf, API.KeyOf, collected)
                card.pieces, card.setName = pieces, entry[2]
                local have, look = 0, {}
                for _, piece in ipairs(pieces) do
                    have = have + (piece.collected and 1 or 0)
                    look[piece.slot] = piece.entry
                end
                Dress(card.model, look)
                card.name:SetText(entry[2])
                card.glow:Hide()
                card.bar:Show()
                card.fill:Show()
                card.fill:SetWidth(math.max(1, (L.cards[3] - 22) * have / math.max(1, #pieces)))
                card.count:SetText(have .. " / " .. #pieces)
                card.count:Show()
            else
                card.outfit = entry
                Dress(card.model, ShownLook(entry))
                card.name:SetText(entry.name)
                if ui.outfit == entry.id then card.glow:Show() else card.glow:Hide() end
                card.bar:Hide()
                card.fill:Hide()
                card.count:Hide()
            end
        end
    end
    if #list == 0 then
        empty:SetText(isSets and "No sets match." or "No outfits yet: save one with New Outfit.")
        empty:Show()
    else
        empty:Hide()
    end
end

local function RefreshTabs()
    local x, y, height = unpack(L.tabs)
    for _, button in ipairs(tabButtons) do
        local picked = ui.tab == button.name
        button.back:SetTexture(ART .. (picked and "TabPicked" or "Tab"))
        button:SetHeight(picked and height + 2 or height)
        button:SetPoint("TOPLEFT", frame, "TOPLEFT", select(4, button:GetPoint()), -(picked and y - 2 or y))
        button.text:SetFontObject(picked and FONT_WHITE or FONT_GOLD_SMALL)
    end
    if ui.tab == "Items" then
        items:Show()
        cards:Hide()
    else
        header:SetText(ui.tab)
        items:Hide()
        cards:Show()
    end
end

function Refresh()
    if not frame:IsShown() then
        return
    end
    T.Prune(state)
    RefreshTabs()
    RefreshOutfits()
    RefreshSlots()
    RefreshModel()
    if ui.tab == "Items" then
        RefreshItems()
    else
        RefreshCards()
    end
end

-- As large on screen as retail's (about two thirds of the screen's width at 16:9), within the user's UI scale.
local function FitScale()
    local height = UIParent:GetHeight() or 768
    local width = UIParent:GetWidth() or 1024
    frame:SetScale(math.max(0.6, math.min(SCALE_MAX, height * 0.84 / HEIGHT, width * 0.92 / WIDTH)))
end

frame:SetScript("OnShow", function()
    Sound("igCharacterInfoOpen")
    FitScale()
    ui.zoom, ui.facing = 0, 0
    for _, dressed in ipairs(models) do
        dressed.unitSet, dressed.dressKey = nil, nil     -- the player's model again (it may have changed)
    end
    Refresh()
end)
frame:SetScript("OnHide", function()
    Sound("igCharacterInfoClose")
    menu:Hide()
    dialog:Hide()
    tip:Hide()
    if ui.mode == "npc" and CloseGossip then
        CloseGossip()
    end
    ui.mode, ui.outfit = nil, nil
    ui.weapon = {}
    T.RevertAll(state)
    Send("CLOSE")
end)

API.OnCollected(function()
    Refresh()
end)

-- The server ----------------------------------------------------------------------------------------------------------
-- OPEN,npc comes just before the Transmogrifier's gossip: the stock gossip window misses that one GOSSIP_SHOW (it is
-- unregistered until the next frame) and ours opens; walking away closes the gossip and with it the window.
local events = CreateFrame("Frame")
local swallowUntil

local function Swallow()
    if GossipFrame then
        GossipFrame:UnregisterEvent("GOSSIP_SHOW")
        swallowUntil = GetTime() + 2
        events:Show()
    end
end

events:Hide()
events:SetScript("OnUpdate", function(self)
    if swallowUntil and GetTime() >= swallowUntil then
        swallowUntil = nil
    end
    if not swallowUntil then
        if GossipFrame then
            GossipFrame:RegisterEvent("GOSSIP_SHOW")
        end
        self:Hide()
    end
end)

local function OnMessage(message)
    local what, detail = T.Read(state, message)
    if what == "open" then
        ui.mode = detail
        if detail == "npc" then
            Swallow()
        end
        Send("GET")
        API.Request()
        frame:Show()
    elseif what == "state" or what == "cfg" then
        Refresh()
    elseif what == "applied" then
        if detail > 0 then
            Sound("LOOTWINDOWCOINSOUND")
        end
    elseif what == "saved" then
        ui.outfit = detail
        Refresh()
    elseif what == "error" then
        Complain(detail)
    end
end

events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("PLAYER_EQUIPMENT_CHANGED")
events:RegisterEvent("PLAYER_MONEY")
events:RegisterEvent("GOSSIP_SHOW")
events:RegisterEvent("GOSSIP_CLOSED")
events:SetScript("OnEvent", function(_, event, prefix, message, channel, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and channel == "WHISPER" and sender == UnitName("player") then
            OnMessage(message)
        end
    elseif event == "PLAYER_ENTERING_WORLD" then
        Send("HI")                                           -- the Transmogrifier opens this window from now on
    elseif event == "PLAYER_EQUIPMENT_CHANGED" then
        if frame:IsShown() then
            Send("GET")
        end
    elseif event == "PLAYER_MONEY" then
        Refresh()
    elseif event == "GOSSIP_SHOW" then
        if swallowUntil then
            swallowUntil = 0                                 -- the stock window takes gossip again next frame
        end
    elseif event == "GOSSIP_CLOSED" then
        if ui.mode == "npc" and frame:IsShown() then
            ui.mode = "closing"                              -- the gossip is closed already
            frame:Hide()
        end
    end
end)

-- For the tests and the preview.
EmberforgeTransmog_UI = { frame = frame, state = state, ui = ui, L = L, Refresh = Refresh, OnMessage = OnMessage }
