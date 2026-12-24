-- Emberforge Meter: the windows. The meter (a slim title bar with the mode and fight, its buttons, then a bar a
-- player, scaled to the top one) and the breakdown (a click on a player: their abilities as bars, a tooltip each).
-- Drag the title bar or the bars to move it, the grip (bottom right, shown under the cursor) to size it, the mouse
-- wheel to scroll; /meters lock fixes it in place. Position, size, lock, mode and shown or hidden are kept per
-- character.
--
-- The layout constants below are mirrored in client-patch/build_meter_art.py (its --preview draws the windows).
local M = EmberforgeMeter
local ART = "Interface\\AddOns\\Emberforge_Meter\\Art\\"
local FLAT = "Interface\\Buttons\\WHITE8X8"
local FONT, TITLE_FONT = "Fonts\\ARIALN.TTF", "Fonts\\FRIZQT__.TTF"
local GENERIC_ICON, MELEE_ICON = "Interface\\Icons\\INV_Misc_QuestionMark", "Interface\\Icons\\INV_Sword_04"
local MIN_W, MIN_H, MAX_W, MAX_H = 170, 60, 640, 800
local TITLE_H, ROW_H, ROW_GAP, PAD = 18, 18, 1, 2
local WIDTH = 260                               -- the meter's first size: 8 rows fill it
local HEIGHT = TITLE_H + PAD * 2 + 8 * ROW_H + 7 * ROW_GAP + 2
local BUTTON, BUTTON_GAP = 12, 6
local TEXT_SIZE, TITLE_SIZE, SUMMARY_SIZE = 11, 9, 10
local BREAKDOWN_W, SUMMARY_H, BREAKDOWN_ROWS = 340, 18, 12
local BREAKDOWN_H = TITLE_H + SUMMARY_H + PAD * 2 + BREAKDOWN_ROWS * ROW_H + (BREAKDOWN_ROWS - 1) * ROW_GAP + 2
local REFRESH = 0.25                            -- sec between redraws, at most
local BACK = { 0.03, 0.028, 0.028, 0.72 }
local EDGE = { 0.16, 0.155, 0.15, 0.9 }
local TITLE_BACK = { 0.012, 0.011, 0.011, 0.88 } -- darker than the body
local TITLE_LINE = { 1, 1, 1, 0.05 }
local ROW_BACK = { 1, 1, 1, 0.022 }             -- the unfilled track
local BAR_ALPHA = 0.92
local SHADOW_ALPHA = 0.9
local WHITE = { 0.93, 0.92, 0.89 }
local MUTED = { 0.55, 0.53, 0.50 }
local MUTED_CODE = "|cffc4c0b8"                 -- rank and brackets: dimmer than the total, readable on a bar
local TITLE_MUTED_CODE = "|cff8c8780"           -- the fight in the title bar (dark under it)
local SOFT_GOLD = { 0.90, 0.75, 0.45 }
local GLYPH, GLYPH_HOVER = { 0.8, 0.8, 0.8, 0.6 }, { 1, 1, 1, 1 }
local TIP_BACK, TIP_EDGE = { 0.03, 0.028, 0.028, 0.94 }, { 0.20, 0.19, 0.18, 1 }
local TIP_LABEL = { 0.60, 0.58, 0.55 }

EmberforgeMeterDB = EmberforgeMeterDB or {}
local db = EmberforgeMeterDB

-- Bars are the palette's colours, calmer: a little toward grey, then darker (your own a little less so).
function M.Muted(r, g, b, mine)
    local grey = (r + g + b) / 3
    local scale = mine and 0.8 or 0.72
    return (r * 0.8 + grey * 0.2) * scale, (g * 0.8 + grey * 0.2) * scale, (b * 0.8 + grey * 0.2) * scale
end

local function Text(parent, size, color, font, layer)
    local text = parent:CreateFontString(nil, layer or "OVERLAY")
    text:SetFont(font or FONT, size or TEXT_SIZE)
    text:SetShadowColor(0, 0, 0, SHADOW_ALPHA)
    text:SetShadowOffset(1, -1)
    text:SetTextColor(unpack(color or WHITE))
    return text
end

local function Flat(parent, layer, color)
    local texture = parent:CreateTexture(nil, layer or "BACKGROUND")
    texture:SetTexture(FLAT)
    texture:SetVertexColor(unpack(color))
    return texture
end

local function Backdrop(frame)
    frame:SetBackdrop({ bgFile = FLAT, edgeFile = FLAT, edgeSize = 1,
        insets = { left = 1, right = 1, top = 1, bottom = 1 } })
    frame:SetBackdropColor(unpack(BACK))
    frame:SetBackdropBorderColor(unpack(EDGE))
end

-- The meter's own tooltip, in its palette (the game's GameTooltip is left as it is).
local tip = CreateFrame("GameTooltip", "EmberforgeMeterTooltip", UIParent, "GameTooltipTemplate")
M.tip = tip
local function TipStart(owner, point, relative, x)
    tip:SetOwner(owner, "ANCHOR_NONE")
    tip:ClearAllPoints()
    tip:SetPoint(point, owner, relative, x or 0, 0)
    tip:SetBackdrop({ bgFile = FLAT, edgeFile = FLAT, edgeSize = 1,
        insets = { left = 1, right = 1, top = 1, bottom = 1 } })
    tip:SetBackdropColor(unpack(TIP_BACK))         -- set each time: the template resets them on hide
    tip:SetBackdropBorderColor(unpack(TIP_EDGE))
end
local function TipLine(label, value, r, g, b)
    tip:AddDoubleLine(label, value, TIP_LABEL[1], TIP_LABEL[2], TIP_LABEL[3], r or WHITE[1], g or WHITE[2],
        b or WHITE[3])
end

-- A title bar button: a white glyph from Art, grey and half seen; white under the mouse.
local function GlyphButton(parent, art, tipText, onClick)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(BUTTON)
    button:SetHeight(BUTTON)
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button.glyph = button:CreateTexture(nil, "ARTWORK")
    button.glyph:SetAllPoints()
    button.glyph:SetTexture(ART .. art)
    button.glyph:SetVertexColor(unpack(GLYPH))
    button:SetScript("OnEnter", function(self)
        self.glyph:SetVertexColor(unpack(GLYPH_HOVER))
        TipStart(self, "BOTTOM", "TOP")
        tip:AddLine(tipText, WHITE[1], WHITE[2], WHITE[3])
        tip:Show()
    end)
    button:SetScript("OnLeave", function(self)
        self.glyph:SetVertexColor(unpack(GLYPH))
        tip:Hide()
    end)
    button:SetScript("OnClick", onClick)
    return button
end

-- A bar row: a faint track, the icon (its border cropped, in a 1px dark inset), the bar with a soft vertical
-- gradient (lighter top, darker bottom, over the filled part only), and its texts. Used by both windows.
local function NewRow(parent, name)
    local row = CreateFrame("Button", name, parent)
    row:SetHeight(ROW_H)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row:EnableMouseWheel(true)
    row.back = Flat(row, "BACKGROUND", ROW_BACK)
    row.back:SetAllPoints()
    row.inset = Flat(row, "BORDER", { 0, 0, 0, 0.85 })
    row.inset:SetWidth(ROW_H)
    row.inset:SetHeight(ROW_H)
    row.inset:SetPoint("LEFT")
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetWidth(ROW_H - 2)
    row.icon:SetHeight(ROW_H - 2)
    row.icon:SetPoint("LEFT", 1, 0)
    row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    row.bar = CreateFrame("StatusBar", nil, row)
    row.bar:SetPoint("TOPLEFT", row.inset, "TOPRIGHT", 1, 0)
    row.bar:SetPoint("BOTTOMRIGHT")
    row.bar:SetStatusBarTexture(FLAT)
    row.bar:SetMinMaxValues(0, 1)
    local fill = row.bar:GetStatusBarTexture()
    row.shine = row.bar:CreateTexture(nil, "OVERLAY")
    row.shine:SetTexture(FLAT)
    row.shine:SetPoint("TOPLEFT", fill, "TOPLEFT")
    row.shine:SetPoint("BOTTOMRIGHT", fill, "RIGHT")
    row.shine:SetGradientAlpha("VERTICAL", 1, 1, 1, 0, 1, 1, 1, 0.09)
    row.shade = row.bar:CreateTexture(nil, "OVERLAY")
    row.shade:SetTexture(FLAT)
    row.shade:SetPoint("TOPLEFT", fill, "LEFT")
    row.shade:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT")
    row.shade:SetGradientAlpha("VERTICAL", 0, 0, 0, 0.28, 0, 0, 0, 0)
    row.glow = row.bar:CreateTexture(nil, "OVERLAY")
    row.glow:SetTexture(FLAT)
    row.glow:SetAllPoints()
    row.glow:SetVertexColor(1, 1, 1, 0.06)
    row.glow:Hide()
    row.right = Text(row.bar, TEXT_SIZE)
    row.right:SetPoint("RIGHT", -4, 0)
    row.right:SetJustifyH("RIGHT")
    row.left = Text(row.bar, TEXT_SIZE)
    row.left:SetPoint("LEFT", 4, 0)
    row.left:SetPoint("RIGHT", row.right, "LEFT", -6, 0)
    row.left:SetHeight(ROW_H)
    row.left:SetJustifyH("LEFT")
    row:Hide()
    return row
end

-- "|cgrey1.|r Name" and "1.31M |cgrey(13.4K, 22.6%)|r".
local function RowTexts(row, rank, name, main, extra)
    row.left:SetText(MUTED_CODE .. rank .. ".|r " .. name)
    row.right:SetText(main .. " " .. MUTED_CODE .. extra .. "|r")
end

local function SetIcon(row, entry)
    if entry and entry.icon then
        row.icon:SetTexture(entry.icon)
    elseif entry and entry.id == 0 then
        row.icon:SetTexture(MELEE_ICON)
    else
        row.icon:SetTexture(GENERIC_ICON)
    end
end

local function Percent(part, whole)
    return string.format("%.1f%%", whole > 0 and part / whole * 100 or 0)
end

-- The meter ---------------------------------------------------------------------------------------------------------

local frame = CreateFrame("Frame", "EmberforgeMeterFrame", UIParent)
frame:SetWidth(WIDTH)
frame:SetHeight(HEIGHT)
frame:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -40, 180)
frame:SetFrameStrata("MEDIUM")
frame:SetClampedToScreen(true)
frame:SetMovable(true)
frame:SetResizable(true)
frame:SetMinResize(MIN_W, MIN_H)
frame:SetMaxResize(MAX_W, MAX_H)
frame:EnableMouse(true)
frame:EnableMouseWheel(true)
Backdrop(frame)
M.frame = frame

local view = { mode = 1, segment = 0, offset = 0, rows = {}, ranked = {}, visible = 0, sum = 0 }
M.view = view

local titleBar = CreateFrame("Button", "EmberforgeMeterTitle", frame)
titleBar:SetHeight(TITLE_H)
titleBar:SetPoint("TOPLEFT", 1, -1)
titleBar:SetPoint("TOPRIGHT", -1, -1)
titleBar:RegisterForClicks("LeftButtonUp", "RightButtonUp")
titleBar:RegisterForDrag("LeftButton")
Flat(titleBar, "BACKGROUND", TITLE_BACK):SetAllPoints()
local accent = Flat(titleBar, "BORDER", TITLE_LINE)
accent:SetHeight(1)
accent:SetPoint("BOTTOMLEFT")
accent:SetPoint("BOTTOMRIGHT")
local title = Text(titleBar, TITLE_SIZE, SOFT_GOLD, TITLE_FONT)
title:SetPoint("LEFT", 6, 0)
title:SetJustifyH("LEFT")
title:SetHeight(TITLE_H)
local empty = Text(frame, TEXT_SIZE, MUTED)
empty:SetPoint("TOP", 0, -TITLE_H - 16)
empty:SetText("No fights yet.")

local function JustMoved()
    return view.movedAt ~= nil and GetTime() - view.movedAt < 0.2
end
local function StartMove()
    if not db.locked then
        frame:StartMoving()
    end
end
local function StopMove()
    frame:StopMovingOrSizing()
    view.movedAt = GetTime()                    -- the release after a drag is not a click
    local point, _, relative, x, y = frame:GetPoint()
    db.point = { point, relative, x, y }
    db.width, db.height = frame:GetWidth(), frame:GetHeight()
end
titleBar:SetScript("OnDragStart", StartMove)
titleBar:SetScript("OnDragStop", StopMove)

local menu = CreateFrame("Frame", "EmberforgeMeterMenu", UIParent, "UIDropDownMenuTemplate")
local function ShowMenu(items, anchor)
    EasyMenu(items, menu, anchor, 0, 0, "MENU")
end

local Refresh                                   -- below

local function SetMode(index)
    view.mode, view.offset = index, 0
    db.mode = index
    Refresh()
end

local function SetSegment(index)
    view.segment, view.offset = index, 0
    db.segment = index ~= -1 and 0 or -1         -- a past fight is not kept across logins
    Refresh()
end

local function ModeMenu(anchor)
    local items = { { text = "Mode", isTitle = true, notCheckable = true } }
    for index, mode in ipairs(M.MODES) do
        items[#items + 1] = { text = mode.name, checked = view.mode == index, func = function() SetMode(index) end }
    end
    items[#items + 1] = { text = db.locked and "Unlock window" or "Lock window", notCheckable = true,
        func = function() M.SetLocked(not db.locked) end }
    ShowMenu(items, anchor)
end

local function SegmentMenu(anchor)
    local items = { { text = "Fight", isTitle = true, notCheckable = true },
        { text = "Current fight", checked = view.segment == 0, func = function() SetSegment(0) end },
        { text = "Overall", checked = view.segment == -1, func = function() SetSegment(-1) end } }
    for index, fight in ipairs(M.history) do
        items[#items + 1] = { text = fight.name .. "  |cff999999" .. M.Clock(M.Duration(fight)) .. "|r",
            checked = view.segment == index, func = function() SetSegment(index) end }
    end
    ShowMenu(items, anchor)
end

-- Report: the top 10 of what is shown, to a channel.
function M.Report(channel, target)
    local lines = M.ReportLines(view.segment, view.mode, 10)
    if #lines == 0 then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff8000Emberforge Meter|r: nothing to report.")
        return
    end
    for _, line in ipairs(lines) do
        SendChatMessage(line, channel, nil, target)
    end
end

local function ReportMenu(anchor)
    local target = UnitIsPlayer("target") and UnitName("target")
    local items = { { text = "Report top 10 to", isTitle = true, notCheckable = true },
        { text = "Say", notCheckable = true, func = function() M.Report("SAY") end },
        { text = "Party", notCheckable = true, disabled = GetNumPartyMembers() == 0,
            func = function() M.Report("PARTY") end },
        { text = "Raid", notCheckable = true, disabled = GetNumRaidMembers() == 0,
            func = function() M.Report("RAID") end },
        { text = "Guild", notCheckable = true, disabled = not IsInGuild(),
            func = function() M.Report("GUILD") end },
        { text = target and ("Whisper " .. target) or "Whisper (target a player)", notCheckable = true,
            disabled = not target, func = function() M.Report("WHISPER", target) end } }
    ShowMenu(items, anchor)
end

StaticPopupDialogs["EMBERFORGE_METER_RESET"] = {
    text = "Reset the Emberforge Meter? Every fight is cleared.",
    button1 = ACCEPT,
    button2 = CANCEL,
    OnAccept = function() M.Reset() end,
    timeout = 0,
    whileDead = true,
    hideOnEscape = true,
}

local buttons = {}
local function AddButton(art, tip, onClick)
    local button = GlyphButton(titleBar, art, tip, onClick)
    if #buttons == 0 then
        button:SetPoint("RIGHT", -4, 0)
    else
        button:SetPoint("RIGHT", buttons[#buttons], "LEFT", -BUTTON_GAP, 0)
    end
    buttons[#buttons + 1] = button
    return button
end
-- Right to left.
AddButton("Close", "Hide (/meters show brings it back)", function() M.SetShown(false) end)
AddButton("Reset", "Reset every fight", function() StaticPopup_Show("EMBERFORGE_METER_RESET") end)
AddButton("Report", "Report the top 10", function(self) ReportMenu(self) end)
AddButton("Segment", "Choose the fight", function(self) SegmentMenu(self) end)
AddButton("Mode", "Choose what to show", function(self) ModeMenu(self) end)
title:SetPoint("RIGHT", buttons[#buttons], "LEFT", -4, 0)
titleBar:SetScript("OnClick", function(self, mouse)
    if JustMoved() then
        return
    elseif mouse == "RightButton" then
        ModeMenu(self)
    else
        SegmentMenu(self)
    end
end)

local grip = CreateFrame("Button", "EmberforgeMeterGrip", frame)
grip:SetWidth(12)
grip:SetHeight(12)
grip:SetPoint("BOTTOMRIGHT", -1, 1)
grip:SetFrameLevel(frame:GetFrameLevel() + 10)
grip.glyph = grip:CreateTexture(nil, "OVERLAY")
grip.glyph:SetAllPoints()
grip.glyph:SetTexture(ART .. "Grip")
grip.glyph:SetVertexColor(unpack(GLYPH))
grip:SetScript("OnMouseDown", function()
    if not db.locked then
        frame:StartSizing("BOTTOMRIGHT")
    end
end)
grip:SetScript("OnMouseUp", StopMove)
grip:SetScript("OnEnter", function(self) self.glyph:SetVertexColor(unpack(GLYPH_HOVER)) end)
grip:SetScript("OnLeave", function(self) self.glyph:SetVertexColor(unpack(GLYPH)) end)

local function Scroll(_, delta)
    local most = math.max(0, #view.ranked - view.visible)
    view.offset = math.min(most, math.max(0, view.offset - delta))
    Refresh()
end
frame:SetScript("OnMouseWheel", Scroll)

local OpenBreakdown                             -- below

local function RowTooltip(row)
    local actor, segment = row.actor, M.Segment(view.segment)
    if not actor or not segment then
        return
    end
    local mode = M.MODES[view.mode]
    local color = M.NameColor(actor.name, actor.mine)
    TipStart(row, "BOTTOMRIGHT", "TOPLEFT", -4)
    tip:AddLine(actor.name, color[1], color[2], color[3])
    local list = M.Abilities(actor, mode, view.tipList or {})
    view.tipList = list
    local total = actor[mode.field]
    for index = 1, math.min(5, #list) do
        local entry = list[index]
        local icon = entry.icon or (entry.id == 0 and MELEE_ICON) or GENERIC_ICON
        local r, g, b = M.SchoolColor(entry.school)
        tip:AddDoubleLine("|T" .. icon .. ":14|t " .. entry.label, M.Abbrev(entry.total) .. " " .. MUTED_CODE
            .. "(" .. Percent(entry.total, total) .. ")|r", r, g, b, WHITE[1], WHITE[2], WHITE[3])
    end
    if mode.field == "healing" and actor.overheal > 0 then
        TipLine("Overhealing", M.Abbrev(actor.overheal) .. " ("
            .. Percent(actor.overheal, actor.overheal + actor.healing) .. ")")
    end
    tip:AddLine("Click: every ability", MUTED[1], MUTED[2], MUTED[3])
    tip:Show()
end

local function Row(index)
    local row = view.rows[index]
    if row then
        return row
    end
    row = NewRow(frame, "EmberforgeMeterRow" .. index)
    row:SetPoint("TOPLEFT", PAD, -TITLE_H - PAD - (index - 1) * (ROW_H + ROW_GAP))
    row:SetPoint("RIGHT", -PAD, 0)
    row:RegisterForDrag("LeftButton")
    row:SetScript("OnDragStart", StartMove)
    row:SetScript("OnDragStop", StopMove)
    row:SetScript("OnMouseWheel", Scroll)
    row:SetScript("OnClick", function(self, mouse)
        if JustMoved() then
            return
        elseif mouse == "RightButton" then
            ModeMenu(self)
        elseif self.actor then
            OpenBreakdown(self.actor.guid)
        end
    end)
    row:SetScript("OnEnter", function(self)
        self.glow:Show()
        RowTooltip(self)
    end)
    row:SetScript("OnLeave", function(self)
        self.glow:Hide()
        tip:Hide()
    end)
    view.rows[index] = row
    return row
end

local function Layout()
    local height = frame:GetHeight() - TITLE_H - PAD * 2 + ROW_GAP
    view.visible = math.max(1, math.floor(height / (ROW_H + ROW_GAP)))
    for index = 1, view.visible do
        Row(index)
    end
end
frame:SetScript("OnSizeChanged", function()
    Layout()
    Refresh()
end)

-- The breakdown -------------------------------------------------------------------------------------------------------

local breakdown = CreateFrame("Frame", "EmberforgeMeterBreakdown", UIParent)
breakdown:SetWidth(BREAKDOWN_W)
breakdown:SetHeight(BREAKDOWN_H)
breakdown:SetPoint("RIGHT", frame, "LEFT", -8, 0)
breakdown:SetFrameStrata("MEDIUM")
breakdown:SetClampedToScreen(true)
breakdown:SetMovable(true)
breakdown:EnableMouse(true)
breakdown:EnableMouseWheel(true)
Backdrop(breakdown)
breakdown:Hide()
tinsert(UISpecialFrames, "EmberforgeMeterBreakdown")       -- Escape closes it
M.breakdown = breakdown

local detail = { rows = {}, list = {}, offset = 0, visible = 0 }
M.detail = detail

local bTitleBar = CreateFrame("Button", nil, breakdown)
bTitleBar:SetHeight(TITLE_H)
bTitleBar:SetPoint("TOPLEFT", 1, -1)
bTitleBar:SetPoint("TOPRIGHT", -1, -1)
bTitleBar:RegisterForDrag("LeftButton")
bTitleBar:SetScript("OnDragStart", function() breakdown:StartMoving() end)
bTitleBar:SetScript("OnDragStop", function() breakdown:StopMovingOrSizing() end)
Flat(bTitleBar, "BACKGROUND", TITLE_BACK):SetAllPoints()
local bAccent = Flat(bTitleBar, "BORDER", TITLE_LINE)
bAccent:SetHeight(1)
bAccent:SetPoint("BOTTOMLEFT")
bAccent:SetPoint("BOTTOMRIGHT")
local bTitle = Text(bTitleBar, TITLE_SIZE, SOFT_GOLD, TITLE_FONT)
bTitle:SetPoint("LEFT", 6, 0)
bTitle:SetPoint("RIGHT", -24, 0)
bTitle:SetJustifyH("LEFT")
bTitle:SetHeight(TITLE_H)
local bClose = GlyphButton(bTitleBar, "Close", "Close", function() breakdown:Hide() end)
bClose:SetPoint("RIGHT", -4, 0)
local summary = Text(breakdown, SUMMARY_SIZE, MUTED)
summary:SetPoint("TOPLEFT", 7, -TITLE_H - 4)
summary:SetPoint("TOPRIGHT", -7, -TITLE_H - 4)
summary:SetJustifyH("LEFT")
local ROWS_TOP = TITLE_H + SUMMARY_H

local MISS_NAMES = { { "MISS", "Misses" }, { "DODGE", "Dodges" }, { "PARRY", "Parries" }, { "BLOCK", "Blocks" },
    { "RESIST", "Resists" }, { "ABSORB", "Absorbed" }, { "IMMUNE", "Immune" }, { "DEFLECT", "Deflects" },
    { "EVADE", "Evades" }, { "REFLECT", "Reflects" } }

local function AbilityTooltip(row)
    local entry, actor = row.entry, detail.actor
    local segment = M.Segment(view.segment)
    if not entry or not actor or not segment then
        return
    end
    local mode = M.MODES[view.mode]
    local total = actor[mode.field]
    local r, g, b, schoolName = M.SchoolColor(entry.school)
    TipStart(row, "TOPLEFT", "TOPRIGHT", 8)
    tip:AddDoubleLine(entry.label, schoolName, r, g, b, MUTED[1], MUTED[2], MUTED[3])
    TipLine("Total", M.Abbrev(entry.total) .. " (" .. Percent(entry.total, total) .. ")")
    TipLine("Per second", M.Abbrev(M.PerSecond(segment, actor, mode, entry.total)))
    if entry.hits > 0 then
        TipLine("Hits", entry.hits)
        TipLine("Crits", entry.crits .. " (" .. Percent(entry.crits, entry.hits) .. ")")
        TipLine("Average", M.Abbrev(entry.total / entry.hits))
        TipLine("Min / Max", M.Abbrev(entry.min or 0) .. " / " .. M.Abbrev(entry.max))
    end
    if entry.overheal > 0 then
        TipLine("Overhealing", M.Abbrev(entry.overheal) .. " ("
            .. Percent(entry.overheal, entry.overheal + entry.total) .. ")")
    end
    if entry.missed then
        local attempts = entry.hits
        for _, count in pairs(entry.missed) do
            attempts = attempts + count
        end
        for _, miss in ipairs(MISS_NAMES) do
            local count = entry.missed[miss[1]]
            if count then
                TipLine(miss[2], count .. " (" .. Percent(count, attempts) .. ")", 0.86, 0.58, 0.50)
            end
        end
    end
    tip:Show()
end

local function DetailRow(index)
    local row = detail.rows[index]
    if row then
        return row
    end
    row = NewRow(breakdown, "EmberforgeMeterSpell" .. index)
    row:SetPoint("TOPLEFT", PAD, -ROWS_TOP - PAD - (index - 1) * (ROW_H + ROW_GAP))
    row:SetPoint("RIGHT", -PAD, 0)
    row:SetScript("OnMouseWheel", function(_, delta) breakdown:GetScript("OnMouseWheel")(breakdown, delta) end)
    row:SetScript("OnEnter", function(self)
        self.glow:Show()
        AbilityTooltip(self)
    end)
    row:SetScript("OnLeave", function(self)
        self.glow:Hide()
        tip:Hide()
    end)
    detail.rows[index] = row
    return row
end

detail.visible = math.floor((BREAKDOWN_H - ROWS_TOP - PAD * 2 + ROW_GAP) / (ROW_H + ROW_GAP))
for index = 1, detail.visible do
    DetailRow(index)
end

local function RefreshBreakdown()
    local segment = M.Segment(view.segment)
    local mode = M.MODES[view.mode]
    local actor = segment and segment.actors[detail.guid]
    detail.actor = actor
    bTitle:SetText((actor and actor.name or detail.name or "?") .. "  " .. TITLE_MUTED_CODE .. mode.name .. ", "
        .. M.SegmentName(view.segment) .. "|r")
    M.Abilities(actor, mode, detail.list)
    detail.offset = math.min(detail.offset, math.max(0, #detail.list - detail.visible))
    if actor then
        local value = actor[mode.field]
        local text = "Total " .. M.Abbrev(value) .. "   ·   " .. M.Abbrev(M.PerSecond(segment, actor, mode, value))
            .. " per sec"
        if mode.act then
            text = text .. "   ·   active " .. M.Clock(actor[mode.act])
        end
        if mode.field == "healing" and actor.overheal > 0 then
            text = text .. "   ·   overheal " .. Percent(actor.overheal, actor.overheal + value)
        end
        summary:SetText(text .. "   ·   fight " .. M.Clock(M.Duration(segment)))
    else
        summary:SetText("Nothing in this fight.")
    end
    local top = detail.list[1] and detail.list[1].total or 0
    local total = actor and actor[mode.field] or 0
    for index = 1, detail.visible do
        local row, entry = detail.rows[index], detail.list[detail.offset + index]
        row.entry = entry
        if entry then
            SetIcon(row, entry)
            local r, g, b = M.SchoolColor(entry.school)
            local br, bg, bb = M.Muted(r, g, b)
            row.bar:SetStatusBarColor(br, bg, bb, BAR_ALPHA)
            row.bar:SetValue(top > 0 and entry.total / top or 0)
            RowTexts(row, detail.offset + index, entry.label, M.Abbrev(entry.total),
                "(" .. Percent(entry.total, total) .. ")")
            row:Show()
        else
            row:Hide()
        end
    end
end

breakdown:SetScript("OnMouseWheel", function(_, delta)
    local most = math.max(0, #detail.list - detail.visible)
    detail.offset = math.min(most, math.max(0, detail.offset - delta))
    RefreshBreakdown()
end)

function OpenBreakdown(guid)
    local segment = M.Segment(view.segment)
    local actor = segment and segment.actors[guid]
    detail.guid, detail.name, detail.offset = guid, actor and actor.name, 0
    breakdown:Show()
    RefreshBreakdown()
end
M.OpenBreakdown = OpenBreakdown

-- Refresh -------------------------------------------------------------------------------------------------------------

function Refresh()
    M.dirty = false
    local segment = M.Segment(view.segment)
    local mode = M.MODES[view.mode]
    local segmentText = M.SegmentName(view.segment)
    if segment and view.segment == 0 and not segment.live then
        segmentText = segment.name
    end
    if segment then
        segmentText = segmentText .. " " .. M.Clock(M.Duration(segment))
    end
    title:SetText(mode.name .. "  " .. TITLE_MUTED_CODE .. segmentText .. "|r")
    view.sum = M.Rank(segment, mode, view.ranked)
    local ranked = view.ranked
    view.offset = math.min(view.offset, math.max(0, #ranked - view.visible))
    local top = ranked[1] and ranked[1].sortValue or 0
    for index, row in ipairs(view.rows) do
        local actor = index <= view.visible and ranked[view.offset + index]
        row.actor = actor or nil
        if actor then
            local color = M.NameColor(actor.name, actor.mine)
            local r, g, b = M.Muted(color[1], color[2], color[3], actor.mine)
            row.bar:SetStatusBarColor(r, g, b, BAR_ALPHA)
            row.bar:SetValue(top > 0 and actor.sortValue / top or 0)
            SetIcon(row, M.TopAbility(actor, mode))
            local main, extra = M.ValueParts(segment, actor, mode, view.sum)
            RowTexts(row, view.offset + index, actor.name, main, extra)
            row:Show()
        else
            row:Hide()
        end
    end
    if #ranked == 0 then
        empty:SetText(segment and "Nothing yet." or "No fights yet.")
        empty:Show()
    else
        empty:Hide()
    end
    if breakdown:IsShown() then
        RefreshBreakdown()
    end
end
M.Refresh = Refresh

-- Redraw when something changed, or each tick of a live fight (times move), at most every REFRESH sec.
local wait = 0
frame:SetScript("OnUpdate", function(_, elapsed)
    wait = wait + elapsed
    if wait < REFRESH then
        return
    end
    wait = 0
    -- The grip only while the cursor is over the meter (it would sit on the last row's numbers).
    if not db.locked and MouseIsOver(frame) then
        grip:Show()
    else
        grip:Hide()
    end
    if M.dirty or (M.Live() and view.segment <= 0) then
        Refresh()
    end
end)

-- Settings and slash --------------------------------------------------------------------------------------------------

function M.SetLocked(locked)
    db.locked = locked and true or false
    if db.locked or not MouseIsOver(frame) then
        grip:Hide()
    else
        grip:Show()
    end
end

function M.SetShown(shown)
    db.hidden = not shown
    if shown then
        frame:Show()
        Refresh()
    else
        frame:Hide()
        breakdown:Hide()
    end
end

local function Apply()
    db = EmberforgeMeterDB
    frame:ClearAllPoints()
    if db.point then
        frame:SetPoint(db.point[1], UIParent, db.point[2], db.point[3], db.point[4])
    else
        frame:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -40, 180)
    end
    frame:SetWidth(math.min(MAX_W, math.max(MIN_W, db.width or WIDTH)))
    frame:SetHeight(math.min(MAX_H, math.max(MIN_H, db.height or HEIGHT)))
    view.mode = M.MODES[db.mode or 1] and db.mode or 1
    view.segment = db.segment == -1 and -1 or 0
    M.SetLocked(db.locked)
    Layout()
    M.SetShown(not db.hidden)
end

local loader = CreateFrame("Frame")
loader:RegisterEvent("PLAYER_LOGIN")
loader:SetScript("OnEvent", function()
    EmberforgeMeterDB = EmberforgeMeterDB or {}
    Apply()
end)
Layout()

local HELP = "|cffff8000Emberforge Meter|r: /meters show, hide, toggle, reset, lock, unlock."
SLASH_EMBERFORGEMETER1 = "/meters"
SlashCmdList.EMBERFORGEMETER = function(text)
    text = strlower(strtrim(text or ""))
    if text == "show" then
        M.SetShown(true)
    elseif text == "hide" then
        M.SetShown(false)
    elseif text == "" or text == "toggle" then
        M.SetShown(not frame:IsShown())
    elseif text == "reset" then
        M.Reset()
        Refresh()
    elseif text == "lock" then
        M.SetLocked(true)
    elseif text == "unlock" then
        M.SetLocked(false)
    else
        DEFAULT_CHAT_FRAME:AddMessage(HELP)
    end
end
