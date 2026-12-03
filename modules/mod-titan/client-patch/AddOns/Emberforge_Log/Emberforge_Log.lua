-- Emberforge Log: /emberforge_log (or /eflog) turns combat logging on or off for this character. The server records
-- the fights (src/combat_log.cpp) and the website shows them (Account, Combat Logs). It stays on across logins until
-- turned off; a small marker under the minimap shows it is on.
-- Addon messages, prefix EFLG: to the server ON, OFF, TOGGLE, STATE; from the server S,<0|1>.
local PREFIX = "EFLG"
local SITE = "projectemberforge.com/logs"

EmberforgeLogDB = EmberforgeLogDB or {}
local on = false

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

-- The marker: a red dot and "Logging", draggable (shift-drag), click for where to see the logs.
local marker = CreateFrame("Button", "EmberforgeLogMarker", UIParent)
marker:SetSize(96, 20)
marker:SetMovable(true)
marker:SetClampedToScreen(true)
marker:RegisterForDrag("LeftButton")
marker:SetFrameStrata("MEDIUM")
local dot = marker:CreateTexture(nil, "ARTWORK")
dot:SetTexture("Interface\\COMMON\\Indicator-Red")
dot:SetSize(16, 16)
dot:SetPoint("LEFT", 2, 0)
local label = marker:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
label:SetPoint("LEFT", dot, "RIGHT", 2, 0)
label:SetText("Logging")
marker:Hide()

local function Place()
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
    DEFAULT_CHAT_FRAME:AddMessage("|cffff8000Emberforge Log|r is on. See your fights at |cffffd100" .. SITE
        .. "|r. Type /emberforge_log to stop.")
end)
marker:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
    GameTooltip:AddLine("Emberforge Log")
    GameTooltip:AddLine("Your fights, and your group's, are being recorded.", 1, 1, 1, true)
    GameTooltip:AddLine("See them on the website: " .. SITE, 1, 1, 1, true)
    GameTooltip:AddLine("/emberforge_log to stop. Shift-drag to move.", 0.6, 0.6, 0.6, true)
    GameTooltip:Show()
end)
marker:SetScript("OnLeave", function() GameTooltip:Hide() end)

local function SetOn(value)
    on = value
    if on then
        Place()
        marker:Show()
    else
        marker:Hide()
    end
end

SLASH_EMBERFORGELOG1 = "/emberforge_log"
SLASH_EMBERFORGELOG2 = "/eflog"
SlashCmdList.EMBERFORGELOG = function(text)
    text = strlower(strtrim(text or ""))
    if text == "on" then
        Send("ON")
    elseif text == "off" then
        Send("OFF")
    elseif text == "status" then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff8000Emberforge Log|r is " .. (on and "|cff00ff00on|r" or "|cffff0000off|r")
            .. ". See your logs at |cffffd100" .. SITE .. "|r.")
    else
        Send("TOGGLE")
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("CHAT_MSG_ADDON")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "PLAYER_ENTERING_WORLD" then
        Send("STATE")
    elseif prefix == PREFIX and message and sender == UnitName("player") then
        local state = message:match("^S,(%d)")
        if state then
            SetOn(state == "1")
        end
    end
end)

EmberforgeLog = { IsOn = function() return on end, Marker = marker }
