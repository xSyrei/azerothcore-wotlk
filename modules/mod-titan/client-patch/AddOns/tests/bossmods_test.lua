-- Offline test for Emberforge_BossMods: loads the addon against a mocked WoW 3.3.5 API and plays the bars and
-- warnings the way the server sends them (see src/firepit_raid.cpp). Run: lua5.1 bossmods_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_BossMods/"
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
local made = {}
local function NewWidget(name)
    local widget = setmetatable({ shown = true, scripts = {}, events = {}, text = "", name = name }, Widget)
    if name then
        _G[name] = widget
    end
    made[#made + 1] = widget
    return widget
end
function Widget:CreateTexture() return NewWidget() end
function Widget:CreateFontString() return NewWidget() end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:RegisterEvent(event) self.events[event] = true end
function Widget:Show() self.shown = true end
function Widget:Hide() self.shown = false end
function Widget:IsShown() return self.shown end
function Widget:SetText(text) self.text = text end
function Widget:GetStringHeight() return 12 end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetValue(value) self.value = value end
function Widget:SetMinMaxValues(low, high) self.min, self.max = low, high end
function Widget:SetStatusBarColor(r, g, b) self.color = { r, g, b } end
function Widget:SetPoint(...) self.point = { ... } end
function Widget:GetPoint() return "TOPLEFT", UIParent, "TOPLEFT", 50, -60 end
function Widget:EnableMouse(on) self.mouse = on end

function Widget:RegisterForClicks() end
function CreateFrame(_, name) return NewWidget(name) end
local sent = {}
function SendAddonMessage(prefix, message, channel, target) sent[#sent + 1] = { prefix, message, channel, target } end
function UnitName() return "Brannoc" end
UIParent = NewWidget()
local warnings = {}
RaidWarningFrame = NewWidget()
function RaidNotice_AddMessage(frame, text, colour) warnings[#warnings + 1] = { frame = frame, text = text,
    colour = colour } end
local sounds = {}
function PlaySound(sound) sounds[#sounds + 1] = sound end
local chat = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) chat[#chat + 1] = text end }
local now = 100
function GetTime() return now end
strlower = string.lower
function strtrim(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
SlashCmdList = {}

dofile(DIR .. "Emberforge_BossMods.lua")
local events
for _, f in ipairs(made) do
    if f.events.CHAT_MSG_ADDON then
        events = f
    end
end
local function server(message, prefix)
    events.scripts.OnEvent(events, "CHAT_MSG_ADDON", prefix or "EFBM", message, "WHISPER", "Brannoc")
end
local function tick(seconds)
    now = now + seconds
    events.scripts.OnUpdate(events, seconds)
end
local mod = EmberforgeBossMods
local bar = function(i) return _G["EmberforgeBossModsBar" .. i] end

check(SLASH_EMBERFORGEBOSSMODS1 == "/efbm", "slash command")
check(events.events.PLAYER_LOGIN, "places the bars on login")

-- Bars: shown soonest first, with their icon, label and time.
server("B~prison~20000~Bone Prison~Spell_Frost_Glacier")
server("B~chains~10000~Bone Chains~Spell_Shadow_ShadowWordDominate")
server("B~berserk~600000~Berserk~Spell_Shadow_UnholyFrenzy")
check(bar(1).shown and bar(1).label.text == "Bone Chains", "soonest bar at the top")
check(bar(1).icon.texture == "Interface\\Icons\\Spell_Shadow_ShadowWordDominate", "the bar's icon")
check(bar(2).label.text == "Bone Prison" and bar(3).label.text == "Berserk", "the others in order")
check(bar(1).time.text == "10" and bar(3).time.text == "10:00", "times shown")
check(bar(1).max == 10 and bar(1).value == 10, "a bar full at its start")
check(bar(1).color[1] > 0.9 and bar(1).color[2] > 0.5, "orange while not soon")

-- Under 5 seconds: red, tenths shown.
tick(6)
check(bar(1).time.text == "4.0" and bar(1).value == 4, "4 seconds left")
check(bar(1).color[2] < 0.2, "red under 5 seconds")

-- A bar sent again replaces it (a lockdown put off), and one run out is gone.
server("B~chains~15000~Bone Chains~Spell_Shadow_ShadowWordDominate")
check(bar(1).label.text == "Bone Prison" and bar(2).label.text == "Bone Chains", "a bar sent again is replaced")
tick(15)
check(bar(1).label.text == "Berserk" and not bar(2).shown and not bar(3).shown, "bars run out")

-- X cancels one; E clears all.
server("B~grip~30000~Grip of the Ossuary~Spell_DeathKnight_Strangulate")
server("X~berserk")
check(bar(1).label.text == "Grip of the Ossuary" and not bar(2).shown, "X cancels a bar")
server("E")
check(not bar(1).shown and next(mod.bars()) == nil, "E clears every bar")

-- A bar with no icon gets the question mark.
server("B~odd~5000~Odd~")
check(bar(1).icon.texture == "Interface\\Icons\\INV_Misc_QuestionMark", "no icon: the question mark")
server("E")

-- Warnings: on screen in their colour, with the raid warning's sound.
server("W~Bone Prison on Brannoc - |cff60c8ffBREAK THEM OUT|r!~60c8ff")
local warning = warnings[#warnings]
check(warning and warning.frame == RaidWarningFrame, "a warning on the raid warning frame")
check(warning.text == "Bone Prison on Brannoc - |cff60c8ffBREAK THEM OUT|r!", "its text, colour codes kept")
check(math.abs(warning.colour.r - 0x60 / 255) < 1e-6 and math.abs(warning.colour.b - 1) < 1e-6, "its colour")
check(sounds[#sounds] == "RaidWarning", "its sound")
server("W~No colour~zz")
check(warnings[#warnings].colour.r == 1, "a bad colour falls back")

-- Other prefixes are not ours.
local before = #warnings
server("W~Not ours~ffffff", "EFLG")
check(#warnings == before, "other prefixes ignored")

-- /efbm.
SlashCmdList.EMBERFORGEBOSSMODS("move")
check(EmberforgeBossModsAnchor.mouse == true and EmberforgeBossModsAnchor.back.shown, "/efbm move unlocks")
EmberforgeBossModsAnchor.scripts.OnDragStop(EmberforgeBossModsAnchor)
check(EmberforgeBossModsDB.point and EmberforgeBossModsDB.point[4] == 50, "dragging saves the place")
SlashCmdList.EMBERFORGEBOSSMODS("move")
check(EmberforgeBossModsAnchor.mouse == false and not EmberforgeBossModsAnchor.back.shown, "/efbm move locks")
SlashCmdList.EMBERFORGEBOSSMODS("reset")
check(EmberforgeBossModsDB.point == nil, "/efbm reset forgets the place")
SlashCmdList.EMBERFORGEBOSSMODS("test")
check(bar(1).shown and bar(3).shown and warnings[#warnings].text:find("test"), "/efbm test shows bars and a warning")
SlashCmdList.EMBERFORGEBOSSMODS("")
check(chat[#chat]:find("/efbm move"), "/efbm alone explains itself")

-- Twelve bars at most.
server("E")
for i = 1, 14 do
    server("B~b" .. i .. "~" .. (i * 1000 + 10000) .. "~Bar " .. i .. "~")
end
check(bar(12).shown and (not bar(13) or not bar(13).shown), "twelve bars at most")

-- Status lines (Onyxia's tracker): shown above the bars in id order, replaced, removed, cleared with the rest.
server("E")
server("S~2~Marked: Ana to West")
server("S~1~Wave 105  |  Onyxia 74%")
check(EmberforgeBossModsStatus.shown and EmberforgeBossModsStatus.text.text
    == "Wave 105  |  Onyxia 74%\nMarked: Ana to West", "status lines in order")
server("S~2~Locked: the gates' lane")
check(EmberforgeBossModsStatus.text.text:find("Locked") and not EmberforgeBossModsStatus.text.text:find("Ana"),
    "a status line replaced")
server("Z~2")
check(EmberforgeBossModsStatus.text.text == "Wave 105  |  Onyxia 74%", "a status line removed")
server("E")
check(not EmberforgeBossModsStatus.shown and next(EmberforgeBossMods.lines()) == nil, "E clears the status lines")

-- The action button (Marrowgar's Break Free): shown with its time, pressed (a click or /efbm free) tells the server,
-- gone when pressed, when its time runs out, on H and on E.
local action = EmberforgeBossMods.action
server("A~4000~Break Free~Ability_Warrior_Revenge")
check(action.shown and action.label.text == "Break Free" and action.icon.texture:find("Ability_Warrior_Revenge"),
    "A shows the button")
tick(1)
check(action.left.text == "3.0", "the button counts down")
action.scripts.OnClick(action)
check(sent[#sent] and sent[#sent][1] == "EFFP" and sent[#sent][2] == "FREE" and sent[#sent][4] == "Brannoc"
    and not action.shown, "a click sends FREE and hides it")
local before = #sent
SlashCmdList.EMBERFORGEBOSSMODS("free")
check(#sent == before, "/efbm free does nothing with no button up")
server("A~2000~Break Free~Ability_Warrior_Revenge")
SlashCmdList.EMBERFORGEBOSSMODS("free")
check(#sent == before + 1 and not action.shown, "/efbm free presses it")
server("A~2000~Break Free~")
tick(2.1)
check(not action.shown, "the button goes when its time runs out")
server("A~5000~Break Free~")
server("H")
check(not action.shown, "H hides it")
server("A~5000~Break Free~")
server("E")
check(not action.shown, "E hides it")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
