-- Emberforge Resources: the Character tab as one window, Cataclysm style, for every class.
--
-- The Character tab's own art (two halves of a frame, and the stats column beside it) gives way to one frame around
-- both: a dark background under one border, a title bar across the top with the name in it and the close button at
-- its right end, a dark inset behind the model, a gold ring around the portrait, and a square frame behind every
-- gear slot, edged in the item's quality color. In the inset: the resistances in a row across its top, the rotation
-- arrows in its bottom left corner, the weapons centered at its bottom, the character between them. Only the
-- Character tab: Reputation, Skills and the rest keep their own look (what is moved here goes back when the tab
-- closes). Hiding the stats column (StatPanel.lua) narrows the window back.
--
-- The title bar holds the name (left) and the level line (right); the title menu and the Equipment Manager's button
-- sit under it, over the model (the game's own, moved: they were under the new frame, or on the level line).
-- CharacterElvUI.lua redraws all of it in ElvUI's look when ElvUI is loaded.
local _, ns = ...
local ART = "Interface\\AddOns\\Emberforge_Resources\\Art\\"
local EDGE = { 0.55, 0.45, 0.35 }
local SLOTS = { "Head", "Neck", "Shoulder", "Back", "Chest", "Shirt", "Tabard", "Wrist", "Hands", "Waist", "Legs",
    "Feet", "Finger0", "Finger1", "Trinket0", "Trinket1", "MainHand", "SecondaryHand", "Ranged", "Ammo" }

local skin = CreateFrame("Frame", "EmberforgeCharacterSkin", PaperDollFrame)
skin:SetPoint("TOPLEFT", CharacterFrame, "TOPLEFT", 12, -12)
-- Frames here sit over the slots and the model: they draw edges only. What fills (the background, the model's
-- inset) is drawn on the Character tab's own background layer, where its art was, under everything.
skin:SetBackdrop({ edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 16 })
skin:SetBackdropBorderColor(EDGE[1], EDGE[2], EDGE[3], 1)
local background = PaperDollFrame:CreateTexture(nil, "BACKGROUND")
background:SetTexture(1, 1, 1, 1)
background:SetGradientAlpha("VERTICAL", 0.04, 0.035, 0.03, 0.96, 0.1, 0.085, 0.07, 0.96)
background:SetPoint("TOPLEFT", skin, "TOPLEFT", 4, -4)
background:SetPoint("BOTTOMRIGHT", skin, "BOTTOMRIGHT", -4, 4)

-- Its right edge: the stats column's when it shows, else the old frame's.
local function Fit()
    skin:ClearAllPoints()
    skin:SetPoint("TOPLEFT", CharacterFrame, "TOPLEFT", 12, -12)
    if EmberforgeStatPanel and EmberforgeStatPanel:IsShown() then
        skin:SetPoint("BOTTOMRIGHT", EmberforgeStatPanel, "BOTTOMRIGHT", 12, -8)
    else
        skin:SetPoint("BOTTOMRIGHT", CharacterFrame, "BOTTOMRIGHT", -32, 64)
    end
end

-- The title bar, right of the portrait, across the whole window.
local title = CreateFrame("Frame", nil, skin)
title:SetHeight(20)
title:SetPoint("TOPLEFT", 58, -6)
title:SetPoint("TOPRIGHT", -30, -6)
title:SetBackdrop({
    bgFile = "Interface\\Tooltips\\UI-Tooltip-Background",
    edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border",
    tile = true, tileSize = 16, edgeSize = 12,
    insets = { left = 3, right = 3, top = 3, bottom = 3 },
})
title:SetBackdropColor(0.08, 0.07, 0.06, 1)
title:SetBackdropBorderColor(EDGE[1], EDGE[2], EDGE[3], 1)

-- The name and level, in and under the title bar: the window's own would sit under the new frame, so they are
-- hidden while the tab shows and these show the same text.
local name = title:CreateFontString(nil, "ARTWORK", "GameFontNormal")
name:SetPoint("LEFT", 26, 0)
name:SetJustifyH("LEFT")
name:SetTextColor(1, 1, 1)
local level = title:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
level:SetPoint("RIGHT", -10, 0)
level:SetJustifyH("RIGHT")
name:SetPoint("RIGHT", level, "LEFT", -8, 0)

-- The portrait, drawn again over the new frame, in a gold ring.
local portrait = skin:CreateTexture(nil, "ARTWORK")
portrait:SetWidth(60)
portrait:SetHeight(60)
local ring = skin:CreateTexture(nil, "OVERLAY")
ring:SetTexture(ART .. "Ring")
ring:SetWidth(76)
ring:SetHeight(76)

-- The model's inset: its edge a frame, its fill on the background layer.
local inset = CreateFrame("Frame", nil, skin)
inset:SetBackdrop({ edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 12 })
inset:SetBackdropBorderColor(0.4, 0.34, 0.27, 1)
local insetFill = PaperDollFrame:CreateTexture(nil, "BORDER")
insetFill:SetTexture(0, 0, 0, 0.6)
insetFill:SetPoint("TOPLEFT", inset, "TOPLEFT", 3, -3)
insetFill:SetPoint("BOTTOMRIGHT", inset, "BOTTOMRIGHT", -3, 3)

-- A square frame behind each gear slot, edged in its item's quality color.
local slotFrames = {}
for _, name in ipairs(SLOTS) do
    local button = _G["Character" .. name .. "Slot"]
    if button then
        local frame = CreateFrame("Frame", nil, skin)
        frame:SetPoint("TOPLEFT", button, "TOPLEFT", -3, 3)
        frame:SetPoint("BOTTOMRIGHT", button, "BOTTOMRIGHT", 3, -3)
        frame:SetBackdrop({ edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 10 })
        frame.slot = button:GetID()
        frame.button = button
        slotFrames[#slotFrames + 1] = frame
    end
end

local function ColorSlots()
    for _, frame in ipairs(slotFrames) do
        local quality = frame.slot and GetInventoryItemQuality("player", frame.slot)
        local color = quality and quality > 1 and ITEM_QUALITY_COLORS[quality]
        if color then
            frame:SetBackdropBorderColor(color.r, color.g, color.b, 1)
        else
            local edge = ns.CharacterSkin and ns.CharacterSkin.edge or EDGE
            frame:SetBackdropBorderColor(edge[1], edge[2], edge[3], 1)
        end
    end
end

-- The Character tab's own frame art: hidden while the tab shows (the portrait, slots and text are not art).
local hiddenArt = {}
local function HideArt()
    for _, region in ipairs({ PaperDollFrame:GetRegions() }) do
        if region:GetObjectType() == "Texture" and region:IsShown() then
            local file = region:GetTexture()
            if type(file) == "string" and file:lower():find("paperdollinfoframe", 1, true) then
                region:Hide()
                hiddenArt[region] = true
            end
        end
    end
end

local SetTexts

-- Moved while the tab shows, back where they were when it closes.
local moved = {}
local function Move(region, ...)
    if not region then
        return
    end
    if not moved[region] then
        local points = {}
        for i = 1, region:GetNumPoints() do
            points[i] = { region:GetPoint(i) }
        end
        moved[region] = points
    end
    region:ClearAllPoints()
    region:SetPoint(...)
end

SetTexts = function()
    name:SetText(UnitPVPName("player") or UnitName("player"))
    local format = PLAYER_LEVEL or "Level %s %s %s"
    level:SetText(format:format(UnitLevel("player"), UnitRace("player") or "", UnitClass("player") or ""))
    level:SetTextColor(1, 0.82, 0)
end

-- The tabs under the window keep Blizzard's art (it overlaps tab to tab by design); they only move up to join the
-- window's bottom edge as they join the stock frame's (their top 2 px over it). Back when the tab closes.
local function PlaceTabs()
    if CharacterFrameTab1 then
        Move(CharacterFrameTab1, "TOPLEFT", skin, "BOTTOMLEFT", 0, 2)
    end
end

-- Every moved region is cleared before any is anchored again: put back one at a time, a region could be anchored to
-- one still hanging off it in our layout (the resistance row: MagicResFrame2 off 3, 3 back onto 2), a loop the client
-- refuses ("is dependent on this").
local function Restore()
    for region in pairs(moved) do
        region:ClearAllPoints()
    end
    for region, points in pairs(moved) do
        for _, point in ipairs(points) do
            region:SetPoint(unpack(point))
        end
    end
    wipe(moved)
    for region in pairs(hiddenArt) do
        region:Show()
    end
    wipe(hiddenArt)
    for _, region in ipairs({ CharacterNameText, CharacterLevelText, CharacterFramePortrait }) do
        if region then
            region:SetAlpha(1)
        end
    end
end

-- The five resistance boxes in a row across the top of the model, the middle one centered.
local function PlaceResistances()
    local boxes = {}
    for school = 1, 5 do
        boxes[school] = _G["MagicResFrame" .. school]
    end
    if not boxes[3] then
        return
    end
    Move(boxes[3], "TOP", inset, "TOP", 0, -6)
    for school = 2, 1, -1 do
        Move(boxes[school], "RIGHT", boxes[school + 1], "LEFT", -6, 0)
    end
    for school = 4, 5 do
        Move(boxes[school], "LEFT", boxes[school - 1], "RIGHT", 6, 0)
    end
end

local function Apply()
    HideArt()
    Fit()
    Move(CharacterFrameCloseButton, "TOPRIGHT", skin, "TOPRIGHT", -5, -5)
    CharacterFrameCloseButton:SetFrameLevel(skin:GetFrameLevel() + 10)
    SetTexts()
    for _, text in ipairs({ CharacterNameText, CharacterLevelText }) do
        text:SetAlpha(0)
    end
    -- Exactly over the window's own portrait, which hides while the tab shows.
    if CharacterFramePortrait then
        CharacterFramePortrait:SetAlpha(0)
        portrait:SetWidth(CharacterFramePortrait:GetWidth())
        portrait:SetHeight(CharacterFramePortrait:GetHeight())
        -- The ring art's gold band sits at 0.91 of its size: on the portrait's edge, no dark band between.
        ring:SetWidth(CharacterFramePortrait:GetWidth() * 1.1)
        ring:SetHeight(CharacterFramePortrait:GetHeight() * 1.1)
        portrait:ClearAllPoints()
        portrait:SetPoint("CENTER", CharacterFramePortrait, "CENTER", 0, 0)
        SetPortraitTexture(portrait, "player")
        ring:ClearAllPoints()
        ring:SetPoint("CENTER", CharacterFramePortrait, "CENTER", 0, 0)
    end
    -- The inset: from the left slot column to the right one, the title bar to the weapons.
    if CharacterHeadSlot and CharacterTrinket1Slot then
        inset:ClearAllPoints()
        inset:SetPoint("TOPLEFT", CharacterHeadSlot, "TOPRIGHT", 6, 4)
        inset:SetPoint("BOTTOMRIGHT", CharacterTrinket1Slot, "BOTTOMLEFT", -6, -4)
    end
    -- The title menu under the title bar, centered over the model (the inset), not the title bar: that spans the
    -- stats column too, which put the menu half over it and the Equipment Manager's button on its Item Level line.
    -- The menu and the button at its right are centered together.
    local titles = PlayerTitleDropDown or PlayerTitleFrame
    if titles then
        local insetX, titleX = inset:GetCenter(), title:GetCenter()
        local shift = (insetX and titleX) and (insetX - titleX) or 0
        if GearManagerToggleButton then
            shift = shift - (GearManagerToggleButton:GetWidth() - 8) / 2
        end
        Move(titles, "TOP", title, "BOTTOM", shift, -1)
        titles:SetFrameLevel(skin:GetFrameLevel() + 10)
    end
    if GearManagerToggleButton then
        if titles then
            Move(GearManagerToggleButton, "LEFT", titles, "RIGHT", -8, 2)
        else
            Move(GearManagerToggleButton, "TOPRIGHT", inset, "TOPRIGHT", -6, 28)
        end
        GearManagerToggleButton:SetFrameLevel(skin:GetFrameLevel() + 10)
        GearManagerToggleButton:Show()
    end
    -- The weapons centered at the bottom of the model, inside it: the off hand in the middle.
    if CharacterMainHandSlot and CharacterSecondaryHandSlot then
        local step = CharacterSecondaryHandSlot:GetLeft() and CharacterMainHandSlot:GetLeft()
            and (CharacterSecondaryHandSlot:GetLeft() - CharacterMainHandSlot:GetLeft()) or 42
        Move(CharacterMainHandSlot, "BOTTOM", inset, "BOTTOM", -step, 8)
    end
    PlaceResistances()
    -- The character between the resistances and the weapons, centered in the inset.
    if CharacterModelFrame then
        Move(CharacterModelFrame, "TOPLEFT", inset, "TOPLEFT", 6, -42)
        CharacterModelFrame:SetPoint("BOTTOMRIGHT", inset, "BOTTOMRIGHT", -6, 54)
    end
    -- The rotation arrows low in the inset's left, above the weapon row.
    if CharacterModelFrameRotateLeftButton and CharacterModelFrameRotateRightButton then
        Move(CharacterModelFrameRotateLeftButton, "BOTTOMLEFT", inset, "BOTTOMLEFT", 8, 54)
        Move(CharacterModelFrameRotateRightButton, "LEFT", CharacterModelFrameRotateLeftButton, "RIGHT", 4, 0)
        for _, button in ipairs({ CharacterModelFrameRotateLeftButton, CharacterModelFrameRotateRightButton }) do
            button:SetFrameLevel(CharacterModelFrame:GetFrameLevel() + 5)
        end
    end
    ColorSlots()
    PlaceTabs()
end

-- The Equipment Manager (gear sets): the game hides its button unless the option is on; on for every Hero. Its
-- window opens at the right of the whole window (the stats column was where it opened).
local function GearManager()
    if GetCVar and SetCVar and GetCVar("equipmentManager") ~= "1" then
        SetCVar("equipmentManager", "1")
    end
end
skin:RegisterEvent("PLAYER_LOGIN")
if GearManagerDialog then
    GearManagerDialog:HookScript("OnShow", function(self)
        if PaperDollFrame:IsShown() then
            self:ClearAllPoints()
            self:SetPoint("TOPLEFT", skin, "TOPRIGHT", 2, 0)
        end
    end)
end

-- For CharacterElvUI.lua: the pieces it redraws, and the layout to run again.
ns.CharacterSkin = { skin = skin, title = title, name = name, level = level, portrait = portrait, ring = ring,
    inset = inset, insetFill = insetFill, background = background, slotFrames = slotFrames, Apply = Apply,
    Restore = Restore }

PaperDollFrame:HookScript("OnShow", Apply)
PaperDollFrame:HookScript("OnHide", Restore)
if EmberforgeStatPanel then
    EmberforgeStatPanel:HookScript("OnShow", Fit)
    EmberforgeStatPanel:HookScript("OnHide", Fit)
end
if PaperDollFrame_SetLevel then
    hooksecurefunc("PaperDollFrame_SetLevel", SetTexts)
end
for _, event in ipairs({ "PLAYER_EQUIPMENT_CHANGED", "UNIT_INVENTORY_CHANGED", "UNIT_PORTRAIT_UPDATE",
    "PLAYER_LEVEL_UP" }) do
    skin:RegisterEvent(event)
end
skin:SetScript("OnEvent", function(_, event, unit)
    if event == "PLAYER_LOGIN" then
        GearManager()
    elseif event == "UNIT_PORTRAIT_UPDATE" then
        if unit == "player" then
            SetPortraitTexture(portrait, "player")
        end
    elseif not unit or unit == "player" then
        ColorSlots()
        SetTexts()
    end
end)
