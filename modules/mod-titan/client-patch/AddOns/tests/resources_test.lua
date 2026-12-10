-- Emberforge_Resources' rune spells on the action bars (Runes.lua): greyed while their runes are not ready, on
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
function UnitName() return "Syrei" end
function GetTime() return 100 end

-- Action 1: Icy Touch (45477, a Frost rune), in spellbook slot 7: 3.3.5's GetActionInfo gives the slot second.
local actions = { [1] = { "spell", 7, "spell", 45477 }, [2] = { "spell", 9, "spell" } }
function GetActionInfo(slot) return unpack(actions[slot] or {}) end
function GetSpellLink(slot) return slot == 9 and "|cff71d5ff|Hspell:45477|h[Icy Touch]|h|r" or nil end
local runes = { { 1, false }, { 1, false }, { 2, false }, { 2, false }, { 3, false }, { 3, false } }
-- As the client: a spent rune has a start time (95 here, 10 sec), a ready one none.
function GetRuneCooldown(rune) return runes[rune][2] and 0 or 95, 10, runes[rune][2] end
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
check(rawget(blizzardIcon, "color")[1] == 0.4 and rawget(blizzardIcon, "color")[3] == 0.4,
    "Icy Touch with no Frost rune ready: greyed (as unusable)")
runes[5][2] = true
ActionButton_UpdateUsable(blizzard)
check(rawget(blizzardIcon, "color")[1] == 1, "a Frost rune ready: as the game leaves it")

runes[5][2] = false
local elvui, elvuiIcon = Button("ElvUI_Bar1Button1", 1)
EmberforgeRunes.UpdateAll()
check(rawget(elvuiIcon, "color") and elvuiIcon.color[1] == 0.4, "ElvUI's button greyed too")
runes[5][2] = true
EmberforgeRunes.UpdateAll()
check(elvuiIcon.color and elvuiIcon.color[1] == 1 and elvuiIcon.color[3] == 1, "and lit again once the rune is ready")

-- LibActionButton's buttons (ElvUI) keep their slot in _state_action, not .action.
local lab, labIcon = Button("ElvUI_Bar2Button1", nil)
lab._state_type, lab._state_action = "action", 1
runes[5][2] = false
EmberforgeRunes.UpdateAll()
check(labIcon.color and labIcon.color[1] == 0.4, "a LibActionButton button (its slot in _state_action) greyed")
lab.shown = false

-- The server's word (EFRN): the client's flags say no rune is ready (a resynced Hero's), the server says Frost is.
for _, rune in ipairs(runes) do rune[2] = false end
EmberforgeRunes.SetServerRunes("0r0r1r1r2r2-")
EmberforgeRunes.UpdateAll()
check(elvuiIcon.color[1] == 1, "the server's ready Frost rune lights Icy Touch, whatever the client's flags")
ActionButton_UpdateUsable(blizzard)
check(rawget(blizzardIcon, "color")[1] == 1, "on Blizzard's bar too")
EmberforgeRunes.SetServerRunes("0r0r1r1r2-2-")
EmberforgeRunes.UpdateAll()
ActionButton_UpdateUsable(blizzard)
check(elvuiIcon.color[1] == 0.4 and blizzardIcon.color[1] == 0.4, "both Frost runes spent: greyed again")
EmberforgeRunes.SetServerRunes("3r0-1-1-2-2-")
EmberforgeRunes.UpdateAll()
check(elvuiIcon.color[1] == 1, "a ready Death rune pays for the Frost rune")
EmberforgeRunes.SetServerRunes("garbage")
EmberforgeRunes.UpdateAll()
check(elvuiIcon.color[1] == 1, "a malformed message is ignored")

print(failures == 0 and "All checks passed" or (failures .. " check(s) failed"))
os.exit(failures == 0 and 0 or 1)
