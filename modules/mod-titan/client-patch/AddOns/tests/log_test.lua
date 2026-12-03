-- Offline test for Emberforge_Log: loads the addon against a mocked WoW 3.3.5 API and plays the server's answers
-- (see src/combat_log.cpp). Run: lua5.1 log_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Log/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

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
local function NewWidget(name)
    local widget = setmetatable({ shown = true, scripts = {}, events = {} }, Widget)
    if name then
        _G[name] = widget
    end
    return widget
end
function Widget:CreateTexture() return NewWidget() end
function Widget:CreateFontString() return NewWidget() end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:RegisterEvent(event) self.events[event] = true end
function Widget:Show() self.shown = true end
function Widget:Hide() self.shown = false end
function Widget:IsShown() return self.shown end
function Widget:GetPoint() return "CENTER", nil, "CENTER", 10, 20 end

local frames = {}
function CreateFrame(_, name)
    local f = NewWidget(name)
    frames[#frames + 1] = f
    return f
end
UIParent = NewWidget()
Minimap = NewWidget()
GameTooltip = NewWidget()
local chat = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) chat[#chat + 1] = text end }
function UnitName() return "Syrei" end
function IsShiftKeyDown() return false end
strlower = string.lower
function strtrim(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
local sent = {}
function SendAddonMessage(prefix, message, kind, target) sent[#sent + 1] = { prefix, message, kind, target } end
SlashCmdList = {}

dofile(DIR .. "Emberforge_Log.lua")
local events
for _, f in ipairs(frames) do
    if f.events.CHAT_MSG_ADDON then
        events = f
    end
end
local function fire(...) events.scripts.OnEvent(events, ...) end

check(SLASH_EMBERFORGELOG1 == "/emberforge_log" and SLASH_EMBERFORGELOG2 == "/eflog", "slash commands registered")
check(not EmberforgeLogMarker.shown, "marker hidden until the server says logging is on")
fire("PLAYER_ENTERING_WORLD")
check(sent[1] and sent[1][1] == "EFLG" and sent[1][2] == "STATE" and sent[1][3] == "WHISPER", "asks the state on login")
SlashCmdList.EMBERFORGELOG("")
check(sent[2][2] == "TOGGLE", "/emberforge_log toggles")
SlashCmdList.EMBERFORGELOG(" ON ")
check(sent[3][2] == "ON", "/eflog on")
SlashCmdList.EMBERFORGELOG("off")
check(sent[4][2] == "OFF", "/eflog off")
fire("CHAT_MSG_ADDON", "EFLG", "S,1", "WHISPER", "Someone")
check(not EmberforgeLogMarker.shown, "ignores another player's message")
fire("CHAT_MSG_ADDON", "EFLG", "S,1", "WHISPER", "Syrei")
check(EmberforgeLogMarker.shown and EmberforgeLog.IsOn(), "S,1 shows the marker")
SlashCmdList.EMBERFORGELOG("status")
check(chat[#chat]:find("on") ~= nil, "status says on")
EmberforgeLogMarker.scripts.OnDragStop(EmberforgeLogMarker)
check(EmberforgeLogDB.point and EmberforgeLogDB.point[1] == "CENTER", "remembers where it was dragged")
fire("CHAT_MSG_ADDON", "EFLG", "S,0", "WHISPER", "Syrei")
check(not EmberforgeLogMarker.shown and not EmberforgeLog.IsOn(), "S,0 hides it")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
