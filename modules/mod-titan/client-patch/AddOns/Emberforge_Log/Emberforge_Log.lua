-- Emberforge Log: the combat log window (/emberforge_log). Start and stop logging, name the log being recorded (or
-- the next one), save it now, choose where it records, and rename your saved logs. /eflog turns logging on or off
-- without the window. The server records the fights (mod-titan src/combat_log.cpp); the website shows them (Account,
-- Combat Logs). A small marker under the minimap shows logging is on; clicking it opens the window. The look is the
-- Classless window's (its Art folder).
--
-- Addon messages, prefix EFLG:
--   to server     ON, OFF, TOGGLE, STATE, SAVE, LIST, MODE,<0|1|2>, NAME,<name>, RENAME,<log id>,<name>
--   from server   S,<on>,<mode>
--                 R,<recording>,<fights>,<seconds>,<Heroes>,<KB>,<fight open>,<named>,<title>
--                 L,<id>,<started>,<seconds>,<fights>,<kind>,<title> for each saved log, then LE
local PREFIX = "EFLG"
local SITE = "projectemberforge.com/logs"
local ART = "Interface\\AddOns\\Emberforge_Classless\\Art\\"
local WIDTH, HEIGHT = 440, 550
local GOLD = { 1, 0.82, 0 }
local SUBTEXT = { 0.86, 0.64, 0.32 }
local PALE = { 0.9, 0.86, 0.78 }
local DIM = { 0.6, 0.57, 0.52 }
local GREEN, RED = { 0.45, 0.95, 0.5 }, { 1, 0.45, 0.4 }
local WINDOW_FILL, WINDOW_EDGE = { 0.045, 0.032, 0.026, 0.97 }, { 0.86, 0.64, 0.32, 1 }
local PANEL_FILL, PANEL_EDGE = { 0.02, 0.014, 0.011, 0.85 }, { 0.55, 0.41, 0.2, 1 }
local BUTTON_FILL, BUTTON_EDGE = { 0.3, 0.13, 0.03, 0.96 }, { 1, 0.72, 0.32, 1 }
local OFF_FILL, OFF_EDGE = { 0.08, 0.07, 0.06, 0.96 }, { 0.4, 0.37, 0.33, 1 }
local MODES = { "Everywhere", "Dungeons, raids and the Firepit", "The Firepit only" }
local WAITING = { "", "waiting for a dungeon, raid or the Firepit", "waiting for the Firepit" }
local KINDS = { [0] = "World", "Dungeon", "Firepit", "Raid" }
local ROWS = 6

EmberforgeLogDB = EmberforgeLogDB or {}

-- What the server last said.
local state = { on = false, mode = 0, recording = false, fights = 0, seconds = 0, heroes = 0, kb = 0, open = false,
    named = false, title = "", at = 0, logs = {}, listing = {} }

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function Clock(seconds)
    seconds = math.max(0, math.floor(seconds or 0))
    local h, m, s = math.floor(seconds / 3600), math.floor(seconds / 60) % 60, seconds % 60
    if h > 0 then
        return string.format("%d:%02d:%02d", h, m, s)
    end
    return string.format("%d:%02d", m, s)
end

local function Plural(count, one, many)
    return count .. " " .. (count == 1 and one or many)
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

local function Panel(parent, y, height, heading)
    local panel = CreateFrame("Frame", nil, parent)
    panel:SetWidth(WIDTH - 32)
    panel:SetHeight(height)
    panel:SetPoint("TOPLEFT", 16, y)
    Box(panel, PANEL_FILL, PANEL_EDGE)
    if heading then
        local label = Text(panel, 11, SUBTEXT)
        label:SetPoint("TOPLEFT", 14, -10)
        label:SetText(heading)
    end
    return panel
end

-- A button in the window's style; SetEnabled greys it out.
local function Button(parent, name, width, height, label, onClick)
    local button = CreateFrame("Button", name, parent)
    button:SetWidth(width)
    button:SetHeight(height)
    Box(button, BUTTON_FILL, BUTTON_EDGE, true)
    button:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
    button.label = Text(button, 13, GOLD, "Fonts\\MORPHEUS.TTF")
    button.label:SetPoint("CENTER", 0, 0)
    button.label:SetText(label)
    button.enabled = true
    function button:SetEnabled(enabled)
        self.enabled = enabled
        BoxColor(self, enabled and BUTTON_FILL or OFF_FILL, enabled and BUTTON_EDGE or OFF_EDGE)
        self.label:SetTextColor(unpack(enabled and GOLD or DIM))
    end
    button:SetScript("OnClick", function(self)
        if self.enabled then
            onClick(self)
        end
    end)
    return button
end

local function Tooltip(widget, title, text)
    widget:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:AddLine(title)
        GameTooltip:AddLine(text, 1, 1, 1, true)
        GameTooltip:Show()
    end)
    widget:SetScript("OnLeave", function() GameTooltip:Hide() end)
end

-- Window ----------------------------------------------------------------------------------------------------------

local frame = CreateFrame("Frame", "EmberforgeLogFrame", UIParent)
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
tinsert(UISpecialFrames, "EmberforgeLogFrame")      -- Escape closes it

local headerGlow = frame:CreateTexture(nil, "BORDER")
headerGlow:SetTexture(ART .. "HeaderGlow")
headerGlow:SetBlendMode("ADD")
headerGlow:SetWidth(380)
headerGlow:SetHeight(100)
headerGlow:SetPoint("TOP", 0, -1)
local title = Text(frame, 22, GOLD, "Fonts\\MORPHEUS.TTF")
title:SetPoint("TOP", 0, -14)
title:SetText("Emberforge Log")
local divider = frame:CreateTexture(nil, "ARTWORK")
divider:SetTexture(ART .. "Divider")
divider:SetWidth(300)
divider:SetHeight(16)
divider:SetPoint("TOP", 0, -36)
local close = CreateFrame("Button", nil, frame)
close:SetWidth(28)
close:SetHeight(28)
close:SetPoint("TOPRIGHT", -12, -12)
close:SetNormalTexture(ART .. "Close")
close:SetHighlightTexture(ART .. "RingHover", "ADD")
close:SetScript("OnClick", function() frame:Hide() end)

-- Recording: on or off, what is being recorded, start / stop, save now.
local status = Panel(frame, -56, 104)
local statusDot = status:CreateTexture(nil, "ARTWORK")
statusDot:SetWidth(18)
statusDot:SetHeight(18)
statusDot:SetPoint("TOPLEFT", 12, -12)
local statusText = Text(status, 17, GOLD, "Fonts\\MORPHEUS.TTF")
statusText:SetPoint("LEFT", statusDot, "RIGHT", 6, 0)
local statusTitle = Text(status, 12, { 1, 1, 1 })
statusTitle:SetPoint("TOPLEFT", 16, -38)
statusTitle:SetWidth(250)
statusTitle:SetJustifyH("LEFT")
local statusDetail = Text(status, 11, PALE)
statusDetail:SetPoint("TOPLEFT", statusTitle, "BOTTOMLEFT", 0, -4)
statusDetail:SetWidth(250)
statusDetail:SetJustifyH("LEFT")
local toggle = Button(status, "EmberforgeLogToggle", 120, 30, "Start logging", function()
    Send(state.on and "OFF" or "ON")
end)
toggle:SetPoint("TOPRIGHT", -12, -12)
local saveNow = Button(status, "EmberforgeLogSave", 120, 26, "Save log now", function()
    Send("SAVE")
    frame.listIn = 2                                -- the saved log shows in the list once it is written
end)
saveNow:SetPoint("TOPRIGHT", toggle, "BOTTOMRIGHT", 0, -8)
Tooltip(saveNow, "Save log now", "Ends the log being recorded and saves it for the website. Recording goes on "
    .. "in a new log.")

-- The log's name.
local naming = Panel(frame, -168, 84, "L O G   N A M E")
local nameBox = CreateFrame("EditBox", "EmberforgeLogName", naming, "InputBoxTemplate")
nameBox:SetWidth(270)
nameBox:SetHeight(22)
nameBox:SetPoint("TOPLEFT", 20, -28)
nameBox:SetAutoFocus(false)
nameBox:SetMaxLetters(48)
local nameHint = Text(naming, 11, DIM)
nameHint:SetPoint("TOPLEFT", 16, -58)
nameHint:SetWidth(270)
nameHint:SetJustifyH("LEFT")
local function ApplyName()
    nameBox:ClearFocus()
    Send("NAME," .. (nameBox:GetText() or ""))
end
local setName = Button(naming, "EmberforgeLogSetName", 90, 26, "Set name", ApplyName)
setName:SetPoint("TOPRIGHT", -12, -26)
nameBox:SetScript("OnEnterPressed", ApplyName)
nameBox:SetScript("OnEscapePressed", function(self)
    self:ClearFocus()
    frame.Refresh()
end)
nameBox:SetScript("OnEditFocusGained", function() frame.editing = true end)
nameBox:SetScript("OnEditFocusLost", function() frame.editing = false end)

-- Where it records, and the marker.
local where = Panel(frame, -260, 116, "R E C O R D   I N")
local radios = {}
for index, label in ipairs(MODES) do
    local radio = CreateFrame("CheckButton", "EmberforgeLogMode" .. index, where, "UIRadioButtonTemplate")
    radio:SetWidth(16)
    radio:SetHeight(16)
    radio:SetPoint("TOPLEFT", 16, -10 - 20 * index)
    local text = Text(where, 12, PALE)
    text:SetPoint("LEFT", radio, "RIGHT", 6, 0)
    text:SetText(label)
    radio:SetScript("OnClick", function()
        state.mode = index - 1
        Send("MODE," .. (index - 1))
        frame.Refresh()
    end)
    radios[index] = radio
end
local markerCheck = CreateFrame("CheckButton", "EmberforgeLogShowMarker", where, "UICheckButtonTemplate")
markerCheck:SetWidth(22)
markerCheck:SetHeight(22)
markerCheck:SetPoint("TOPLEFT", 13, -88)
local markerText = Text(where, 12, PALE)
markerText:SetPoint("LEFT", markerCheck, "RIGHT", 4, 0)
markerText:SetText("Show the \"Logging\" marker while it is on")

-- The account's saved logs.
local recent = Panel(frame, -384, 150, "Y O U R   L O G S")
local recentEmpty = Text(recent, 11, DIM)
recentEmpty:SetPoint("TOPLEFT", 16, -32)
recentEmpty:SetText("No saved logs yet.")
local rows = {}
for index = 1, ROWS do
    local row = CreateFrame("Button", "EmberforgeLogRow" .. index, recent)
    row:SetWidth(WIDTH - 60)
    row:SetHeight(16)
    row:SetPoint("TOPLEFT", 14, -12 - 16 * index)
    row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
    row.name = Text(row, 12, { 1, 1, 1 })
    row.name:SetPoint("LEFT", 2, 0)
    row.name:SetWidth(200)
    row.name:SetJustifyH("LEFT")
    row.info = Text(row, 11, DIM)
    row.info:SetPoint("RIGHT", -2, 0)
    row:SetScript("OnClick", function(self)
        if self.log then
            StaticPopup_Show("EMBERFORGE_LOG_RENAME", self.log.title, nil, self.log)
        end
    end)
    row:SetScript("OnEnter", function(self)
        if not self.log then
            return
        end
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:AddLine(self.log.title)
        GameTooltip:AddLine(KINDS[self.log.kind] or "Log", 1, 1, 1)
        GameTooltip:AddLine("Click to rename it. See it on the website: " .. SITE, 0.6, 0.6, 0.6, true)
        GameTooltip:Show()
    end)
    row:SetScript("OnLeave", function() GameTooltip:Hide() end)
    rows[index] = row
end
local site = Text(recent, 11, SUBTEXT)
site:SetPoint("BOTTOMLEFT", 16, 10)
site:SetText("See them on the website: |cffffd100" .. SITE .. "|r")

StaticPopupDialogs["EMBERFORGE_LOG_RENAME"] = {
    text = "Rename \"%s\":",
    button1 = ACCEPT,
    button2 = CANCEL,
    hasEditBox = 1,
    maxLetters = 48,
    OnShow = function(self, log)
        local box = _G[self:GetName() .. "EditBox"]
        box:SetText(log and log.title or "")
        box:HighlightText()
        box:SetFocus()
    end,
    OnAccept = function(self, log)
        local text = _G[self:GetName() .. "EditBox"]:GetText() or ""
        if log and strtrim(text) ~= "" then
            Send("RENAME," .. log.id .. "," .. text)
        end
    end,
    EditBoxOnEnterPressed = function(self)
        local dialog = self:GetParent()
        StaticPopupDialogs["EMBERFORGE_LOG_RENAME"].OnAccept(dialog, dialog.data)
        dialog:Hide()
    end,
    EditBoxOnEscapePressed = function(self) self:GetParent():Hide() end,
    timeout = 0,
    whileDead = true,
    hideOnEscape = true,
}

-- The marker: a red dot and "Logging" under the minimap (shift-drag moves it); a click opens the window.
local marker = CreateFrame("Button", "EmberforgeLogMarker", UIParent)
marker:SetWidth(96)
marker:SetHeight(20)
marker:SetMovable(true)
marker:SetClampedToScreen(true)
marker:RegisterForDrag("LeftButton")
marker:SetFrameStrata("MEDIUM")
local dot = marker:CreateTexture(nil, "ARTWORK")
dot:SetTexture("Interface\\COMMON\\Indicator-Red")
dot:SetWidth(16)
dot:SetHeight(16)
dot:SetPoint("LEFT", 2, 0)
local markerLabel = marker:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
markerLabel:SetPoint("LEFT", dot, "RIGHT", 2, 0)
markerLabel:SetText("Logging")
marker:Hide()

local function PlaceMarker()
    marker:ClearAllPoints()
    local at = EmberforgeLogDB.point
    if at then
        marker:SetPoint(at[1], UIParent, at[2], at[3], at[4])
    else
        marker:SetPoint("TOP", Minimap, "BOTTOM", 0, -18)
    end
end

marker:SetScript("OnDragStart", function(self)
    if IsShiftKeyDown() then
        self:StartMoving()
    end
end)
marker:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing()
    local point, _, relative, x, y = self:GetPoint()
    EmberforgeLogDB.point = { point, relative, x, y }
end)
marker:SetScript("OnClick", function()
    if frame:IsShown() then
        frame:Hide()
    else
        frame:Show()
    end
end)
Tooltip(marker, "Emberforge Log", "Your fights, and your group's, are being recorded. Click to open the log window. "
    .. "Shift-drag to move.")

local function ShowMarker()
    return EmberforgeLogDB.hideMarker ~= true
end

markerCheck:SetScript("OnClick", function(self)
    EmberforgeLogDB.hideMarker = not self:GetChecked()
    frame.Refresh()
end)

-- Refresh ---------------------------------------------------------------------------------------------------------

function frame.Refresh()
    if state.on and ShowMarker() then
        PlaceMarker()
        marker:Show()
    else
        marker:Hide()
    end
    markerCheck:SetChecked(ShowMarker())
    for index, radio in ipairs(radios) do
        radio:SetChecked(state.mode == index - 1)
    end

    toggle.label:SetText(state.on and "Stop logging" or "Start logging")
    saveNow:SetEnabled(state.recording)
    if state.recording then
        statusDot:SetTexture("Interface\\COMMON\\Indicator-Green")
        statusText:SetText("Recording")
        statusText:SetTextColor(unpack(GREEN))
        statusTitle:SetText(state.title)
        local seconds = state.seconds + (GetTime() - state.at)
        statusDetail:SetText(Plural(state.fights, "fight", "fights") .. (state.open and " (one going on)" or "")
            .. "  ·  " .. Clock(seconds) .. "  ·  " .. Plural(state.heroes, "Hero", "Heroes") .. "  ·  "
            .. state.kb .. " KB")
    elseif state.on then
        statusDot:SetTexture("Interface\\COMMON\\Indicator-Yellow")
        statusText:SetText("On")
        statusText:SetTextColor(unpack(GOLD))
        statusTitle:SetText(state.mode == 0 and "Starting..." or ("On, " .. WAITING[state.mode + 1] .. "."))
        statusDetail:SetText("Recording starts on its own " .. (state.mode == 0 and "in a moment."
            or "when you get there."))
    else
        statusDot:SetTexture("Interface\\COMMON\\Indicator-Gray")
        statusText:SetText("Not recording")
        statusText:SetTextColor(unpack(DIM))
        statusTitle:SetText("Start logging to record your fights.")
        statusDetail:SetText("Your group and everyone in your instance are recorded with you. It stays on, even "
            .. "after you log out, until you stop it.")
    end

    if not frame.editing then
        nameBox:SetText(state.named and state.title or "")
    end
    if state.recording then
        nameHint:SetText(state.named and "Names the log being recorded. Clear it for the usual title."
            or "Names the log being recorded (now \"" .. state.title .. "\").")
    else
        nameHint:SetText("Names your next log.")
    end

    for index, row in ipairs(rows) do
        local log = state.logs[index]
        row.log = log
        if log then
            row.name:SetText(log.title)
            row.info:SetText(date("%b %d %H:%M", log.started) .. "  ·  " .. Clock(log.seconds) .. "  ·  "
                .. Plural(log.fights, "fight", "fights"))
            row:Show()
        else
            row:Hide()
        end
    end
    if #state.logs == 0 then
        recentEmpty:Show()
    else
        recentEmpty:Hide()
    end
end

-- While open: the state every 3 sec (the clock ticks between), the list when asked for.
local poll, tick = 0, 0
frame:SetScript("OnShow", function()
    poll = 0
    Send("STATE")
    Send("LIST")
    frame.Refresh()
end)
frame:SetScript("OnUpdate", function(_, elapsed)
    poll, tick = poll + elapsed, tick + elapsed
    if poll >= 3 then
        poll = 0
        Send("STATE")
    end
    if frame.listIn then
        frame.listIn = frame.listIn - elapsed
        if frame.listIn <= 0 then
            frame.listIn = nil
            Send("LIST")
        end
    end
    if tick >= 1 then
        tick = 0
        if state.recording then
            frame.Refresh()
        end
    end
end)

-- Messages ----------------------------------------------------------------------------------------------------------

local function Split(message, count)
    -- The first `count` comma-separated fields, then the rest as one (a title may have commas).
    local fields, rest = {}, message
    for _ = 1, count do
        local value, after = rest:match("^([^,]*),(.*)$")
        if not value then
            fields[#fields + 1] = rest
            return fields
        end
        fields[#fields + 1] = value
        rest = after
    end
    fields[#fields + 1] = rest
    return fields
end

local function OnServerMessage(message)
    local kind = message:match("^(%u+)")
    if kind == "S" then
        local f = Split(message, 2)
        state.on = f[2] == "1"
        state.mode = tonumber(f[3]) or state.mode
    elseif kind == "R" then
        local f = Split(message, 8)
        state.recording = f[2] == "1"
        state.fights = tonumber(f[3]) or 0
        state.seconds = tonumber(f[4]) or 0
        state.heroes = tonumber(f[5]) or 0
        state.kb = tonumber(f[6]) or 0
        state.open = f[7] == "1"
        state.named = f[8] == "1"
        state.title = f[9] or ""
        state.at = GetTime()
    elseif kind == "L" then
        local f = Split(message, 6)
        state.listing[#state.listing + 1] = { id = tonumber(f[2]), started = tonumber(f[3]) or 0,
            seconds = tonumber(f[4]) or 0, fights = tonumber(f[5]) or 0, kind = tonumber(f[6]) or 0,
            title = f[7] or "" }
        return
    elseif kind == "LE" then
        state.logs, state.listing = state.listing, {}
    else
        return
    end
    frame.Refresh()
end

SLASH_EMBERFORGELOG1 = "/emberforge_log"
-- /emberforge_log opens the window; /eflog turns logging on or off. Either takes on, off, save or status.
local function Slash(text, toggles)
    text = strlower(strtrim(text or ""))
    if text == "on" then
        Send("ON")
    elseif text == "off" then
        Send("OFF")
    elseif text == "save" then
        Send("SAVE")
    elseif text == "status" then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff8000Emberforge Log|r is " .. (state.on and "|cff00ff00on|r" or
            "|cffff0000off|r") .. (state.recording and (": recording \"" .. state.title .. "\"") or "")
            .. ". See your logs at |cffffd100" .. SITE .. "|r.")
    elseif toggles then
        Send("TOGGLE")
    elseif frame:IsShown() then
        frame:Hide()
    else
        frame:Show()
    end
end
SlashCmdList.EMBERFORGELOG = function(text) Slash(text, false) end
SLASH_EMBERFORGELOGTOGGLE1 = "/eflog"
SlashCmdList.EMBERFORGELOGTOGGLE = function(text) Slash(text, true) end

local events = CreateFrame("Frame")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("CHAT_MSG_ADDON")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "PLAYER_ENTERING_WORLD" then
        Send("STATE")
    elseif prefix == PREFIX and message and sender == UnitName("player") then
        OnServerMessage(message)
    end
end)

EmberforgeLog = { IsOn = function() return state.on end, State = state, Frame = frame, Marker = marker,
    Refresh = frame.Refresh }

-- Minimap button: a scroll on the minimap's ring (drag it round; kept per character). Click opens the window,
-- right-click starts or stops logging. A red dot on it while logging.
do
    local button = CreateFrame("Button", "EmberforgeLogMinimapButton", Minimap)
    button:SetWidth(31)
    button:SetHeight(31)
    button:SetFrameStrata("MEDIUM")
    button:SetFrameLevel(8)
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button:RegisterForDrag("LeftButton")
    button:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
    local back = button:CreateTexture(nil, "BACKGROUND")
    back:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
    back:SetWidth(20)
    back:SetHeight(20)
    back:SetPoint("TOPLEFT", 7, -5)
    local icon = button:CreateTexture(nil, "ARTWORK")
    icon:SetTexture("Interface\\Icons\\INV_Scroll_03")
    icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    icon:SetWidth(18)
    icon:SetHeight(18)
    icon:SetPoint("TOPLEFT", 7, -6)
    local border = button:CreateTexture(nil, "OVERLAY")
    border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
    border:SetWidth(53)
    border:SetHeight(53)
    border:SetPoint("TOPLEFT")
    local live = button:CreateTexture(nil, "OVERLAY")
    live:SetTexture("Interface\\COMMON\\Indicator-Red")
    live:SetWidth(12)
    live:SetHeight(12)
    live:SetPoint("BOTTOMRIGHT", -3, 4)
    live:Hide()

    local function Place()
        local angle = EmberforgeLogDB.minimapAngle or math.rad(235)
        button:ClearAllPoints()
        button:SetPoint("CENTER", Minimap, "CENTER", 80 * math.cos(angle), 80 * math.sin(angle))
    end
    local function Drag()
        local x, y = GetCursorPosition()
        local scale = Minimap:GetEffectiveScale()
        local cx, cy = Minimap:GetCenter()
        EmberforgeLogDB.minimapAngle = math.atan2(y / scale - cy, x / scale - cx)
        Place()
    end
    button:SetScript("OnDragStart", function(self) self:SetScript("OnUpdate", Drag) end)
    button:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
    button:SetScript("OnClick", function(_, mouse)
        if mouse == "RightButton" then
            Send(state.on and "OFF" or "ON")
        elseif frame:IsShown() then
            frame:Hide()
        else
            frame:Show()
        end
    end)
    button:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
        GameTooltip:AddLine("Emberforge Log")
        GameTooltip:AddLine(state.on and "Logging is on." or "Logging is off.", 1, 1, 1)
        GameTooltip:AddLine("Click: open the log window", 0.7, 0.7, 0.7)
        GameTooltip:AddLine(state.on and "Right-click: stop logging" or "Right-click: start logging", 0.7, 0.7, 0.7)
        GameTooltip:AddLine("Drag: move this button", 0.7, 0.7, 0.7)
        GameTooltip:Show()
    end)
    button:SetScript("OnLeave", function() GameTooltip:Hide() end)
    button:SetScript("OnEvent", Place)
    button:RegisterEvent("PLAYER_LOGIN")
    Place()

    -- The red dot follows the window's refresh (logging turned on or off).
    local refresh = frame.Refresh
    function frame.Refresh(...)
        if state.on then
            live:Show()
        else
            live:Hide()
        end
        return refresh(...)
    end
end
