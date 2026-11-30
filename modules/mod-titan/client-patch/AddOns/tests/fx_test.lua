-- Offline test for Emberforge_FX: loads the addon against a mocked WoW 3.3.5 API, changes its choices the way a
-- player does and checks what it whispers to the server for the engine. Run: lua5.1 fx_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_FX/"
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
    local widget = setmetatable({ shown = true, scripts = {}, text = "", name = name, enabled = true }, Widget)
    if name then
        _G[name] = widget
        _G[name .. "Text"] = setmetatable({ name = name .. "Text" }, Widget)
        _G[name .. "Low"] = setmetatable({}, Widget)
        _G[name .. "High"] = setmetatable({}, Widget)
    end
    return widget
end
function Widget:CreateFontString() return NewWidget() end
function Widget:CreateTexture() return NewWidget() end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:GetScript(event) return self.scripts[event] end
function Widget:Show()
    local was = self.shown
    self.shown = true
    if not was and self.scripts.OnShow then
        self.scripts.OnShow(self)
    end
end
function Widget:Hide() self.shown = false end
function Widget:GetName() return self.name end
function Widget:SetText(text) self.text = text end
function Widget:SetChecked(on) self.checked = on end
function Widget:GetChecked() return self.checked end
function Widget:Enable() self.enabled = true end
function Widget:Disable() self.enabled = false end
function Widget:SetValue(value)
    self.value_ = value
    if self.scripts.OnValueChanged then
        self.scripts.OnValueChanged(self, value)
    end
end

function CreateFrame(_, name) return NewWidget(name) end
UIParent = NewWidget()
function UnitName() return "Tester" end
local sent = {}
function SendAddonMessage(prefix, text, channel, target) sent[#sent + 1] = { prefix, text, channel, target } end
local categories = {}
function InterfaceOptions_AddCategory(panel) categories[#categories + 1] = panel end
SlashCmdList = {}

-- Find the event frame: the addon keeps it local, so the test fires the handler it set.
local made = {}
local real = CreateFrame
CreateFrame = function(...) local f = real(...) made[#made + 1] = f return f end
dofile(DIR .. "Emberforge_FX.lua")
local debug = EmberforgeFXDebug
check(categories[1] == debug.panel and debug.panel.name == "Emberforge FX", "a tab of the Interface Options")
local eventFrame
for _, f in ipairs(made) do
    if f.scripts.OnEvent then eventFrame = f end
end
EmberforgeFXSettings = nil
eventFrame.scripts.OnEvent(eventFrame, "ADDON_LOADED", "Emberforge_FX")
eventFrame.scripts.OnEvent(eventFrame, "PLAYER_ENTERING_WORLD")
local last = sent[#sent]
check(last and last[1] == "EFFX" and last[3] == "WHISPER" and last[4] == "Tester", "sent to the player themself")
check(last[2]:find("engine=1", 1, true) and last[2]:find("bloom=1.00", 1, true)
    and last[2]:find("water=1", 1, true), "as the world loads: the look as made")

local function control(key)
    for _, c in ipairs(debug.controls) do
        if c.option.key == key then return c end
    end
end
local function Rest()                  -- time passes: the pending send (if any) goes
    if debug.sender.shown then
        debug.sender.scripts.OnUpdate(debug.sender, 1)
    end
end

debug.panel.scripts.OnShow(debug.panel)
local bloom = control("bloom")
bloom:SetValue(0.5)
Rest()
check(sent[#sent][2]:find("bloom=0.50", 1, true) and EmberforgeFXSettings.bloom == 0.5,
    "a slider changes the strength and sends it once things rest")

local water = control("water")
water.checked = false
water.scripts.OnClick(water)
Rest()
check(sent[#sent][2]:find("water=0", 1, true) and not control("waves").enabled and control("bloom").enabled,
    "a section's toggle off greys out its own strengths only")

local engine = control("engine")
engine.checked = false
engine.scripts.OnClick(engine)
Rest()
check(sent[#sent][2]:find("engine=0", 1, true) and not control("atmosphere").enabled and not control("bloom").enabled
    and engine.enabled, "the engine off greys out everything else")

debug.reset.scripts.OnClick(debug.reset)
Rest()
check(sent[#sent][2]:find("engine=1", 1, true) and sent[#sent][2]:find("bloom=1.00", 1, true)
    and control("bloom").enabled and next(EmberforgeFXSettings) == nil, "Emberforge's own look puts it all back")

local count = #sent
debug.panel.scripts.OnShow(debug.panel)
Rest()
check(#sent == count, "opening the tab sends nothing by itself")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
