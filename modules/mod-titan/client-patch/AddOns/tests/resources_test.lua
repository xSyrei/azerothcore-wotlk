-- Emberforge_Resources' rune spells on the action bars (Runes.lua): dimmed while their runes are not ready, on
-- Blizzard's bars and ElvUI's. Run: lua5.1 resources_test.lua (from this folder).
local DIR = "../Emberforge_Resources/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- A frame or texture that takes any call (returning itself), keeping scripts and vertex colors.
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
function Stub:HookScript(kind, fn) self.scripts[kind] = fn end
function Stub:GetName() return self.name end
function Stub:IsVisible() return self.shown end
function Stub:SetVertexColor(r, g, b) self.color = { r, g, b } end
function Stub:GetTop() return 0 end
function Stub:GetBottom() return 0 end

function CreateFrame(_, name) return Stub.new(name) end
PlayerFrame, PlayerFrameManaBar, PetFrame, CharacterAmmoSlot = Stub.new(), Stub.new(), Stub.new(), Stub.new()
GameTooltip = Stub.new("GameTooltip")
local hooks = {}
function hooksecurefunc(a, b, c)
    if type(a) == "string" then
        hooks[a] = b
    end
end
-- The stock update: a usable button's icon white again; then the hooks.
function ActionButton_UpdateUsable(button)
    _G[button:GetName() .. "Icon"]:SetVertexColor(1, 1, 1)
    hooks.ActionButton_UpdateUsable(button)
end
RAID_CLASS_COLORS = { PALADIN = {} }
PowerBarColor = { RAGE = { r = 1, g = 0, b = 0 }, ENERGY = { r = 1, g = 1, b = 0 } }
function UnitClass() return "Hero", "PALADIN" end
function UnitPowerType() return 0 end
function GetSpellInfo(id) return "Spell " .. tostring(id) end
function GetNumSpellTabs() return 0 end
function GetSpellTabInfo() return nil, nil, 0, 0 end
function IsUsableAction() return true end

-- Action 1: Icy Touch (45477, a Frost rune), in spellbook slot 7: 3.3.5's GetActionInfo gives the slot second.
local actions = { [1] = { "spell", 7, "spell", 45477 }, [2] = { "spell", 9, "spell" } }
function GetActionInfo(slot) return unpack(actions[slot] or {}) end
function GetSpellLink(slot) return slot == 9 and "|cff71d5ff|Hspell:45477|h[Icy Touch]|h|r" or nil end
local runes = { { 1, false }, { 1, false }, { 2, false }, { 2, false }, { 3, false }, { 3, false } }
function GetRuneCooldown(rune) return 0, 10, runes[rune][2] end
function GetRuneType(rune) return runes[rune][1] end

dofile(DIR .. "Emberforge_Resources.lua")
dofile(DIR .. "RuneCosts.lua")
dofile(DIR .. "Runes.lua")

check(EmberforgeResources.ActionSpellId(1) == 45477, "an action's spell is its id (the fourth value), not its slot")
check(EmberforgeResources.ActionSpellId(2) == 45477, "without one, the spellbook slot's spell (its link)")

local function Button(name, action, iconName)
    local button = Stub.new(name)
    button.action = action
    local icon = Stub.new(iconName or (name .. "Icon"))
    if not iconName then
        button.icon = icon
    end
    return button, icon
end

local blizzard, blizzardIcon = Button("ActionButton1", 1)
ActionButton_UpdateUsable(blizzard)
check(rawget(blizzardIcon, "color")[1] == 0.5 and rawget(blizzardIcon, "color")[3] == 1.0,
    "Icy Touch with no Frost rune ready: dimmed (as short of power)")
runes[5][2] = true
ActionButton_UpdateUsable(blizzard)
check(rawget(blizzardIcon, "color")[1] == 1, "a Frost rune ready: as the game leaves it")

runes[5][2] = false
local elvui, elvuiIcon = Button("ElvUI_Bar1Button1", 1)
EmberforgeRunes.UpdateAll()
check(rawget(elvuiIcon, "color") and elvuiIcon.color[1] == 0.5, "ElvUI's button dimmed too")
runes[5][2] = true
EmberforgeRunes.UpdateAll()
check(elvuiIcon.color and elvuiIcon.color[1] == 1 and elvuiIcon.color[3] == 1, "and lit again once the rune is ready")

print(failures == 0 and "All checks passed" or (failures .. " check(s) failed"))
os.exit(failures == 0 and 0 or 1)
