-- Offline test for Emberforge_Meter: loads the addon against a mocked WoW 3.3.5 API and feeds it combat log events
-- (the 3.3.5a layout: no hideCaster, no raid flags). Run: lua5.1 meter_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Meter/"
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
    local widget = setmetatable({ shown = true, scripts = {}, events = {}, text = "", name = name, width = 0,
        height = 0 }, Widget)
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
function Widget:GetScript(event) return self.scripts[event] end
function Widget:RegisterEvent(event) self.events[event] = true end
function Widget:Show() self.shown = true end
function Widget:Hide() self.shown = false end
function Widget:IsShown() return self.shown end
function Widget:SetText(text) self.text = text end
function Widget:GetText() return self.text end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetWidth(width) self.width = width end
function Widget:SetHeight(height) self.height = height end
function Widget:GetWidth() return self.width end
function Widget:GetHeight() return self.height end
function Widget:GetFrameLevel() return 1 end
function Widget:SetValue(value) self.value = value end
function Widget:SetStatusBarColor(r, g, b) self.color = { r, g, b } end
function Widget:GetPoint() return "BOTTOMRIGHT", nil, "BOTTOMRIGHT", -50, 200 end
function Widget:Click(mouse) self.scripts.OnClick(self, mouse or "LeftButton") end

function CreateFrame(_, name) return NewWidget(name) end
UIParent = NewWidget()
GameTooltip = NewWidget()
local tooltip = {}
function GameTooltip:AddLine(text) tooltip[#tooltip + 1] = text end
function GameTooltip:AddDoubleLine(left, right) tooltip[#tooltip + 1] = left .. " = " .. tostring(right) end
function GameTooltip:SetOwner() tooltip = {} end
UISpecialFrames = {}
tinsert = table.insert
ACCEPT, CANCEL = "Accept", "Cancel"
StaticPopupDialogs = {}
local popup
function StaticPopup_Show(which) popup = which end
local menuItems
function EasyMenu(items) menuItems = items end
local chat = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) chat[#chat + 1] = text end }
local said = {}
function SendChatMessage(text, channel, _, target) said[#said + 1] = { text, channel, target } end
strlower = string.lower
function strtrim(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
SlashCmdList = {}
local now = 100
function GetTime() return now end
local icons = { [90001] = "Interface\\Icons\\Ability_PhantomStrike", [1752] = "Interface\\Icons\\Ability_Rogue_Strike" }
function GetSpellInfo(id) return "Spell " .. id, "", icons[id] end

-- bit.band for plain Lua 5.1.
bit = { band = function(a, b)
    local result, place = 0, 1
    while a > 0 and b > 0 do
        if a % 2 == 1 and b % 2 == 1 then
            result = result + place
        end
        a, b, place = math.floor(a / 2), math.floor(b / 2), place * 2
    end
    return result
end }

-- The group: Syrei (you), Kaelith in the party with a pet wolf.
local units = { player = { "0x01", "Syrei" }, party1 = { "0x02", "Kaelith" }, partypet1 = { "0xF14001", "Ashpaw" } }
local combat = {}
function UnitGUID(unit) return units[unit] and units[unit][1] end
function UnitName(unit) return units[unit] and units[unit][2] end
function UnitAffectingCombat(unit) return combat[unit] end
function UnitIsPlayer() return true end
function GetNumPartyMembers() return 1 end
function GetNumRaidMembers() return 0 end
function IsInGuild() return true end
local mouseOver = true
function MouseIsOver() return mouseOver end

dofile(DIR .. "Emberforge_Meter.lua")
dofile(DIR .. "Window.lua")
local M = EmberforgeMeter
-- The meter's own tooltip records like GameTooltip.
EmberforgeMeterTooltip.AddLine, EmberforgeMeterTooltip.AddDoubleLine = GameTooltip.AddLine, GameTooltip.AddDoubleLine
EmberforgeMeterTooltip.SetOwner = GameTooltip.SetOwner
-- Row texts carry colour codes (the rank and the bracket muted); the checks read the words.
local function plain(text) return (text:gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")) end
local loader
for _, f in ipairs(frames) do
    if f.events.PLAYER_LOGIN then
        loader = f
    end
end
M.events.scripts.OnEvent(M.events, "PLAYER_ENTERING_WORLD")
loader.scripts.OnEvent(loader, "PLAYER_LOGIN")

-- Flags: you (mine, player), party player, party pet, a hostile NPC, a pet with no known owner, a stranger.
local ME, PARTY, PARTY_PET, ENEMY, MY_TOTEM, STRANGER = 0x511, 0x512, 0x1112, 0xa48, 0x2111, 0x548
local function log(event, srcGUID, srcName, srcFlags, dstGUID, dstName, dstFlags, ...)
    M.events.scripts.OnEvent(M.events, "COMBAT_LOG_EVENT_UNFILTERED", now, event, srcGUID, srcName, srcFlags, dstGUID,
        dstName, dstFlags, ...)
end
local function spell(srcGUID, srcName, srcFlags, dstName, id, name, school, amount, critical)
    log("SPELL_DAMAGE", srcGUID, srcName, srcFlags, "0xF13001", dstName, ENEMY, id, name, school, amount, 0, school,
        0, 0, 0, critical)
end
local function swing(srcGUID, srcName, srcFlags, dstName, amount, critical)
    log("SWING_DAMAGE", srcGUID, srcName, srcFlags, "0xF13001", dstName, ENEMY, amount, 0, 1, 0, 0, 0, critical)
end
local function tick(seconds)
    now = now + seconds
    M.events.scripts.OnUpdate(M.events, seconds)
    EmberforgeMeterFrame.scripts.OnUpdate(EmberforgeMeterFrame, seconds)
end

-- Format helpers.
check(M.Abbrev(950) == "950" and M.Abbrev(1500) == "1.5K" and M.Abbrev(12345) == "12.3K", "abbreviations, K")
check(M.Abbrev(1310000) == "1.31M" and M.Abbrev(2050000000) == "2.05B", "abbreviations, M and B")
check(M.Clock(102) == "1:42" and M.Clock(3725) == "1:02:05", "clock")
check(SLASH_EMBERFORGEMETER1 == "/meters" and SLASH_EMBERFORGEMETER2 == nil, "the slash command is /meters")
check(EmberforgeMeterFrame.shown, "shown at first login")
check(M.view.visible == 8, "a fresh window fits 8 rows, no space left under them")

-- Out of combat, healing counts for nothing and starts no fight.
log("SPELL_HEAL", "0x01", "Syrei", ME, "0x01", "Syrei", ME, 2061, "Flash Heal", 2, 500, 0, 0, nil)
check(not M.Live() and M.Segment(0) == nil, "healing alone starts no fight")

-- A fight: your rune spell and melee, Kaelith's spell, the wolf's claw, a totem of yours.
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 1000, nil)
check(M.Live(), "hostile damage starts a fight")
tick(1)
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 3000, 1)
tick(1)
swing("0x01", "Syrei", ME, "Hogger", 520)
spell("0x02", "Kaelith", PARTY, "Hogger", 1752, "Sinister Strike", 1, 2000)
swing("0xF14001", "Ashpaw", PARTY_PET, "Hogger", 700)
spell("0xF14001", "Ashpaw", PARTY_PET, "Hogger", 16827, "Claw", 1, 300)
spell("0xF15001", "Searing Totem", MY_TOTEM, "Riverpaw Gnoll", 3606, "Attack", 4, 400)
log("SPELL_MISSED", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 90001, "Phantom Strike", 32, "DODGE")
tick(1)
local fight = M.Segment(0)
local syrei, kaelith = fight.actors["0x01"], fight.actors["0x02"]
check(syrei.damage == 4920, "your damage: spells, melee and your totem (" .. syrei.damage .. ")")
check(kaelith.damage == 3000, "the wolf's damage counts for Kaelith (" .. kaelith.damage .. ")")
check(fight.actors["0xF14001"] == nil, "the pet has no row of its own")
local strike = syrei.spells[""][90001]
check(strike.total == 4000 and strike.hits == 2 and strike.crits == 1 and strike.min == 1000 and strike.max == 3000,
    "Phantom Strike: total, hits, crits, min and max")
check(strike.missed and strike.missed.DODGE == 1, "a dodge is counted")
check(strike.icon == icons[90001], "the ability's icon")
check(kaelith.spells.Ashpaw[0].label == "Melee (Ashpaw)" and kaelith.spells.Ashpaw[16827].label == "Claw (Ashpaw)",
    "pet abilities read \"Spell (Pet name)\"")
check(syrei.spells["Searing Totem"][3606].label == "Attack (Searing Totem)", "your own totem counts for you")

-- Summons: a guardian summoned by Kaelith counts for Kaelith; the guardian's own summon too.
log("SPELL_SUMMON", "0x02", "Kaelith", PARTY, "0xF16001", "Spirit Wolf", 0x2112, 51533, "Feral Spirit", 8)
log("SPELL_SUMMON", "0xF16001", "Spirit Wolf", 0x2112, "0xF16002", "Wolf Pup", 0x2112, 1, "Summon", 1)
swing("0xF16002", "Wolf Pup", 0x2112, "Hogger", 100)
check(kaelith.damage == 3100 and kaelith.spells["Wolf Pup"], "a summon's summon counts for its owner")

-- Strangers and unowned party pets count for nothing; nor does damage to the group as damage done.
spell("0x09", "Stranger", STRANGER, "Hogger", 133, "Fireball", 4, 9999)
swing("0xF19001", "Lost Cat", 0x1112, "Hogger", 9999)
check(fight.actors["0x09"] == nil and syrei.damage == 4920 and kaelith.damage == 3100, "outsiders are not counted")

-- Damage taken: what hit you, by source and ability.
log("SWING_DAMAGE", "0xF13001", "Hogger", ENEMY, "0x01", "Syrei", ME, 800, 0, 1, 0, 0, 0, nil)
log("SPELL_DAMAGE", "0xF13001", "Hogger", ENEMY, "0x01", "Syrei", ME, 6016, "Pummel", 1, 200, 0, 1, 0, 0, 0, nil)
log("SWING_MISSED", "0xF13001", "Hogger", ENEMY, "0x01", "Syrei", ME, "PARRY")
check(syrei.taken == 1000 and syrei.takenFrom.Hogger[0].label == "Melee (Hogger)"
    and syrei.takenFrom.Hogger[0].missed.PARRY == 1, "damage taken, by who hit you")

-- Healing: effective only, overhealing apart.
log("SPELL_HEAL", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 48782, "Holy Light", 2, 1000, 300, 0, 1)
check(kaelith.healing == 700 and kaelith.overheal == 300 and kaelith.heals[""][48782].crits == 1,
    "healing excludes overhealing")
check(M.overall.actors["0x02"].healing == 700 and M.overall.total.damage == 8020, "Overall adds up the same")

-- Sorting and the rows: Damage Done.
tick(0.3)
local row1, row2 = EmberforgeMeterRow1, EmberforgeMeterRow2
check(plain(row1.left.text) == "1. Syrei" and plain(row2.left.text) == "2. Kaelith", "ranked by damage")
check(plain(row1.right.text) == "4.9K (2.5K, 61.3%)", "row text: total (per second, percent): " .. row1.right.text)
check(row1.left.text:find("^|c%x+1%.|r Syrei") and row1.right.text:find("^4%.9K |c%x+%(2%.5K"),
    "the rank and the bracket muted, name and total plain")
check(row1.bar.value == 1 and math.abs(row2.bar.value - 3100 / 4920) < 1e-6, "bars scale to the top row")
local selfR, selfG = M.Muted(M.SELF_COLOR[1], M.SELF_COLOR[2], M.SELF_COLOR[3], true)
check(row1.bar.color[1] == selfR and row1.bar.color[2] == selfG and selfR < M.SELF_COLOR[1],
    "your bar is a soft ember gold")
local c = M.NameColor("Kaelith")
check(row2.bar.color[1] == M.Muted(c[1], c[2], c[3]) and M.NameColor("Kaelith") == c and c ~= M.SELF_COLOR,
    "others: a stable colour")
check(row1.icon.texture == icons[90001], "the row's icon is the top ability's")
check(not EmberforgeMeterRow3.shown, "unused rows hidden")

-- DPS: by active time. Kaelith acted once (1 sec at the least): 3.1K a sec beats your 4.9K over 2 sec.
M.view.mode = 2
M.Refresh()
check(plain(row1.left.text) == "1. Kaelith" and plain(row1.right.text):match("^3%.1K %(3%.1K, "),
    "DPS mode sorts by per second")
-- Healing and Damage Taken.
M.view.mode = 3
M.Refresh()
check(plain(row1.left.text) == "1. Kaelith" and not row2.shown, "Healing Done lists healers")
M.view.mode = 4
M.Refresh()
check(plain(row1.left.text) == "1. Syrei" and row1.right.text:match("^1%.0K"), "Damage Taken")
M.view.mode = 1
M.Refresh()

-- Tooltip and breakdown.
row1.scripts.OnEnter(row1)
check(tooltip[1] == "Syrei" and tooltip[2]:find("Phantom Strike") and plain(tooltip[2]):find("4.0K %(81.3%%%)"),
    "row tooltip: the top abilities")
row1:Click()
check(EmberforgeMeterBreakdown.shown and plain(EmberforgeMeterSpell1.left.text) == "1. Phantom Strike",
    "a click opens the breakdown")
check(plain(EmberforgeMeterSpell2.left.text) == "2. Melee" and EmberforgeMeterSpell3.left.text:find("Searing Totem"),
    "abilities by total, pets named")
local sr, sg, sb = M.SchoolColor(32)
local r, g, b = M.Muted(sr, sg, sb)
check(EmberforgeMeterSpell1.bar.color[1] == r and EmberforgeMeterSpell1.bar.color[3] == b, "coloured by school")
EmberforgeMeterSpell1.scripts.OnEnter(EmberforgeMeterSpell1)
local text = table.concat(tooltip, "\n")
check(text:find("Hits = 2") and text:find("Crits = 1 %(50.0%%%)") and text:find("Dodges = 1 %(33.3%%%)")
    and text:find("Min / Max = 1.0K / 3.0K"), "ability tooltip: hits, crits, misses, min and max")

-- The fight ends once nobody in the group is in combat (and not in the first seconds after a hit).
combat.party1 = true
tick(3)
check(M.Live(), "still on while Kaelith fights")
combat.party1 = nil
tick(0.6)
check(not M.Live() and M.history[1] == fight and fight.name == "Hogger", "ends out of combat, named after Hogger")
check(math.abs(M.Duration(fight) - 3) < 1e-6, "lasts from the first hit to the last")
check(M.Segment(0) == fight and EmberforgeMeterRow1.shown, "the current fight stays shown")

-- A second fight; the first moves down. Overall keeps both.
tick(10)
spell("0x01", "Syrei", ME, "Riverpaw Gnoll", 90001, "Phantom Strike", 32, 500)
check(M.Live() and M.Segment(0) ~= fight and M.Segment(1) == fight, "a new fight; the last is now fight 1")
tick(3)
check(not M.Live() and M.history[1].name == "Riverpaw Gnoll" and M.history[2] == fight, "fights newest first")
check(M.overall.actors["0x01"].damage == 5420, "Overall adds every fight")
check(M.SegmentName(-1) == "Overall" and M.SegmentName(2) == "Hogger", "segment names")

-- Only the last 10 fights are kept.
for i = 1, 11 do
    tick(10)
    spell("0x01", "Syrei", ME, "Gnoll " .. i, 90001, "Phantom Strike", 32, 10)
    tick(3)
end
check(#M.history == 10 and M.history[1].name == "Gnoll 11" and M.history[10].name == "Gnoll 2", "the last 10 kept")

-- Entering combat with nothing hit is not kept.
M.events.scripts.OnEvent(M.events, "PLAYER_REGEN_DISABLED")
check(M.Live(), "entering combat starts a fight")
tick(3)
check(not M.Live() and M.history[1].name == "Gnoll 11" and M.Segment(0) == M.history[1], "an empty fight is dropped")

-- Segment menu: current, overall, then the fights with their length.
EmberforgeMeterTitle:Click("LeftButton")
check(menuItems[2].text == "Current fight" and menuItems[3].text == "Overall" and menuItems[4].text:find("Gnoll 11"),
    "the fight menu")
menuItems[3].func()
check(M.view.segment == -1 and EmberforgeMeterRow1.right.text:match("^5%.5K"), "Overall chosen")

-- Report: the top 10 to a channel, a heading first.
M.Report("PARTY")
check(said[1][2] == "PARTY" and said[1][1]:find("Damage Done, Overall") and said[2][1]:match("^1%. Syrei 5%.5K"),
    "report to party")
said = {}
M.Report("WHISPER", "Kaelith")
check(said[1][2] == "WHISPER" and said[1][3] == "Kaelith", "report as a whisper")

-- Slash: hide, show, lock, reset; kept in the saved settings.
SlashCmdList.EMBERFORGEMETER("hide")
check(not EmberforgeMeterFrame.shown and EmberforgeMeterDB.hidden == true, "/meters hide")
SlashCmdList.EMBERFORGEMETER("toggle")
check(EmberforgeMeterFrame.shown and EmberforgeMeterDB.hidden == false, "/meters toggle")
SlashCmdList.EMBERFORGEMETER("lock")
check(EmberforgeMeterDB.locked and not EmberforgeMeterGrip.shown, "/meters lock hides the grip")
SlashCmdList.EMBERFORGEMETER("unlock")
check(not EmberforgeMeterDB.locked and EmberforgeMeterGrip.shown, "/meters unlock")
mouseOver = false
EmberforgeMeterFrame.scripts.OnUpdate(EmberforgeMeterFrame, 0.3)
check(not EmberforgeMeterGrip.shown, "the grip shows only under the cursor")
mouseOver = true
EmberforgeMeterFrame.scripts.OnUpdate(EmberforgeMeterFrame, 0.3)
check(EmberforgeMeterGrip.shown, "and comes back under it")
SlashCmdList.EMBERFORGEMETER("what")
check(chat[#chat]:find("/meters show"), "help for anything else")
SlashCmdList.EMBERFORGEMETER("reset")
check(#M.history == 0 and M.Segment(0) == nil and M.overall.total.damage == 0 and not EmberforgeMeterRow1.shown,
    "/meters reset clears everything")
EmberforgeMeterTitle.scripts.OnDragStop(EmberforgeMeterTitle)
check(EmberforgeMeterDB.point and EmberforgeMeterDB.point[1] == "BOTTOMRIGHT", "remembers where it was moved")

-- Redraws are throttled: nothing drawn before a quarter second.
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 100)
EmberforgeMeterFrame.scripts.OnUpdate(EmberforgeMeterFrame, 0.1)
check(M.dirty, "no redraw within 0.25 sec")
EmberforgeMeterFrame.scripts.OnUpdate(EmberforgeMeterFrame, 0.2)
check(not M.dirty, "redrawn after")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
