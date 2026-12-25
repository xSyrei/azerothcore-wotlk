-- Offline test for Emberforge_Meter: loads the addon (its .toc order) against a mocked WoW 3.3.5 API and feeds it
-- combat log events (the 3.3.5a layout: no hideCaster, no raid flags). Run: lua5.1 meter_test.lua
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
        height = 0, mouse = true }, Widget)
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
function Widget:GetStringWidth() return #(self.text or "") * 6 end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetWidth(width) self.width = width end
function Widget:SetHeight(height) self.height = height end
function Widget:GetWidth() return self.width end
function Widget:GetHeight() return self.height end
function Widget:SetFont(font, size, flags)
    self.font, self.fontSize, self.flags = font, size, flags
    return 1
end
function Widget:SetShadowColor(r, g, b, a) self.shadow = { r, g, b, a } end
function Widget:SetTextColor(r, g, b) self.textColor = { r, g, b } end
function Widget:SetStatusBarTexture(path) self.barTexture = path end
function Widget:SetVertexColor(r, g, b, a) self.vertex = { r, g, b, a } end
function Widget:GetFrameLevel() return 1 end
function Widget:SetValue(value) self.value = value end
function Widget:SetStatusBarColor(r, g, b, a) self.color = { r, g, b, a } end
function Widget:SetScale(scale) self.scale = scale end
function Widget:EnableMouse(on) self.mouse = on end
function Widget:Click(mouse) self.scripts.OnClick(self, mouse or "LeftButton") end
-- Points: a BOTTOMLEFT anchor is followed (to UIParent's corner or another frame's); else x0 and y0.
function Widget:SetPoint(point, rel, relPoint, x, y)
    if point == "BOTTOMLEFT" and relPoint == "BOTTOMLEFT" and type(x) == "number" then
        self.anchor, self.ox, self.oy = rel, x, y
    end
end
function Widget:ClearAllPoints() self.anchor = nil end
function Widget:GetLeft()
    if self.anchor then
        return (self.anchor == UIParent and 0 or self.anchor:GetLeft()) + self.ox
    end
    return self.x0
end
function Widget:GetBottom()
    if self.anchor then
        return (self.anchor == UIParent and 0 or self.anchor:GetBottom()) + self.oy
    end
    return self.y0
end
function Widget:GetPoint() return "BOTTOMRIGHT", nil, "BOTTOMRIGHT", -50, 200 end

function CreateFrame(_, name) return NewWidget(name) end
UIParent = NewWidget()
UIParent.width, UIParent.height = 1920, 1080
GameTooltip = NewWidget()
local tooltip = {}
function GameTooltip:AddLine(text) tooltip[#tooltip + 1] = text end
function GameTooltip:AddDoubleLine(left, right) tooltip[#tooltip + 1] = left .. " = " .. tostring(right) end
function GameTooltip:SetOwner() tooltip = {} end
UISpecialFrames = {}
tinsert = table.insert
YES, NO = "Yes", "No"
StaticPopupDialogs = {}
local popup
function StaticPopup_Show(which) popup = which end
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
local instance = { false, "none" }
function IsInInstance() return instance[1], instance[2] end
function GetInstanceInfo() return instance[3] end
function UnitHealth() return 0 end
function UnitHealthMax() return 100 end
local unitBuffs = { player = { { "Arcane Intellect", 42995 } } }
function UnitBuff(unit, i)
    local buff = unitBuffs[unit] and unitBuffs[unit][i]
    if buff then
        return buff[1], nil, nil, nil, nil, nil, nil, nil, nil, nil, buff[2]
    end
end
function SetPortraitTexture(texture, unit) texture.portrait = unit end
local keys = { shift = false, ctrl = false }
function IsShiftKeyDown() return keys.shift end
function IsControlKeyDown() return keys.ctrl end
function GetCursorPosition() return 500, 400 end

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
local mouseOver, over = true, {}
function MouseIsOver(frame)
    if over[frame] ~= nil then
        return over[frame]
    end
    return mouseOver
end

-- The add-on, in its .toc order.
local files = {}
for line in io.lines(DIR .. "Emberforge_Meter.toc") do
    if line:match("%.lua$") then
        files[#files + 1] = line
        dofile(DIR .. line)
    end
end
check(files[1] == "Emberforge_Meter.lua" and #files >= 6, "the .toc lists the split files (" .. #files .. ")")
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
local w1 = M.windows[1]
local frame1 = EmberforgeMeterWindow1

-- Flags: you (mine, player), party player, party pet, a hostile NPC, a pet with no known owner, a stranger.
local ME, PARTY, PARTY_PET, ENEMY, MY_TOTEM, STRANGER = 0x511, 0x512, 0x1112, 0xa48, 0x2111, 0x548
local OBJECT = 0x4048                      -- a hostile object (a void zone's trigger)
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
local function redraw()
    for _, window in ipairs(M.windows) do
        window.frame.scripts.OnUpdate(window.frame, 1)
    end
end
local function tick(seconds)
    now = now + seconds
    M.events.scripts.OnUpdate(M.events, seconds)
    frame1.scripts.OnUpdate(frame1, seconds)
end

-- Format helpers.
check(M.Abbrev(950) == "950" and M.Abbrev(1500) == "1.5K" and M.Abbrev(12345) == "12.3K", "abbreviations, K")
check(M.Abbrev(1310000) == "1.31M" and M.Abbrev(2050000000) == "2.05B", "abbreviations, M and B")
M.opts.numbers = "precise"
check(M.Abbrev(12345) == "12.35K" and M.Abbrev(1312000) == "1.312M", "precise numbers")
M.opts.numbers = "full"
check(M.Abbrev(1234567) == "1,234,567" and M.Abbrev(950) == "950", "full numbers")
M.opts.numbers = "short"
check(M.Clock(102) == "1:42" and M.Clock(3725) == "1:02:05", "clock")
check(SLASH_EMBERFORGEMETER1 == "/meters" and SLASH_EMBERFORGEMETER2 == nil, "the slash command is /meters")
check(frame1.shown and #M.db.windows == 1 and M.db.version == 3, "one window, shown at first login")
check(w1.visible == 8, "a fresh window fits 8 rows of 20 px")
check(w1.rows[1].height == 20 and w1.rows[1].left.fontSize == 13 and w1.title.fontSize == 13,
    "readable sizes: rows 20 px, text 13, title 13")
check(w1.title.height < w1.title.fontSize * 2 and w1.rows[1].left.height < 26,
    "the title and row texts are one line high: too long ends in ..., never wraps")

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
log("SPELL_DAMAGE", "0xF15001", "Searing Totem", MY_TOTEM, "0xF13002", "Riverpaw Gnoll", ENEMY, 3606, "Attack", 4,
    400, 0, 4, 0, 0, 0, nil)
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
check(strike.nTotal == 1000 and strike.cTotal == 3000 and strike.cMin == 3000 and strike.nMax == 1000,
    "normal and critical hits apart")
check(strike.missed and strike.missed.DODGE == 1, "a dodge is counted")
check(strike.icon == icons[90001], "the ability's icon")
check(kaelith.spells.Ashpaw[0].label == "Melee (Ashpaw)" and kaelith.spells.Ashpaw[16827].label == "Claw (Ashpaw)",
    "pet abilities read \"Spell (Pet name)\"")
check(syrei.spells["Searing Totem"][3606].label == "Attack (Searing Totem)", "your own totem counts for you")
check(syrei.dTargets.Hogger == 4520 and syrei.dTargets["Riverpaw Gnoll"] == 400, "damage done by target")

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
check(M.overall.actors["0x02"].healing == 700 and M.overall.actors["0x01"].damage + M.overall.actors["0x02"].damage
    == 8020, "Overall adds up the same")

-- Sorting and the rows: Damage Done.
tick(0.3)
local row1, row2 = EmberforgeMeterWindow1Row1, EmberforgeMeterWindow1Row2
check(plain(row1.left.text) == "1. Syrei" and plain(row2.left.text) == "2. Kaelith", "ranked by damage")
check(plain(row1.right.text) == "4.9K (2.5K, 61.3%)", "row text: total (per second, percent): " .. row1.right.text)
check(row1.left.text:find("^|c%x+1%.|r Syrei") and row1.right.text:find("^4%.9K |c%x+%(2%.5K"),
    "the rank and the bracket muted, name and total plain")
check(row1.bar.value == 1 and math.abs(row2.bar.value - 3100 / 4920) < 1e-6, "bars scale to the top row")
local function near(a, b) return math.abs(a - b) < 1e-6 end
local er, eg, eb, ea = M.BarColor(M.SELF_COLOR, M.db.bars)
check(near(row1.bar.color[1], er) and near(row1.bar.color[2], eg) and near(row1.bar.color[4], ea)
    and near(er, M.SELF_COLOR[1] * 0.6) and ea == 0.85, "your bar: ember gold, darkened to 60%, 85% opaque")
local c = M.NameColor("Kaelith")
check(near(row2.bar.color[1], M.BarColor(c, M.db.bars)) and M.NameColor("Kaelith") == c and c ~= M.SELF_COLOR,
    "others: a stable colour")
check(row1.left.font:find("BarlowSemiCondensed%-Regular") and row1.left.flags == "OUTLINE" and row1.left.shadow[4] > 0
    and row1.left.textColor[1] == 1, "row text: white Barlow, a thin outline and a shadow")
check(row1.icon.texture == icons[90001], "the row's icon is the top ability's")
check(not EmberforgeMeterWindow1Row3.shown, "unused rows hidden")
check(plain(w1.title.text) == "Damage Done  Current fight" and w1.clock.text == "0:03",
    "title: mode and fight on one line, the clock apart")

-- DPS: by active time. Kaelith acted once (1 sec at the least): 3.1K a sec beats your 4.9K over 2 sec.
w1:SetMode("dps")
check(plain(row1.left.text) == "1. Kaelith" and plain(row1.right.text):match("^3%.1K %(3%.1K, "),
    "DPS mode sorts by per second")
M.opts.timeMeasure = "fight"
w1:Refresh()
check(plain(row1.left.text) == "1. Syrei" and plain(row1.right.text):match("^1%.5K"),
    "time measure: fight time (4.9K over 3.3 sec)")
M.opts.timeMeasure = "active"
w1:SetMode("healing")
check(plain(row1.left.text) == "1. Kaelith" and not row2.shown, "Healing Done lists healers")
w1:SetMode("taken")
check(plain(row1.left.text) == "1. Syrei" and row1.right.text:match("^1%.0K"), "Damage Taken")
w1:SetMode("damage")

-- Tooltip and breakdown.
row1.scripts.OnEnter(row1)
local rowTip = M.rowTip
check(EmberforgeMeterRowTip.shown and rowTip.name.text == "Syrei" and rowTip.lines[1].label.text == "Phantom Strike"
    and plain(rowTip.lines[1].value.text) == "4.0K (81.3%)" and rowTip.sections[1].title == "Spells"
    and rowTip.sections[2].title == "Targets" and rowTip.sections[2].lines[1].label == "Hogger",
    "row tooltip: Spells (icon, name, amount and share), then Targets")
check(math.abs(rowTip.sections[1].lines[1].share - 4000 / 4920) < 1e-6 and rowTip.lines[1].icon.texture == icons[90001],
    "each line: its share as a faint bar, its icon")
row1:Click()
check(EmberforgeMeterBreakdown.shown and plain(EmberforgeMeterSpell1.left.text) == "1. Phantom Strike",
    "a click opens the breakdown")
check(plain(EmberforgeMeterSpell2.left.text) == "2. Melee" and EmberforgeMeterSpell3.left.text:find("Searing Totem"),
    "abilities by total, pets named")
local sr, sg, sb = M.SchoolBar(32)
local br, _, bb = M.BarColor({ sr, sg, sb }, M.db.bars)
check(near(EmberforgeMeterSpell1.bar.color[1], br) and near(EmberforgeMeterSpell1.bar.color[3], bb)
    and sr < M.SchoolColor(32), "coloured by school, a little deeper, then the Bars page's brightness")
check(M.bd.selected == strike and EmberforgeMeterSpell1.selected.shown, "the top ability is selected")
check(plain(EmberforgeMeterTarget1.left.text) == "1. Hogger" and plain(EmberforgeMeterTarget1.right.text)
    == "4.5K (91.9%)" and plain(EmberforgeMeterTarget2.left.text) == "2. Riverpaw Gnoll", "the targets section")
local detail = {}
for _, line in ipairs(M.bd.lines) do
    detail[#detail + 1] = line.header or (line.label .. " = " .. line.value)
end
detail = table.concat(detail, "\n")
check(detail:find("Hits = 2 of 3") and detail:find("Critical hits") and detail:find("Count = 1 %(50.0%%%)")
    and detail:find("Dodges = 1 %(33.3%%%)") and detail:find("Min / Max = 1.0K / 1.0K"),
    "the detail panel: hits, normal and critical hits, crit %, misses, min and max")
local g = M.DetailGrid({ { header = "A" }, { label = "a" }, { label = "b" }, { header = "B" }, { label = "c" },
    { header = "C" }, { label = "d" } }, {})
check(g[1].column == 0 and g[3].row == 2.4 and g[4].column == 1 and g[4].row == 0 and g[5].row == 1.4
    and g[6].column == 0 and math.abs(g[6].row - 4) < 1e-9 and math.abs(g[7].row - 5.4) < 1e-9,
    "the detail panel's sections: two a row, the next row under the taller")
EmberforgeMeterSpell2:Click()
check(M.bd.selected == syrei.spells[""][0] and EmberforgeMeterSpell2.selected.shown, "a click selects an ability")
check(EmberforgeMeterBreakdownTabauras and EmberforgeMeterBreakdownTabspells, "Spells and Auras tabs")

-- The other modes ---------------------------------------------------------------------------------------------------
combat.player = true                              -- keeps the fight on while the clock moves

-- Friendly fire: Kaelith's trap hits you.
log("SPELL_DAMAGE", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 13812, "Explosive Trap", 4, 150, 0, 4, 0, 0, 0,
    nil)
check(kaelith.friendly == 150 and kaelith.ffTargets.Syrei == 150 and kaelith.damage == 3100,
    "Friendly Fire: group members hit by group members")
-- Auras and void zones: a tick from Hogger, a hit from a fire patch (an object); Damage Taken By Spell: all of it.
log("SPELL_PERIODIC_DAMAGE", "0xF13001", "Hogger", ENEMY, "0x01", "Syrei", ME, 772, "Rend", 1, 50, 0, 1, 0, 0, 0,
    nil)
log("SPELL_DAMAGE", "0xF17001", "Fire Patch", OBJECT, "0x02", "Kaelith", PARTY, 300, "Flame Patch", 4, 70, 0, 4, 0,
    0, 0, nil)
check(fight.zones[772].taken == 50 and fight.zones[300].taken == 70 and fight.zones[300].hit.Kaelith == 70
    and fight.zones[6016] == nil, "Auras & Void Zones: ticks and ground effects, by spell")
check(fight.spells[6016].taken == 200 and fight.spells[0].taken == 800 and fight.spells[772].taken == 50
    and fight.spells[0].bySource.Hogger[0].total == 800, "Damage Taken By Spell: every spell, by source")
check(fight.zones[772].bySource.Hogger[772].ticks == 1, "periodic ticks counted")
-- Frags: killing blows.
log("PARTY_KILL", "0x01", "Syrei", ME, "0xF13002", "Riverpaw Gnoll", ENEMY)
check(syrei.frags == 1 and syrei.fragList[""]["Riverpaw Gnoll"].total == 1, "Frags: killing blows, by enemy")
-- Enemy Damage Taken.
check(fight.foes.Hogger.taken == 7620 and fight.foes.Hogger.from.Syrei == 4520 and fight.foes.Hogger.from.Kaelith
    == 3100 and fight.foes["Riverpaw Gnoll"].taken == 400, "Enemy Damage Taken: enemies, by who hit them")
-- Healing Taken and Enemy Healing Done.
check(syrei.healTaken == 700 and syrei.htSources.Kaelith == 700, "Healing Taken: by healer")
log("SPELL_HEAL", "0xF13001", "Hogger", ENEMY, "0xF13001", "Hogger", ENEMY, 8004, "Healing Wave", 8, 600, 100, 0,
    nil)
check(fight.foes.Hogger.healing == 500 and fight.actors["0xF13001"] == nil, "Enemy Healing Done")
-- Damage Prevented: Kaelith's shield on you takes a swing and part of a spell; an absorb with no known shield.
log("SPELL_AURA_APPLIED", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 48066, "Power Word: Shield", 2, "BUFF")
log("SWING_MISSED", "0xF13001", "Hogger", ENEMY, "0x01", "Syrei", ME, "ABSORB", 300)
log("SPELL_DAMAGE", "0xF13001", "Hogger", ENEMY, "0x01", "Syrei", ME, 6016, "Pummel", 1, 50, 0, 1, 0, 0, 100, nil)
tick(1)
log("SPELL_AURA_REMOVED", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 48066, "Power Word: Shield", 2, "BUFF")
log("SWING_MISSED", "0xF13001", "Hogger", ENEMY, "0x02", "Kaelith", PARTY, "ABSORB", 40)
log("SPELL_MISSED", "0xF13001", "Hogger", ENEMY, "0x02", "Kaelith", PARTY, 6016, "Pummel", 1, "RESIST", 25)
check(kaelith.prevented == 440 and kaelith.prevSpells[""][48066].total == 400 and kaelith.prevSpells[""].absorb.total
    == 40 and kaelith.prevTargets.Syrei == 400, "Damage Prevented: to the shield's caster, else \"Absorbs\"")
check(syrei.buffList[""][48066].total == 1 and syrei.buffList[""][48066].hits == 1, "the shield's uptime on you")
-- Heal Absorbed.
log("SPELL_HEAL", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 48782, "Holy Light", 2, 400, 0, 120, nil)
check(kaelith.healAbsorbed == 120 and kaelith.haSpells[""][48782].total == 120 and kaelith.haTargets.Syrei == 120,
    "Heal Absorbed: the absorbed part of heals")
-- Resources.
log("SPELL_ENERGIZE", "0x01", "Syrei", ME, "0x01", "Syrei", ME, 90002, "Rune Surge", 32, 25, 6)
log("SPELL_PERIODIC_ENERGIZE", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 57669, "Replenishment", 2, 120, 0)
log("SPELL_ENERGIZE", "0x01", "Syrei", ME, "0x01", "Syrei", ME, 1, "Odd Power", 1, 5, 9)
check(syrei.runic == 25 and syrei.mana == 120 and syrei.manaSpells.Kaelith[57669].total == 120
    and syrei.manaFrom.Kaelith == 120 and syrei.runicSpells[""][90002], "Resources: gained, by power and by spell")
-- CC breaks, interrupts, dispels, cooldowns.
log("SPELL_AURA_BROKEN_SPELL", "0x01", "Syrei", ME, "0xF13003", "Gnoll Mystic", ENEMY, 118, "Polymorph", 64, 90001,
    "Phantom Strike", 32, "DEBUFF")
log("SPELL_AURA_BROKEN", "0x02", "Kaelith", PARTY, "0xF13003", "Gnoll Mystic", ENEMY, 118, "Polymorph", 64, "DEBUFF")
check(syrei.ccBreaks == 1 and syrei.ccSpells["Phantom Strike"][118].label == "Polymorph (Phantom Strike)"
    and kaelith.ccSpells.Melee[118] and syrei.ccTargets["Gnoll Mystic"] == 1, "CC Breaks: by the spell that broke it")
log("SPELL_INTERRUPT", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 1766, "Kick", 1, 8004, "Healing Wave", 8)
check(syrei.interrupts == 1 and syrei.intSpells[""][1766].total == 1 and syrei.intWhat["Healing Wave"] == 1,
    "Interrupts: what interrupted and what was interrupted")
log("SPELL_DISPEL", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 988, "Dispel Magic", 2, 8122, "Psychic Scream",
    32, "DEBUFF")
log("SPELL_STOLEN", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 30449, "Spellsteal", 64, 1243, "Fortitude",
    2, "BUFF")
check(kaelith.dispels == 1 and kaelith.dispelWhat["Psychic Scream"] == 1 and syrei.dispels == 1,
    "Dispels: dispels and steals")
log("SPELL_CAST_SUCCESS", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 33206, "Pain Suppression", 2)
log("SPELL_CAST_SUCCESS", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 90001, "Phantom Strike", 32)
check(kaelith.cooldowns == 1 and kaelith.cdTargets.Syrei == 1 and syrei.cooldowns == nil,
    "Cooldowns: only the listed defensive and raid cooldowns")
-- Debuff uptime: your Sunder Armor on Hogger for 2 sec.
log("SPELL_AURA_APPLIED", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 7386, "Sunder Armor", 1, "DEBUFF")
tick(1)
log("SPELL_AURA_REFRESH", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 7386, "Sunder Armor", 1, "DEBUFF")
tick(1)
log("SPELL_AURA_REMOVED", "0x01", "Syrei", ME, "0xF13001", "Hogger", ENEMY, 7386, "Sunder Armor", 1, "DEBUFF")
check(syrei.debuffUp == 2 and syrei.debuffList[""][7386].total == 2 and syrei.debuffList[""][7386].hits == 1,
    "Debuff Uptime: kept on an enemy for 2 sec")
-- Deaths: Kaelith falls; the recap holds the hits before.
log("SPELL_DAMAGE", "0xF13001", "Hogger", ENEMY, "0x02", "Kaelith", PARTY, 12294, "Mortal Strike", 1, 5000, 4900, 1,
    0, 0, 0, 1)
local lastHit = now
log("UNIT_DIED", nil, nil, 0, "0x02", "Kaelith", PARTY)
local death = kaelith.deathList and kaelith.deathList[1]
check(kaelith.deaths == 1 and death and #death.events == 2 and death.events[1].label == "Flame Patch (Fire Patch)"
    and death.events[2].total == 5000 and death.events[2].hp == 0, "Deaths: the events before death, oldest first")
check(death and death.killer == "Mortal Strike (Hogger)" and death.time == now - 100, "the killing blow and when")
log("SPELL_RESURRECT", "0x01", "Syrei", ME, "0x02", "Kaelith", PARTY, 2006, "Resurrection", 2)
check(syrei.ress == 1 and syrei.ressTargets.Kaelith == 1, "Ress")

-- Every new mode as rows.
local function rows(key)
    w1:SetMode(key)
    local out = {}
    for i = 1, 3 do
        local row = w1.rows[i]
        if row.shown then
            out[#out + 1] = plain(row.left.text) .. " | " .. plain(row.right.text)
        end
    end
    return table.concat(out, " / ")
end
check(rows("friendly"):find("^1%. Kaelith | 150 %(%d+, 100%.0%%%)$"), "Friendly Fire rows: " .. rows("friendly"))
check(rows("frags") == "1. Syrei | 1 (100.0%)", "Frags rows: " .. rows("frags"))
check(rows("enemies"):find("^1%. Hogger | 7%.6K") and rows("enemies"):find("2%. Riverpaw Gnoll"),
    "Enemy Damage Taken rows: " .. rows("enemies"))
check(rows("zones"):find("^1%. Flame Patch | 70") and rows("zones"):find("2%. Rend | 50"),
    "Auras & Void Zones rows: " .. rows("zones"))
check(rows("spellsTaken"):find("^1%. Mortal Strike | 5%.0K"), "Damage Taken By Spell rows: " .. rows("spellsTaken"))
check(rows("healTaken"):find("^1%. Syrei | 1%.1K"), "Healing Taken rows: " .. rows("healTaken"))
check(rows("enemyHeal"):find("^1%. Hogger | 500"), "Enemy Healing Done rows")
check(rows("overheal"):find("^1%. Kaelith | 300"), "Overhealing rows")
check(rows("hps"):find("^1%. Kaelith"), "HPS rows")
check(rows("prevented"):find("^1%. Kaelith | 440"), "Damage Prevented rows")
check(rows("healAbsorbed"):find("^1%. Kaelith | 120"), "Heal Absorbed rows")
check(rows("mana"):find("^1%. Syrei | 120") and rows("runic"):find("^1%. Syrei | 25") and rows("rage") == "",
    "Resources rows, one mode a power")
check(rows("ccBreaks"):find("^1%. Kaelith | 1") or rows("ccBreaks"):find("^1%. Syrei | 1"), "CC Breaks rows")
check(rows("interrupts") == "1. Syrei | 1 (100.0%)", "Interrupts rows")
check(rows("dispels"):find("Kaelith | 1 %(50%.0%%%)"), "Dispels rows")
check(rows("cooldowns") == "1. Kaelith | 1 (100.0%)", "Cooldowns rows")
check(rows("ress") == "1. Syrei | 1 (100.0%)", "Ress rows")
check(rows("deaths"):find("^1%. Kaelith | 0:0%d %(Mortal Strike %(Hogger%)%)"), "Deaths rows: " .. rows("deaths"))
check(rows("debuffs") == "1. Syrei | 1 aura (" .. string.format("%.0f", 2 / (now - 100) * 100) .. "% avg)",
    "Debuff Uptime rows: " .. rows("debuffs"))
check(rows("buffs"):find("^1%. Syrei | 2 auras"), "Buff Uptime rows (a buff from before the fight, the shield)")
-- A death's tooltip: its recap.
w1:SetMode("deaths")
w1.rows[1].scripts.OnEnter(w1.rows[1])
local recap = M.rowTip.sections[1]
check(recap.title == "Last events" and #M.rowTip.sections == 1 and recap.lines[2].label == "Mortal Strike (Hogger)"
    and recap.lines[2].main:find("^%-%d%.%ds  %-5%.0K"), "the death tooltip: the recap")
w1.rows[1].scripts.OnLeave(w1.rows[1])
-- A death's breakdown lists its events.
w1.rows[1]:Click()
check(plain(EmberforgeMeterSpell2.left.text) == "2. Mortal Strike (Hogger)" and plain(EmberforgeMeterSpell2.right.text)
    :find("%-5%.0K %(0%%%)"), "the death breakdown: the recap, health after each")
-- Auras tab.
w1:SetMode("damage")
w1.rows[1]:Click()
EmberforgeMeterBreakdownTabauras:Click()
check(EmberforgeMeterSpell1.shown and plain(EmberforgeMeterSpell1.left.text):find("Arcane Intellect")
    and plain(EmberforgeMeterTarget1.left.text):find("Sunder Armor"), "Auras tab: buffs, then debuffs kept on enemies")
EmberforgeMeterBreakdownTabspells:Click()
EmberforgeMeterBreakdown:Hide()

-- The fight ends once nobody in the group is in combat (and not in the first seconds after a hit).
combat.player = nil
combat.party1 = true
tick(3)
check(M.Live(), "still on while Kaelith fights")
combat.party1 = nil
tick(0.6)
check(not M.Live() and M.history[1] == fight and fight.name == "Hogger", "ends out of combat, named after Hogger")
check(math.abs(M.Duration(fight) - (lastHit - 100)) < 1e-6, "lasts from the first hit to the last")
check(math.abs(syrei.buffList[""][42995].total - (lastHit - 100)) < 1e-6,
    "a buff up the whole fight: 100% uptime, folded at the end")
check(M.Segment(0) == fight and EmberforgeMeterWindow1Row1.shown, "the current fight stays shown")

-- A second fight; the first moves down. Overall keeps both.
tick(10)
spell("0x01", "Syrei", ME, "Riverpaw Gnoll", 90001, "Phantom Strike", 32, 500)
check(M.Live() and M.Segment(0) ~= fight and M.Segment(1) == fight, "a new fight; the last is now fight 1")
tick(3)
check(not M.Live() and M.history[1].name == "Riverpaw Gnoll" and M.history[2] == fight, "fights newest first")
check(M.overall.actors["0x01"].damage == 5420, "Overall adds every fight")
check(M.SegmentName(-1) == "Overall" and M.SegmentName(2) == "Hogger", "segment names")

-- Only the last 10 fights are kept (the General page's number).
for i = 1, 11 do
    tick(10)
    spell("0x01", "Syrei", ME, "Gnoll " .. i, 90001, "Phantom Strike", 32, 10)
    tick(3)
end
check(#M.history == 10 and M.history[1].name == "Gnoll 11" and M.history[10].name == "Gnoll 2", "the last 10 kept")

-- A buff whose removal was missed (out of range) is dropped when the next fight finds it gone.
log("SPELL_AURA_APPLIED", "0x02", "Kaelith", PARTY, "0x01", "Syrei", ME, 48161, "Power Word: Fortitude", 2, "BUFF")
tick(10)
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 10)
tick(1)
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 10)
tick(3)
check(M.Segment(0).actors["0x01"].buffList[""][48161] == nil and M.Segment(0).actors["0x01"].buffList[""][42995],
    "buffs checked against the unit at a fight's start")

-- Entering combat with nothing hit is not kept (the buffs seeded at its start do not count).
M.events.scripts.OnEvent(M.events, "PLAYER_REGEN_DISABLED")
check(M.Live(), "entering combat starts a fight")
tick(3)
check(not M.Live() and M.history[1].name == "Hogger" and M.Segment(0) == M.history[1], "an empty fight is dropped")

-- Hover menus ---------------------------------------------------------------------------------------------------
mouseOver = false
local modeButton = w1.modeButton
over[modeButton] = true
modeButton.scripts.OnEnter(modeButton)
local menu1 = EmberforgeMeterMenu1
check(menu1 and menu1.shown and EmberforgeMeterMenu1Item1.text.text == "Damage"
    and EmberforgeMeterMenu1Item4.text.text == "Miscellaneous", "hovering the mode button opens the categories")
check(EmberforgeMeterMenu1Item1.icon.texture:find("Icons"), "icons beside entries")
EmberforgeMeterMenu1Item2.scripts.OnEnter(EmberforgeMeterMenu1Item2)
local menu2 = EmberforgeMeterMenu2
check(menu2 and menu2.shown and EmberforgeMeterMenu2Item1.text.text == "Healing Done"
    and EmberforgeMeterMenu2Item7.text.text == "Heal Absorbed", "hovering Heal opens its submenu")
EmberforgeMeterMenu1Item1.scripts.OnEnter(EmberforgeMeterMenu1Item1)
check(EmberforgeMeterMenu2Item8.text.text == "Damage Taken By Spell" and EmberforgeMeterMenu2Item1.check.shown,
    "hovering Damage swaps the submenu; the current mode checked")
-- The cursor leaves the button for the submenu: the menu stays.
over[modeButton] = false
over[menu2] = true
M.menu.watch.scripts.OnUpdate(M.menu.watch, 1)
check(menu1.shown and menu2.shown, "stays open while the cursor is over a submenu")
over[menu2] = false
M.menu.watch.scripts.OnUpdate(M.menu.watch, 0.2)
check(menu1.shown, "still open 0.2 sec after the cursor left")
M.menu.watch.scripts.OnUpdate(M.menu.watch, 0.15)
check(not menu1.shown and not menu2.shown, "closed 0.35 sec after the cursor left")
check(select(2, M.MenuIdle(0, true, 5)) == false and select(2, M.MenuIdle(0.25, false, 0.06)) == true,
    "the idle timer: reset by the cursor, closes at 0.3 sec")
-- A mode from the submenu.
over[modeButton] = true
modeButton.scripts.OnEnter(modeButton)
EmberforgeMeterMenu1Item1.scripts.OnEnter(EmberforgeMeterMenu1Item1)
EmberforgeMeterMenu2Item2:Click()
check(w1.conf.mode == "dps" and not menu1.shown, "a click on a mode picks it and closes the menu")
w1:SetMode("damage")
-- The fight menu: on hover too; current, overall, then the fights with their length.
w1.segmentButton.scripts.OnEnter(w1.segmentButton)
check(EmberforgeMeterMenu1Item1.text.text == "Current fight" and EmberforgeMeterMenu1Item2.text.text == "Overall"
    and EmberforgeMeterMenu1Item4.text.text == "Hogger" and EmberforgeMeterMenu1Item4.right.text == "0:01",
    "the fight menu opens on hover")
EmberforgeMeterMenu1Item2:Click()
check(w1.segment == -1 and plain(EmberforgeMeterWindow1Row1.right.text):match("^5%.5K"), "Overall chosen")
w1.reportButton.scripts.OnEnter(w1.reportButton)
check(EmberforgeMeterMenu1Item2.text.text == "Say" and EmberforgeMeterMenu1Item8.text.text == "How many",
    "the report menu opens on hover")
M.MenuClose()
over[modeButton] = nil
mouseOver = true

-- Report: the top N to a channel, a heading first.
w1:Report("PARTY")
check(said[1][2] == "PARTY" and said[1][1]:find("Damage Done, Overall") and said[2][1]:match("^1%. Syrei 5%.5K"),
    "report to party")
said = {}
w1:Report("WHISPER", "Kaelith")
check(said[1][2] == "WHISPER" and said[1][3] == "Kaelith", "report as a whisper")

-- Snapping and joining (pure) -------------------------------------------------------------------------------------
local rect = { left = 100, bottom = 100, width = 200, height = 150 }
local x, y, id, side = M.Snap(rect, { { left = 305, bottom = 105, width = 200, height = 150, id = 2 } }, 12)
check(x == 105 and y == 105 and id == 2 and side == "left", "snaps flush to the left of a window 5 px away, tops even")
check(M.Snap(rect, { { left = 320, bottom = 100, width = 200, height = 150, id = 2 } }, 12) == nil,
    "20 px away: no snap")
x, y, id, side = M.Snap(rect, { { left = 110, bottom = 260, width = 200, height = 150, id = 3 } }, 12)
check(x == 110 and y == 110 and side == "bottom", "snaps under a window, left edges even")
x, y, id, side = M.Snap(rect, { { left = -95, bottom = 40, width = 190, height = 150, id = 4 } }, 12)
check(x == 95 and y == 100 and side == "right", "snaps to the right of one, kept where it was vertically")
check(M.Snap(rect, { { left = 305, bottom = 400, width = 200, height = 150, id = 2 } }, 12) == nil,
    "beside but far above: no snap")
local confs = { {}, {}, {} }
M.JoinGroups(confs, 1, 2)
M.JoinGroups(confs, 3, 2)
check(confs[1].group and confs[1].group == confs[2].group and confs[3].group == confs[1].group, "joins chain into one")
local members = M.GroupMembers(confs, 1)
check(#members == 2 and members[1] == 2 and members[2] == 3, "a window's group members")
M.Ungroup(confs, 2)
check(not confs[1].group and not confs[2].group and not confs[3].group, "ungroup splits the whole group")
confs = { { group = 5 }, {}, { group = 7 }, { group = 7 } }
M.TidyGroups(confs)
check(confs[1].group == nil and confs[3].group == 7, "a group of one is no group")

-- Slash: settings, new, reset (no question), show, hide, lock --------------------------------------------------
SlashCmdList.EMBERFORGEMETER("")
check(EmberforgeMeterOptions.shown and EmberforgeMeterOptionsPagegeneral.shown, "/meters opens the settings")
check(EmberforgeMeterOptionsNavwindows and EmberforgeMeterOptionsNavtooltips, "the settings' sections")
EmberforgeMeterOptions:Hide()
SlashCmdList.EMBERFORGEMETER("new")
local w2 = M.windows[2]
check(#M.db.windows == 2 and w2 and EmberforgeMeterWindow2.shown and w2.conf.mode == "healing",
    "/meters new: a second window, Healing Done beside Damage Done")
redraw()
check(plain(w2.title.text):find("^Healing Done") and plain(w1.title.text):find("^Damage Done")
    and w2.empty.shown, "the new window draws its own mode")
-- Drag window 2 to 5 px left of window 1: it snaps flush and joins.
w1:PlaceAt(1000, 200)
w2:PlaceAt(400, 300)
w2.titleBar.scripts.OnDragStart(w2.titleBar)
EmberforgeMeterWindow2.anchor = nil              -- the game moves it under the cursor
EmberforgeMeterWindow2.x0, EmberforgeMeterWindow2.y0 = 1000 - 300 - 5, 206
w2.titleBar.scripts.OnDragStop(w2.titleBar)
check(w2.conf.x == 700 and w2.conf.y == 200 and w2.conf.group and w2.conf.group == w1.conf.group,
    "dropped near window 1: snapped flush to its left, tops even, joined")
-- Drag window 1 from a row: window 2 follows.
EmberforgeMeterWindow1Row1.scripts.OnDragStart(EmberforgeMeterWindow1Row1)
check(EmberforgeMeterWindow2.anchor == frame1, "the joined window rides along")
frame1.anchor = nil
frame1.x0, frame1.y0 = 1200, 400
EmberforgeMeterWindow1Row1.scripts.OnDragStop(EmberforgeMeterWindow1Row1)
check(w1.conf.x == 1200 and w1.conf.y == 400 and w2.conf.x == 900 and w2.conf.y == 400
    and EmberforgeMeterWindow2.anchor == UIParent, "joined windows move together; both places saved")
w1.movedAt = nil
-- Ungroup from the mode menu.
local items = w1:ModeMenu()
local ungroup
for _, item in ipairs(items) do
    if item.text == "Ungroup" then
        ungroup = item
    end
end
check(ungroup ~= nil, "the mode menu offers Ungroup for a joined window")
ungroup.func()
check(not w1.conf.group and not w2.conf.group, "ungrouped")
-- Lock: no dragging; the lock button and the grip only under the cursor.
SlashCmdList.EMBERFORGEMETER("lock")
redraw()
check(M.db.window.locked and not w1.grip.shown and w1.lock.shown and w1.lock.glyph.texture:find("Lock$"),
    "/meters lock: grip hidden, lock button shown (locked) under the cursor")
w1.titleBar.scripts.OnDragStart(w1.titleBar)
check(not w1.dragging, "a locked window does not move")
w1.lock:Click()
redraw()
check(not M.db.window.locked and w1.grip.shown and w1.lock.glyph.texture:find("Unlock$"),
    "the lock button unlocks")
mouseOver = false
redraw()
check(not w1.grip.shown and not w1.lock.shown, "grip and lock only while the cursor is over the meter")
mouseOver = true
redraw()
SlashCmdList.EMBERFORGEMETER("hide")
check(not frame1.shown and not EmberforgeMeterWindow2.shown and w1.conf.hidden, "/meters hide hides every window")
SlashCmdList.EMBERFORGEMETER("toggle")
check(frame1.shown and EmberforgeMeterWindow2.shown and not w2.conf.hidden, "/meters toggle")
SlashCmdList.EMBERFORGEMETER("what")
check(chat[#chat]:find("/meters new"), "help for anything else")
popup = nil
SlashCmdList.EMBERFORGEMETER("reset")
check(#M.history == 0 and M.Segment(0) == nil and next(M.overall.actors) == nil and not EmberforgeMeterWindow1Row1.shown
    and popup == nil, "/meters reset clears every fight at once, no question")
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 100)
tick(3)
for _, button in ipairs(w1.buttons) do
    if button.key == "reset" then
        button:Click()
    end
end
check(#M.history == 0 and popup == nil, "the clear button clears at once, no question")

-- Settings apply live ---------------------------------------------------------------------------------------------
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 4000)
tick(1)
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 920)
w1:SetSegment(0)
M.SetOption("bars.height", 26)
check(w1.rows[1].height == 26 and w2.rows[1].height == 26 and w1.visible == 6, "bar height: every window, at once")
M.SetOption("text.size", 15)
check(w1.rows[1].left.fontSize == 15 and w1.rows[1].left.height < 30, "font size")
M.SetOption("bars.percent", false)
check(plain(w1.rows[1].right.text) == "4.9K (4.9K)", "row text without percent: " .. w1.rows[1].right.text)
M.SetOption("bars.perSecond", false)
check(plain(w1.rows[1].right.text) == "4.9K", "total only")
M.SetOption("general.numbers", "full")
check(plain(w1.rows[1].right.text) == "4,920", "full numbers on the rows")
M.SetOption("general.numbers", "short")
M.SetOption("bars.perSecond", true)
M.SetOption("bars.percent", true)
M.SetOption("bars.rank", false)
check(plain(w1.rows[1].left.text) == "Syrei", "no rank number")
M.SetOption("bars.rank", true)
M.SetOption("bars.texture", "gradient")
check(w1.rows[1].shine.shown and w1.rows[1].shade.shown, "gradient bars")
M.SetOption("bars.texture", "flat")
check(not w1.rows[1].shine.shown, "flat bars")
M.SetOption("bars.ownColor", { 0.2, 0.4, 0.9 })
check(near(w1.rows[1].bar.color[3], 0.9 * 0.6), "your bar colour")
M.SetOption("title.settings", false)
local settingsButton
for _, button in ipairs(w1.buttons) do
    if button.key == "settings" then
        settingsButton = button
    end
end
check(not settingsButton.shown, "title bar buttons can be hidden")
M.SetOption("title.settings", true)
check(settingsButton.shown, "and shown again")
settingsButton:Click()
check(EmberforgeMeterOptions.shown, "the settings button opens the settings")
M.SetOption("window.scale", 1.2)
M.SetOption("window.alpha", 0.5)
check(frame1.scale == 1.2 and EmberforgeMeterWindow2.scale == 1.2, "window scale")
M.SetOption("window.clickThrough", true)
M.OnCombat(true)
check(frame1.mouse == false and w1.rows[1].mouse == false, "click-through in combat")
M.OnCombat(false)
check(frame1.mouse == true, "clickable again out of combat")
for i = 1, 6 do
    tick(10)
    spell("0x01", "Syrei", ME, "Gnoll " .. i, 90001, "Phantom Strike", 32, 10)
    tick(3)
end
M.SetOption("general.segments", 3)
check(#M.history == 3, "fights kept: trimmed at once")
-- The settings page's own controls.
M.ShowPage("bars")
check(EmberforgeMeterOptionsPagebars.shown and not EmberforgeMeterOptionsPagegeneral.shown, "a section's page")
EmberforgeMeterOption_bars_icons:Click()
check(M.db.bars.icons == false and not w1.rows[1].icon.shown and not EmberforgeMeterOption_bars_icons.mark.shown,
    "a checkbox: saved, applied, drawn")
EmberforgeMeterOption_bars_icons:Click()
EmberforgeMeterOption_bars_texture:Click()
local menuItem = EmberforgeMeterMenu1Item2
check(menuItem.text.text == "Gradient", "a dropdown opens its choices")
menuItem:Click()
check(M.db.bars.texture == "gradient" and EmberforgeMeterOption_bars_texture.text.text == "Gradient",
    "a dropdown choice: saved and shown")
EmberforgeMeterOption_bars_height.scripts.OnValueChanged(EmberforgeMeterOption_bars_height, 21.7)
check(M.db.bars.height == 22 and w1.rows[1].height == 22, "a slider: rounded to its step, applied")
M.ShowPage("windows")
check(plain(EmberforgeMeterOptionsPagewindows.lines[2].text.text) == "#2  Healing Done", "the Windows page lists them")
EmberforgeMeterOptionsCreate:Click()
check(#M.db.windows == 3 and EmberforgeMeterWindow3.shown, "Create window")
EmberforgeMeterOptionsDelete3:Click()
check(#M.db.windows == 2 and not EmberforgeMeterWindow3.shown, "Delete window")
w2:PlaceAt(10, 10)
EmberforgeMeterOptionsPlace2:Click()
check(w2.conf.x ~= 10, "Reset place")
EmberforgeMeterOptions:Hide()

-- Erase data on entering an instance.
instance = { true, "party", "Deadmines" }
M.db.general.erase = "ask"
popup = nil
M.OnZone()
check(popup == "EMBERFORGE_METER_ERASE", "erase data: ask on entering an instance")
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 10)
tick(3)
instance = { true, "party", "Stockades" }
M.db.general.erase = "instance"
M.OnZone()
check(#M.history == 0, "erase data: cleared on entering a new instance")
instance = { false, "none" }

-- Saved settings: per character, the first version's table migrated.
local old = M.Migrate({ point = { "BOTTOMRIGHT", "BOTTOMRIGHT", -50, 200 }, width = 280, height = 200, mode = 3,
    segment = -1, locked = true, hidden = false })
check(old.version == 3 and old.windows[1].mode == "healing" and old.windows[1].segment == -1
    and old.windows[1].width == 280 and old.windows[1].oldPoint[3] == -50 and old.window.locked == true
    and old.point == nil and old.mode == nil and old.bars.height == 20, "the first version's table becomes window 1")
local fresh = M.Migrate(nil)
check(#fresh.windows == 1 and fresh.windows[1].mode == "damage" and fresh.title.settings == true, "a fresh table")
check(EmberforgeMeterDB == M.db and EmberforgeMeterDB.windows[2].mode == "healing", "saved in EmberforgeMeterDB")

-- Redraws are throttled: nothing drawn before the update interval, and only after a change (or in a live fight).
tick(5)
redraw()
check(w1.serial == M.serial and w2.serial == M.serial, "every window drew the last change")
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 100)
frame1.scripts.OnUpdate(frame1, 0.1)
check(w1.serial ~= M.serial, "no redraw within 0.25 sec")
frame1.scripts.OnUpdate(frame1, 0.2)
check(w1.serial == M.serial and w2.serial ~= M.serial, "redrawn after; each window on its own clock")

-- Bars and Text pages ---------------------------------------------------------------------------------------------
local D = M.DEFAULTS
check(D.bars.brightness == 0.6 and D.bars.alpha == 0.85 and D.bars.saturation == 1 and D.text.outline == "thin"
    and D.text.shadow and D.text.color[1] == 1 and D.text.font == "barlow" and D.title.size == 13,
    "defaults: darker bars (60%, 85% opaque), white outlined row text, title 13")
check(not D.title.report and not D.title.reset and D.title.settings and D.title.mode and D.title.segment,
    "defaults: report and clear left off the title bar, room for the fight's name")
-- Fonts: family + bold + italic to a file; the game's own fonts have one file (Bold: thick outline, no Italic).
local FONTS_DIR = "Interface\\AddOns\\Emberforge_Meter\\Fonts\\"
check(M.FontFile("barlow", false, false) == FONTS_DIR .. "BarlowSemiCondensed-Regular.ttf"
    and M.FontFile("barlow", true, false) == FONTS_DIR .. "BarlowSemiCondensed-Bold.ttf"
    and M.FontFile("barlow", false, true) == FONTS_DIR .. "BarlowSemiCondensed-Italic.ttf"
    and M.FontFile("barlow", true, true) == FONTS_DIR .. "BarlowSemiCondensed-BoldItalic.ttf"
    and M.FontFile("opensans", true, true) == FONTS_DIR .. "OpenSans-BoldItalic.ttf", "shipped fonts: a file per style")
local fpath, fake = M.FontFile("friz", true, true)
check(fpath == "Fonts\\FRIZQT__.TTF" and fake == true and select(2, M.FontFile("friz", false, false)) == false
    and M.FontFile("nope") == "Fonts\\ARIALN.TTF" and not M.FontHasStyles("morpheus") and M.FontHasStyles("opensans"),
    "game fonts: one file, bold faked, unknown keys fall back to Arial Narrow")
local missing = {}
for _, font in ipairs(M.FONTS) do
    for _, file in ipairs(font.files or {}) do
        local name = file:match("([^\\]+)$")
        local handle = io.open(DIR .. "Fonts/" .. name, "rb")
        if handle then
            handle:close()
        else
            missing[#missing + 1] = name
        end
    end
end
local licences = io.open(DIR .. "Fonts/OFL-Barlow.txt") and io.open(DIR .. "Fonts/OFL-OpenSans.txt")
check(#missing == 0 and licences,
    "every mapped font file is shipped, licences beside them " .. table.concat(missing, " "))
local _, flags, sx, sy, alpha = M.TextStyle({ font = "barlow", outline = "thick", shadow = true, shadowStrength = 0.5 })
check(flags == "THICKOUTLINE" and sx == 1 and sy == -1 and alpha == 0.5, "text style: outline and shadow strength")
check(select(2, M.TextStyle({ font = "friz", bold = true, outline = "none" })) == "THICKOUTLINE"
    and select(2, M.TextStyle({ font = "barlow", bold = true, outline = "none" })) == ""
    and select(2, M.TextStyle({ font = "arialn", outline = "mono" })) == "MONOCHROME"
    and select(5, M.TextStyle({ font = "arialn", shadow = false, shadowStrength = 1 })) == 0,
    "bold on a game font is a thick outline; monochrome; shadow off")
-- Brightness, saturation and opacity.
local r, g, b, a = M.BarColor({ 1, 0.5, 0 }, { brightness = 0.5, saturation = 1, alpha = 0.7 })
check(near(r, 0.5) and near(g, 0.25) and near(b, 0) and near(a, 0.7), "brightness multiplies, opacity is the alpha")
r, g, b = M.BarColor({ 1, 0.5, 0 }, { brightness = 1, saturation = 0, alpha = 1 })
check(near(r, 0.5925) and near(g, r) and near(b, r), "saturation 0: the colour's own grey")
r, g, b, a = M.BarColor({ 0.9, 0.5, 0.1 }, { brightness = 1.2, saturation = 1.5, alpha = 2 })
check(r == 1 and b == 0 and g > 0 and g < 1 and a == 1, "kept within 0..1")
check(M.ColorCode({ 1, 0.5, 0 }) == "|cffff8000", "colour codes")
-- Migration from version 2: old defaults take the new ones, own choices kept.
local v2 = M.Migrate({ version = 2, windows = { { mode = "dps" } }, bars = { height = 24, fontSize = 13,
    outline = "outline", texture = "gradient", ownColor = { 0.1, 0.2, 0.3 } }, title = { fontSize = 12, mode = true,
    segment = true, report = true, reset = true, settings = true, close = true } })
check(v2.version == 3 and v2.text.size == 13 and v2.text.outline == "thin" and v2.bars.fontSize == nil
    and v2.bars.outline == nil and v2.title.fontSize == nil and v2.title.size == 13 and not v2.title.report
    and not v2.title.reset and v2.bars.height == 24 and v2.bars.texture == "gradient" and v2.bars.ownColor[3] == 0.3
    and v2.bars.alpha == 0.85 and v2.bars.brightness == 0.6 and v2.windows[1].mode == "dps",
    "version 2 to 3: text settings moved, old defaults renewed, choices kept")
local v2b = M.Migrate({ version = 2, bars = { fontSize = 16, outline = "shadow" }, title = { fontSize = 14,
    mode = true, segment = true, report = false, reset = true, settings = true, close = true },
    text = { font = "gone" } })
check(v2b.text.size == 16 and v2b.text.outline == "thin" and v2b.title.size == 14 and v2b.title.reset == true
    and v2b.title.report == false and v2b.text.font == "barlow" and v2b.text.color ~= M.DEFAULTS.text.color,
    "version 2 to 3: a chosen size and buttons kept; an unknown font reset; colours copied, not shared")
-- Live: fonts, bold and italic, textures, colour by, track, icon size; the breakdown's rows follow.
M.SetOption("bars.height", 22)
M.SetOption("text.font", "friz")
check(w1.rows[1].left.font == "Fonts\\FRIZQT__.TTF" and w2.rows[1].left.font == "Fonts\\FRIZQT__.TTF",
    "row font: every window")
M.OpenSettings("text")
local italic, bold = EmberforgeMeterOption_text_italic, EmberforgeMeterOption_text_bold
check(italic.mouse == false and italic.label.textColor[1] < 0.5 and bold.label.text == "Bold (thick outline)",
    "a game font: Italic greyed out, Bold is a thick outline")
bold:Click()
check(M.db.text.bold and w1.rows[1].left.flags == "THICKOUTLINE", "bold on a game font: thick outline")
EmberforgeMeterOption_text_font:Click()
EmberforgeMeterMenu1Item1:Click()
check(M.db.text.font == "barlow" and italic.mouse == true and bold.label.text == "Bold", "a shipped font: Italic on")
italic:Click()
check(w1.rows[1].left.font == FONTS_DIR .. "BarlowSemiCondensed-BoldItalic.ttf" and w1.rows[1].left.flags == "OUTLINE",
    "bold and italic: the Bold Italic file, the outline kept")
local preview = EmberforgeMeterOptionsPreviewtextRow1
check(preview and preview.left.font == w1.rows[1].left.font, "the Text page's preview")
EmberforgeMeterOption_text_size.scripts.OnValueChanged(EmberforgeMeterOption_text_size, 16)
check(preview.left.fontSize == 16 and w1.rows[1].left.fontSize == 16, "the preview follows at once")
bold:Click()
italic:Click()
M.SetOption("title.font", "opensans")
M.SetOption("title.size", 14)
check(w1.title.font == FONTS_DIR .. "OpenSans-Regular.ttf" and w1.title.fontSize == 14, "title font")
M.ShowPage("bars")
local barsPreview = EmberforgeMeterOptionsPreviewbarsRow1
EmberforgeMeterOption_bars_alpha.scripts.OnValueChanged(EmberforgeMeterOption_bars_alpha, 0.5)
check(M.db.bars.alpha == 0.5 and barsPreview.bar.color[4] == 0.5 and w1.rows[1].bar.color[4] == 0.5,
    "opacity: the preview and the windows")
M.SetOption("bars.texture", "raid")
check(w1.rows[1].bar.barTexture == "Interface\\RaidFrame\\Raid-Bar-Hp-Fill" and not w1.rows[1].shine.shown
    and EmberforgeMeterSpell1.bar.barTexture == w1.rows[1].bar.barTexture, "a game texture, on the breakdown too")
M.SetOption("bars.colorBy", "single")
M.SetOption("bars.singleColor", { 0.2, 0.3, 0.4 })
w1:SetMode("healing")
check(near(w1.rows[1].bar.color[1], 0.2 * 0.6), "colour by: one colour for everyone else")
w1:SetMode("damage")
check(near(w1.rows[1].bar.color[3], 0.9 * 0.6), "your own bar keeps its colour")
M.SetOption("bars.ownColored", false)
check(near(w1.rows[1].bar.color[3], 0.4 * 0.6), "or takes the one colour too")
M.SetOption("bars.colorBy", "palette")
M.SetOption("bars.ownColored", true)
M.SetOption("bars.track", 0.2)
M.SetOption("bars.iconSize", 0.5)
check(w1.rows[1].back.vertex[4] == 0.2 and w1.rows[1].inset.width == 11 and EmberforgeMeterSpell1.inset.width == 10,
    "background track and icon size")
EmberforgeMeterOptions:Hide()
local report
for _, item in ipairs(w1:ModeMenu()) do
    if item.text == "Report" then
        report = item
    end
end
check(report and report.sub and report.sub[2].text == "Say", "Report in the mode menu (its button is off)")

-- Joined windows resize together -----------------------------------------------------------------------------------
local function rect(left, bottom, width, height, id)
    return { left = left, bottom = bottom, width = width, height = height, id = id }
end
local out = M.GroupResize({ rect(100, 100, 200, 150, 1), rect(300, 100, 200, 150, 2) }, 1, 250, 180)
check(out[1].left == 100 and out[1].bottom == 70 and out[2].left == 350 and out[2].bottom == 70
    and out[2].width == 250 and out[2].height == 180 and out[2].id == 2,
    "side by side: the same size, flush, tops even, the resized one's top left fixed")
out = M.GroupResize({ rect(100, 100, 200, 150, 1), rect(300, 100, 200, 150, 2) }, 2, 160, 150)
check(out[2].left == 300 and out[1].left == 140 and out[1].width == 160, "resizing the right one moves the left one")
out = M.GroupResize({ rect(100, 100, 200, 150, 1), rect(100, -50, 200, 150, 2) }, 1, 220, 120)
check(out[2].left == 100 and out[2].bottom == 10 and out[2].width == 220 and out[1].bottom == 130,
    "stacked: the same width, flush under it")
out = M.GroupResize({ rect(0, 100, 100, 100, 1), rect(100, 100, 100, 100, 2), rect(0, 0, 100, 100, 3),
    rect(101, 1, 100, 100, 4) }, 4, 120, 80)
check(out[4].left == 101 and out[4].bottom == 21 and out[1].left == -19 and out[1].bottom == 101 and out[3].left == -19
    and out[3].bottom == 21 and out[2].left == 101 and out[2].bottom == 101, "a 2x2 group keeps its grid")
local cells = M.GroupGrid({ rect(0, 0, 10, 10), rect(10, 0, 10, 10), rect(0, -10, 10, 10) })
check(cells[1].col == 0 and cells[2].col == 1 and cells[3].row == 1 and cells[2].row == 0, "the group's grid")
-- In the windows: the grip resizes window 1, window 2 joined on its left follows.
M.SetOption("window.scale", 1)
frame1:SetWidth(300)
EmberforgeMeterWindow2:SetWidth(300)
frame1:SetHeight(180)
EmberforgeMeterWindow2:SetHeight(180)
w1:PlaceAt(1000, 200)
w2:PlaceAt(700, 200)
M.JoinGroups(M.db.windows, 1, 2)
w1.grip.scripts.OnMouseDown(w1.grip)
frame1:SetWidth(340)
frame1:SetHeight(220)
frame1.scripts.OnSizeChanged(frame1)
check(EmberforgeMeterWindow2.width == 340 and EmberforgeMeterWindow2.height == 220, "the joined window resizes live")
w1.grip.scripts.OnMouseUp(w1.grip)
check(w2.conf.width == 340 and w2.conf.height == 220 and w2.conf.x == 660 and w2.conf.y == 160
    and w1.conf.width == 340 and not w1.sizing, "saved: both sizes, the other one flush on the left, tops even")
M.Ungroup(M.db.windows, 1)
w1.grip.scripts.OnMouseDown(w1.grip)
frame1:SetWidth(300)
frame1.scripts.OnSizeChanged(frame1)
w1.grip.scripts.OnMouseUp(w1.grip)
check(EmberforgeMeterWindow2.width == 340, "a window on its own resizes alone")

-- The row tooltip: headers per mode, Shift and Ctrl, live refresh ---------------------------------------------------
local function heads(key) return table.concat({ M.TipHeaders(M.Mode(key)) }, "/") end
check(heads("damage") == "Spells/Targets" and heads("taken") == "Abilities/Sources" and heads("healing")
    == "Spells/Targets healed" and heads("spellsTaken") == "Sources/Players hit" and heads("deaths") == "Last events"
    and heads("buffs") == "Auras" and heads("interrupts") == "Spells/Interrupted", "tooltip sections per mode")
local seg0 = M.Segment(0)
local me = seg0.actors["0x01"]
me.dTargets["Gnoll A"], me.dTargets["Gnoll B"] = 1, 2
spell("0x01", "Syrei", ME, "Hogger", 1752, "Sinister Strike", 1, 50)
local folded = M.TipSections(seg0, me, M.Mode("damage"), { spells = 1, targets = 1 })
check(#folded[1].lines == 1 and folded[1].more >= 1 and not folded[1].expanded and folded[1].hint == "Shift"
    and #folded[2].lines == 1 and folded[2].more == 2 and folded[2].hint == "Ctrl", "folded: a few lines, +N more")
local open = M.TipSections(seg0, me, M.Mode("damage"), { spells = 1, targets = 1, shift = true, ctrl = true })
check(#open[1].lines == #folded[1].lines + folded[1].more and open[1].expanded and #open[2].lines == 3
    and open[2].more == 0 and open[2].expanded, "Shift: every ability; Ctrl: every target")
check(#M.TipSections(seg0, nil, M.Mode("damage"), {}) == 0, "no item: no sections")
local st = {}
check(M.TipTick(st, 0, 0.25, false, false) and not M.TipTick(st, 0.1, 0.25, false, false)
    and M.TipTick(st, 0.2, 0.25, false, false) and M.TipTick(st, 0.01, 0.25, true, false)
    and not M.TipTick(st, 0.01, 0.25, true, false) and M.TipTick(st, 0.01, 0.25, true, true),
    "live refresh clock: every interval, at once on Shift or Ctrl")
redraw()
local hovered = w1.rows[1]
hovered.scripts.OnEnter(hovered)
local before = rowTip.lines[1].value.text
rowTip.ClearAllPoints = function(self) self.moved = true end    -- a rebuild must not move it
spell("0x01", "Syrei", ME, "Hogger", 90001, "Phantom Strike", 32, 5000)
rowTip.scripts.OnUpdate(rowTip, 0.1)
check(rowTip.lines[1].value.text == before, "not rebuilt before the update interval")
rowTip.scripts.OnUpdate(rowTip, 0.2)
check(rowTip.lines[1].value.text ~= before and rowTip.shown and not rowTip.moved,
    "live: the numbers follow while the cursor stays, the panel stays put")
local shown = #rowTip.sections[1].lines
keys.shift = true
rowTip.scripts.OnUpdate(rowTip, 0.01)
check(rowTip.sections[1].expanded and #rowTip.sections[1].lines >= shown, "holding Shift expands at once")
keys.shift = false
hovered.scripts.OnLeave(hovered)
check(not rowTip.shown, "leaving the row hides it")
hovered.scripts.OnEnter(hovered)
over[hovered] = false
rowTip.scripts.OnUpdate(rowTip, 0.01)
over[hovered] = nil
check(not rowTip.shown, "and it hides itself once the cursor is off the row, even with no OnLeave")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
