-- Emberforge_Resources' stat column (StatPanel.lua): each line's tooltip says where its bonuses come from, as the
-- server counts them (src/stat_breakdown.cpp, EFST). Run: lua5.1 statpanel_test.lua (from this folder).
local DIR = "../Emberforge_Resources/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- Frames, textures and font strings that take any call; font strings keep their text, frames their scripts.
local Stub = {}
Stub.__index = function(self, key)
    return rawget(Stub, key) or function() return self end
end
function Stub.new(name)
    local stub = setmetatable({ scripts = {}, name = name, shown = true }, Stub)
    if name then
        _G[name] = stub
    end
    return stub
end
function Stub:SetScript(kind, fn) self.scripts[kind] = fn end
function Stub:GetScript(kind) return self.scripts[kind] end
function Stub:HookScript(kind, fn) self.scripts[kind] = fn end
function Stub:SetText(text) self.text = text end
function Stub:GetText() return self.text end
function Stub:IsVisible() return self.shown end
function Stub:IsShown() return self.shown end
function Stub:CreateFontString(name) return Stub.new(name) end
function Stub:CreateTexture(name) return Stub.new(name) end
function Stub:RegisterEvent() end
function Stub:GetParent() return self.parent end
function CreateFrame(_, name, parent)
    local frame = Stub.new(name)
    frame.parent = parent
    return frame
end

-- The tooltip: its lines, and who owns it.
GameTooltip = Stub.new("GameTooltip")
function GameTooltip:SetOwner(owner) self.owner, self.lines, self.shown = owner, {}, true end
function GameTooltip:SetText(text) self.lines[#self.lines + 1] = text end
function GameTooltip:AddLine(text) self.lines[#self.lines + 1] = text end
function GameTooltip:IsOwned(owner) return self.owner == owner end
function GameTooltip:GetOwner() return self.owner end
function GameTooltip:Hide() self.shown = false end
local function Has(pattern)
    for _, line in ipairs(GameTooltip.lines or {}) do
        if line:find(pattern) then
            return true
        end
    end
    return false
end

PaperDollFrame, CharacterFrame = Stub.new("PaperDollFrame"), Stub.new("CharacterFrame")
function hooksecurefunc() end
function GetInventoryItemLink() return nil end
function GetTime() return 100 end
function UnitName() return "Syrei" end
function UnitLevel() return 60 end
local sent = {}
function SendAddonMessage(prefix, message, channel, target) sent[#sent + 1] = { prefix, message, channel, target } end
-- The stock stat lines: each category's labels on the rows, and Blizzard's own tooltip on them.
local LABELS = {
    PLAYERSTAT_BASE_STATS = { "Strength:", "Agility:", "Stamina:", "Intellect:", "Spirit:", "Armor:" },
    PLAYERSTAT_MELEE_COMBAT = { "Damage:", "Speed:", "Power:", "Hit Rating:", "Crit Chance:", "Expertise:" },
    PLAYERSTAT_DEFENSES = { "Armor:", "Defense:", "Dodge:", "Parry:", "Block:", "Resilience:" },
    PLAYERSTAT_SPELL_COMBAT = { "Bonus Damage:", "Bonus Healing:", "Hit Rating:", "Crit Chance:", "Haste Rating:",
        "Mana Regen:" },
}
function UpdatePaperdollStats(prefix, key)
    for row, label in ipairs(LABELS[key] or {}) do
        _G[prefix .. row .. "Label"]:SetText(label)
        _G[prefix .. row]:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self)
            GameTooltip:SetText(label:gsub(":", "") .. " (Blizzard)")
        end)
    end
end

local ns = { Box = function() end, BANNER_FILL = {}, BANNER_EDGE = {}, GOLD = { 1, 1, 1 }, ARROW = "" }
assert(loadfile(DIR .. "StatPanel.lua"))("Emberforge_Resources", ns)
local panel = EmberforgeStatPanel
local function Event(...) panel.scripts.OnEvent(panel, ...) end

-- The column shows Defenses below Attributes.
EmberforgeResourcesDB = { stats = { "PLAYERSTAT_BASE_STATS", "PLAYERSTAT_DEFENSES" } }
panel.scripts.OnShow(panel)
check(#sent == 1 and sent[1][1] == "EFST" and sent[1][2] == "STATS" and sent[1][3] == "WHISPER"
    and sent[1][4] == "Syrei", "opening the column asks the server for the breakdown")
panel.scripts.OnShow(panel)
check(#sent == 1, "and not again within a second")

-- Before the breakdown, a tooltip is Blizzard's own.
local armor = EmberforgeStatPanel2Row1
armor.scripts.OnEnter(armor)
check(Has("Armor %(Blizzard%)") and not Has("Where it comes from"), "before the answer: Blizzard's tooltip only")

-- The server's answer: talents give 18% less physical, 10% less fire and frost damage taken and 2% dodge; a buff
-- 5% less physical; armor 40% of a blow.
for _, line in ipairs({ "B", "taken_physical,-18,0,0,-5,0,0", "taken_fire,-10,0,0,0,0,0",
    "taken_frost,-10,0,0,0,0,0", "dodge,2,0,0,0,0,1", "armor_pct,10,0,0,0,0,0", "strength,0,0,0,52,0,0",
    "strength_pct,0,10,0,0,0,0", "sp,120,0,35,0,0,0", "D,physical,0.779,0.8", "D,fire,0.9,0.9",
    "D,frost,0.9,0.9", "A,4000,0.4048,0.4048", "E" }) do
    Event("CHAT_MSG_ADDON", "EFST", line, "WHISPER", "Syrei")
end
check(Has("Armor %(Blizzard%)") and Has("Where it comes from"), "the open tooltip is redrawn with the breakdown")
check(Has("^Talents: %+10%% armor"), "Armor: talents' share of armor")
check(Has("Armor: 40.5%% less %(against a level 60 enemy%)"), "Armor: what armor takes off a blow")
check(Has("^Talents: 18%% less physical damage taken") and Has("^Buffs: 5%% less physical damage taken"),
    "Armor: physical damage taken, by source")
check(Has("All together: 52.4%% less physical damage from creatures"),
    "Armor: armor and reductions together, as the tank rule counts them")
check(Has("^Fire, frost: 10%% less$") and Has("^Holy, nature, shadow, arcane: no reduction"),
    "Armor: spell damage taken, the schools that take the same together")
check(Has("^Talents: 10%% less fire damage taken, 10%% less frost damage taken"), "Armor: spell reductions by source")
check(Has("past 15%% counts at a third"), "Armor: the tank rule is named when it cuts something")

local defense = EmberforgeStatPanel2Row2
defense.scripts.OnEnter(defense)
check(Has("^Talents: %+2%% dodge") and Has("^Other passives: %+1%% dodge") and Has("All together"),
    "Defense: avoidance by source, and the whole defensive picture")

local strength = EmberforgeStatPanel1Row1
strength.scripts.OnEnter(strength)
check(Has("^Buffs: %+52 Strength") and Has("^Runes and Emberforge: 10%% more Strength") and not Has("All together"),
    "Strength: flat and percent by source, no defensive picture")

local stamina = EmberforgeStatPanel1Row3
stamina.scripts.OnEnter(stamina)
check(Has("Nothing from talents"), "a line with no bonuses says so")

-- Switching the second section to Spell: its rows take the new lines.
EmberforgeResourcesDB.stats[2] = "PLAYERSTAT_SPELL_COMBAT"
panel.scripts.OnShow(panel)
local bonus = EmberforgeStatPanel2Row1
bonus.scripts.OnEnter(bonus)
check(Has("^Talents: %+120 spell power") and Has("^Gear: %+35 spell power"), "Bonus Damage: spell power by source")

-- Someone else's whisper with the prefix is ignored.
Event("CHAT_MSG_ADDON", "EFST", "B", "WHISPER", "Somebody")
Event("CHAT_MSG_ADDON", "EFST", "E", "WHISPER", "Somebody")
bonus.scripts.OnEnter(bonus)
check(Has("^Talents: %+120 spell power"), "another player's whisper changes nothing")

if failures > 0 then
    print(failures .. " check(s) failed")
    os.exit(1)
end
print("all checks passed")
