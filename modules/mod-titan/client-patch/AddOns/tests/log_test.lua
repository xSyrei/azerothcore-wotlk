-- Offline test for Emberforge_Log: loads the addon against a mocked WoW 3.3.5 API and plays the window the way the
-- server drives it (see src/combat_log.cpp). Run: lua5.1 log_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Log/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- Mock widgets: any capitalized method is a no-op unless defined below; state the test reads is recorded.
local Widget = {}
Widget.__index = function(self, key)
    local method = rawget(Widget, key)
    if method then
        return method
    end
    if type(key) == "string" and key:match("^[A-Z]") then
        return function() end
    end
end
local frames = {}
local function NewWidget(name)
    local widget = setmetatable({ shown = true, scripts = {}, events = {}, text = "", name = name }, Widget)
    if name then
        _G[name] = widget
    end
    frames[#frames + 1] = widget
    return widget
end
function Widget:GetName() return self.name end
function Widget:CreateTexture() return NewWidget() end
function Widget:CreateFontString() return NewWidget() end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:RegisterEvent(event) self.events[event] = true end
function Widget:Show()
    local was = self.shown
    self.shown = true
    if not was and self.scripts.OnShow then
        self.scripts.OnShow(self)
    end
end
function Widget:Hide() self.shown = false end
function Widget:IsShown() return self.shown end
function Widget:SetText(text) self.text = text end
function Widget:GetText() return self.text end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetChecked(checked) self.checked = checked and true or false end
function Widget:GetChecked() return self.checked end
function Widget:GetPoint() return "CENTER", nil, "CENTER", 10, 20 end
function Widget:Click() self.scripts.OnClick(self) end

function CreateFrame(_, name) return NewWidget(name) end
UIParent = NewWidget()
Minimap = NewWidget()
GameTooltip = NewWidget()
UISpecialFrames = {}
tinsert = table.insert
ACCEPT, CANCEL = "Accept", "Cancel"
StaticPopupDialogs = {}
local popup
function StaticPopup_Show(which, text, _, data) popup = { which = which, text = text, data = data } end
local chat = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) chat[#chat + 1] = text end }
function UnitName() return "Brannoc" end
function IsShiftKeyDown() return false end
local now = 100
function GetTime() return now end
date = os.date
strlower = string.lower
function strtrim(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
local sent = {}
function SendAddonMessage(prefix, message, kind, target) sent[#sent + 1] = { prefix, message, kind, target } end
local function last() return sent[#sent] and sent[#sent][2] end
SlashCmdList = {}

dofile(DIR .. "Emberforge_Log.lua")
local events
for _, f in ipairs(frames) do
    if f.events.CHAT_MSG_ADDON then
        events = f
    end
end
local function server(message)
    events.scripts.OnEvent(events, "CHAT_MSG_ADDON", "EFLG", message, "WHISPER", "Brannoc")
end
local frame, marker = EmberforgeLogFrame, EmberforgeLogMarker

check(SLASH_EMBERFORGELOG1 == "/emberforge_log" and SLASH_EMBERFORGELOGTOGGLE1 == "/eflog", "slash commands")
check(not frame.shown and not marker.shown, "window and marker hidden at load")
events.scripts.OnEvent(events, "PLAYER_ENTERING_WORLD")
check(sent[1][1] == "EFLG" and sent[1][2] == "STATE" and sent[1][3] == "WHISPER" and sent[1][4] == "Brannoc",
    "asks the state on login")

-- /emberforge_log opens the window (state and list asked); /eflog toggles.
SlashCmdList.EMBERFORGELOG("")
check(frame.shown, "/emberforge_log opens the window")
check(sent[#sent - 1][2] == "STATE" and last() == "LIST", "opening asks the state and the list")
SlashCmdList.EMBERFORGELOGTOGGLE("")
check(last() == "TOGGLE", "/eflog toggles logging")
SlashCmdList.EMBERFORGELOGTOGGLE(" Save ")
check(last() == "SAVE", "/eflog save")

-- Off.
server("S,0,0")
server("R,0,0,0,0,0,0,0,")
check(EmberforgeLogToggle.label.text == "Start logging", "off: Start logging")
check(not EmberforgeLogSave.enabled, "off: Save log now greyed")
check(EmberforgeLogMode1.checked and not EmberforgeLogMode2.checked, "mode Everywhere checked")
EmberforgeLogToggle:Click()
check(last() == "ON", "Start logging sends ON")

-- On, recording, unnamed.
server("S,1,0")
server("R,1,3,95,2,40,1,0,The Firepit: waves 1-3")
check(marker.shown, "on: marker shown")
check(EmberforgeLogToggle.label.text == "Stop logging", "on: Stop logging")
check(EmberforgeLogSave.enabled, "recording: Save log now on")
check(EmberforgeLogName.text == "", "an unnamed log leaves the name box empty")
now = now + 10
frame.Refresh()
local detail
for _, f in ipairs(frames) do
    if type(f.text) == "string" and f.text:find("fights") and f.text:find("KB") then
        detail = f.text
    end
end
check(detail and detail:find("3 fights") and detail:find("1:45") and detail:find("2 Heroes") and detail:find("40 KB"),
    "status shows fights, a ticking clock, Heroes and size")
EmberforgeLogToggle:Click()
check(last() == "OFF", "Stop logging sends OFF")

-- Naming: Set name, Enter, and a name with commas.
EmberforgeLogName.text = "Wave 60 push, try 2"
EmberforgeLogSetName:Click()
check(last() == "NAME,Wave 60 push, try 2", "Set name sends the name")
server("R,1,3,95,2,40,1,1,Wave 60 push, try 2")
check(EmberforgeLogName.text == "Wave 60 push, try 2", "a named log fills the name box, commas and all")
EmberforgeLogName.scripts.OnEditFocusGained(EmberforgeLogName)
EmberforgeLogName.text = "typing"
server("R,1,4,99,2,41,0,1,Wave 60 push, try 2")
check(EmberforgeLogName.text == "typing", "the state does not overwrite the box while typing")
EmberforgeLogName.scripts.OnEnterPressed(EmberforgeLogName)
check(last() == "NAME,typing", "Enter sets the name")
EmberforgeLogName.scripts.OnEditFocusLost(EmberforgeLogName)

-- Save now: the list is asked for 2 sec later.
EmberforgeLogSave:Click()
check(last() == "SAVE", "Save log now sends SAVE")
frame.scripts.OnUpdate(frame, 1)
check(last() ~= "LIST", "not listed at once")
frame.scripts.OnUpdate(frame, 1.5)
check(last() == "LIST", "listed after the save is written")

-- Modes.
EmberforgeLogMode3:Click()
check(last() == "MODE,2" and EmberforgeLog.State.mode == 2 and EmberforgeLogMode3.checked
    and not EmberforgeLogMode1.checked, "Firepit only sends MODE,2")
server("S,1,2")
server("R,0,0,0,0,0,0,0,")
local waiting = false
for _, f in ipairs(frames) do
    if type(f.text) == "string" and f.text:find("waiting for the Firepit") then
        waiting = true
    end
end
check(waiting, "on but outside the Firepit: says it is waiting for it")

-- The list, and renaming.
server("L,42,1764700000,840,12,2,The Firepit: waves 1-12")
server("L,41,1764600000,300,3,1,Deadmines, again")
check(not EmberforgeLogRow1.shown or EmberforgeLogRow1.log == nil, "rows wait for the end of the list")
server("LE")
check(EmberforgeLogRow1.shown and EmberforgeLogRow1.name.text == "The Firepit: waves 1-12", "first log listed")
check(EmberforgeLogRow2.log.title == "Deadmines, again" and EmberforgeLogRow2.log.id == 41, "titles keep commas")
check(EmberforgeLogRow2.info.text:find("5:00") and EmberforgeLogRow2.info.text:find("3 fights"), "row details")
check(not EmberforgeLogRow3.shown, "unused rows hidden")
EmberforgeLogRow2:Click()
check(popup and popup.which == "EMBERFORGE_LOG_RENAME" and popup.data.id == 41, "clicking a log asks for a name")
local dialog = { GetName = function() return "StaticPopup1" end }
StaticPopup1EditBox = NewWidget()
StaticPopup1EditBox.text = "Deadmines clean run"
StaticPopupDialogs.EMBERFORGE_LOG_RENAME.OnAccept(dialog, popup.data)
check(last() == "RENAME,41,Deadmines clean run", "renaming sends RENAME")
StaticPopup1EditBox.text = "   "
local before = #sent
StaticPopupDialogs.EMBERFORGE_LOG_RENAME.OnAccept(dialog, popup.data)
check(#sent == before, "an empty name is not sent")

-- Marker: hidden by the option, click opens the window, dragging is remembered.
EmberforgeLogShowMarker.checked = false
EmberforgeLogShowMarker:Click()
check(not marker.shown and EmberforgeLogDB.hideMarker == true, "the marker can be hidden")
EmberforgeLogShowMarker.checked = true
EmberforgeLogShowMarker:Click()
check(marker.shown, "and shown again")
frame:Hide()
marker:Click()
check(frame.shown, "clicking the marker opens the window")
marker.scripts.OnDragStop(marker)
check(EmberforgeLogDB.point and EmberforgeLogDB.point[1] == "CENTER", "remembers where the marker was dragged")

-- Other players' messages are ignored; off hides the marker.
events.scripts.OnEvent(events, "CHAT_MSG_ADDON", "EFLG", "S,0,0", "WHISPER", "Someone")
check(EmberforgeLog.IsOn(), "ignores another player's message")
server("S,0,0")
check(not marker.shown and not EmberforgeLog.IsOn(), "off hides the marker")
SlashCmdList.EMBERFORGELOG("status")
check(chat[#chat]:find("off"), "status says off")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
