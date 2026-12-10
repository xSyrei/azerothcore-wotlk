-- Emberforge Resources: the Character tab's window (CharacterSkin.lua, StatPanel.lua) in ElvUI's look.
--
-- ElvUI's own Character skin strips every texture of the Character tab (the window's background and the model's
-- inset fill were drawn there) and puts a backdrop around the stock frame's size: under ElvUI the window lost its
-- fill and showed two borders. With ElvUI loaded, every piece is drawn ElvUI's way instead, on the window's own
-- frames (out of the stripper's reach): flat fills with a 1 px border in ElvUI's colors (E.media), its font, no gold
-- ring, the stats column's headers flat too; ElvUI's backdrop on the stock frame is hidden while the tab shows.

local _, ns = ...
if not (IsAddOnLoaded and IsAddOnLoaded("ElvUI")) or not ElvUI or not ns.CharacterSkin then
    return
end

local E = unpack(ElvUI)
local media = E and E.media or {}
local BLANK = media.blankTex or "Interface\\Buttons\\WHITE8X8"
local function Color(c, fallback, alpha)
    c = c or fallback
    return c[1] or c.r, c[2] or c.g, c[3] or c.b, alpha or c[4] or c.a or 1
end
local BORDER = { Color(media.bordercolor, { 0, 0, 0 }) }
local BACK = { Color(media.backdropcolor, { 0.1, 0.1, 0.1 }, 1) }
local FADE = { Color(media.backdropfadecolor, { 0.06, 0.06, 0.06 }, 0.92) }
local FLAT = { bgFile = BLANK, edgeFile = BLANK, edgeSize = 1, insets = { left = 0, right = 0, top = 0, bottom = 0 } }
local EDGE_ONLY = { edgeFile = BLANK, edgeSize = 1 }

local cs = ns.CharacterSkin

local function Flat(frame, fill)
    frame:SetBackdrop(FLAT)
    frame:SetBackdropColor(unpack(fill))
    frame:SetBackdropBorderColor(unpack(BORDER))
end

local function Font(text, size)
    if media.normFont and text then
        text:SetFont(media.normFont, size, "OUTLINE")
        text:SetShadowOffset(0, 0)
    end
end

-- The window: one flat panel; the model's inset a darker one inside it (a texture on the panel's own frame).
Flat(cs.skin, FADE)
Flat(cs.title, BACK)
cs.inset:SetBackdrop(EDGE_ONLY)
cs.inset:SetBackdropBorderColor(unpack(BORDER))
local insetFill = cs.skin:CreateTexture(nil, "BORDER")
insetFill:SetTexture(0, 0, 0, 0.45)
insetFill:SetPoint("TOPLEFT", cs.inset, "TOPLEFT", 1, -1)
insetFill:SetPoint("BOTTOMRIGHT", cs.inset, "BOTTOMRIGHT", -1, 1)
Font(cs.name, 13)
Font(cs.level, 11)
cs.ring:Hide()
-- The portrait in a square 1 px frame instead of the ring.
local portraitEdge = CreateFrame("Frame", nil, cs.skin)
portraitEdge:SetBackdrop(EDGE_ONLY)
portraitEdge:SetBackdropBorderColor(unpack(BORDER))
portraitEdge:SetPoint("TOPLEFT", cs.portrait, "TOPLEFT", -1, 1)
portraitEdge:SetPoint("BOTTOMRIGHT", cs.portrait, "BOTTOMRIGHT", 1, -1)

-- The slots' frames: 1 px, the item's quality color (CharacterSkin.lua's ColorSlots sets it), ElvUI's border else.
cs.edge = BORDER
for _, frame in ipairs(cs.slotFrames) do
    frame:SetBackdrop(EDGE_ONLY)
    frame:ClearAllPoints()
    frame:SetPoint("TOPLEFT", frame.button, "TOPLEFT", -1, 1)
    frame:SetPoint("BOTTOMRIGHT", frame.button, "BOTTOMRIGHT", 1, -1)
end

-- The stats column's headers (Box.lua): flat.
for _, box in ipairs(ns.boxes or {}) do
    ns.BoxShown(box, false)
    Flat(box, BACK)
    box.flatColor = function(target)
        target:SetBackdropColor(unpack(BACK))
        target:SetBackdropBorderColor(unpack(BORDER))
    end
    for _, region in ipairs({ box:GetRegions() }) do
        if region:GetObjectType() == "FontString" then
            Font(region, 12)
        end
    end
end

-- While the tab shows: ElvUI's backdrop around the stock frame hidden, the old fills gone (ElvUI stripped them
-- anyway), the panel under the slots and the model.
PaperDollFrame:HookScript("OnShow", function()
    cs.background:Hide()
    cs.insetFill:Hide()
    cs.skin:SetFrameLevel(PaperDollFrame:GetFrameLevel())
    cs.title:SetFrameLevel(cs.skin:GetFrameLevel() + 1)
    if CharacterFrame.backdrop then
        CharacterFrame.backdrop:SetAlpha(0)
    end
end)
PaperDollFrame:HookScript("OnHide", function()
    if CharacterFrame.backdrop then
        CharacterFrame.backdrop:SetAlpha(1)
    end
end)
