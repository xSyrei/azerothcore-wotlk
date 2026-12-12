-- Emberforge_Resources' totem bar (Totems.lua): the server's answers drawn as the bar, the secure spells set out of
-- combat only, the picker's choice sent back. Run: lua5.1 totems_test.lua (from this folder).
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- A frame, button or texture that takes any call, keeping what the test reads.
local Stub = {}
Stub.__index = function(self, key)
    return rawget(Stub, key) or function() return self end
end
function Stub.new(name)
    local stub = setmetatable({ scripts = {}, attributes = {}, name = name, shown = true }, Stub)
    if name then
        _G[name] = stub
    end
    return stub
end
function Stub:SetScript(kind, fn) self.scripts[kind] = fn end
function Stub:Show() self.shown = true end
function Stub:Hide() self.shown = false end
function Stub:IsShown() return self.shown end
function Stub:SetAttribute(key, value) self.attributes[key] = value end
function Stub:SetTexture(texture) self.texture = texture end
function Stub:CreateTexture() return Stub.new() end
function Stub:GetNormalTexture() return Stub.new() end
function Stub:GetPoint() return "BOTTOM", UIParent, "BOTTOM", 0, 0 end

function CreateFrame(_, name)
    local frame = Stub.new(name)
    if name then
        Stub.new(name .. "Icon")
        Stub.new(name .. "Cooldown")
    end
    return frame
end
UIParent, GameTooltip, DEFAULT_CHAT_FRAME = Stub.new(), Stub.new(), Stub.new()
local combat = false
function InCombatLockdown() return combat end
function UnitName() return "Syrei" end
function GetTime() return 100 end
function IsShiftKeyDown() return false end
function GetSpellCooldown() return 0, 0, 1 end
function GetSpellInfo(id) return "Spell " .. id, nil, "Icon" .. id end
local sent = {}
function SendAddonMessage(prefix, message) sent[#sent + 1] = prefix .. " " .. message end

dofile("../Emberforge_Resources/Totems.lua")
local state = EmberforgeTotems
local bar = EmberforgeTotemBar

check(not bar.shown, "hidden before the server answers")
state.OnMessage("C")
state.OnMessage("A,0,0,0,0,0,0,0,0,0,0,0,0")
check(not bar.shown, "no Call known: hidden")

state.OnMessage("C,66842,66843")
state.OnMessage("R,36936")
state.OnMessage("T,0,58753,58757")
state.OnMessage("T,1,58704")
state.OnMessage("T,2")
state.OnMessage("T,3,8512")
state.OnMessage("A,58753,0,0,8512,0,0,0,0,0,0,0,0")
check(bar.shown, "a Call known: shown")
check(EmberforgeTotemBarCall.attributes.spell1 == "Spell 66842", "the Call button casts Call of the Elements")
check(EmberforgeTotemBarSlot1.attributes.spell1 == "Spell 58753", "Earth: its chosen totem")
check(EmberforgeTotemBarSlot2.attributes.type1 == nil, "Fire empty: nothing to cast (the Call drops the best)")
check(EmberforgeTotemBarSlot4.attributes.spell1 == "Spell 8512", "Air: Windfury")
check(EmberforgeTotemBarRecall.shown and EmberforgeTotemBarRecall.attributes.spell1 == "Spell 36936",
    "Totemic Recall shown")
check(EmberforgeTotemBarPrev.shown and EmberforgeTotemBarNext.shown, "two Calls: the arrows")

-- The next Call: its own four slots.
EmberforgeTotemBarNext.scripts.OnClick()
check(EmberforgeTotemBarCall.attributes.spell1 == "Spell 66843", "the arrow turns to Call of the Ancestors")
check(EmberforgeTotemBarSlot1.attributes.type1 == nil, "the Ancestors' Earth: empty")

-- The picker: the element's totems and an empty choice; a choice is sent as the page's slot.
EmberforgeTotemBarSlot1.scripts.PostClick(EmberforgeTotemBarSlot1, "RightButton")
check(EmberforgeTotemPicker.shown, "right-click opens the picker")
check(EmberforgeTotemPickerButton3 and EmberforgeTotemPickerButton3.shown, "two totems and the empty choice")
EmberforgeTotemPickerButton2.scripts.OnClick()
check(sent[#sent] == "EFTB SET,4,58757", "the choice sent for the Ancestors' Earth (slot 4)")
check(not EmberforgeTotemPicker.shown, "the picker closes")

-- In combat: nothing secure changes until it ends.
combat = true
state.OnMessage("A,58753,0,0,8512,58757,0,0,0,0,0,0,0")
check(EmberforgeTotemBarSlot1.attributes.type1 == nil, "in combat: the slots wait")
local count = #sent
EmberforgeTotemBarSlot1.scripts.PostClick(EmberforgeTotemBarSlot1, "RightButton")
check(not EmberforgeTotemPicker.shown and #sent == count, "in combat: no picker")
combat = false
state.events.scripts.OnEvent(state.events, "PLAYER_REGEN_ENABLED")
check(EmberforgeTotemBarSlot1.attributes.spell1 == "Spell 58757", "out of combat: the Ancestors' Earth is set")

-- A known Call lost: the bar goes.
state.OnMessage("C")
state.OnMessage("A,0,0,0,0,0,0,0,0,0,0,0,0")
check(not bar.shown, "no Call left: hidden")

print(failures == 0 and "All passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
