-- Emberforge FX: the Emberforge Engine's looks, your way. A tab of the game's Interface Options (AddOns, Emberforge
-- FX; or /effx): the engine on or off, the water, the atmosphere and the lights on or off, and how strong each part
-- of the look is (100%: as Emberforge made it). Kept for the account (EmberforgeFXSettings).
--
-- The engine (d3d9.dll, client-patch/engine) cannot hear an addon: the choices are whispered to the player themself
-- in the addon language (prefix EFFX, "key=value" pairs apart by commas), and the server (mod-titan,
-- src/titan_commands.cpp titan_engine_prefs) hands them straight back to the engine (opcode 0x517). Sent as the
-- world loads and each time a choice changes; they take effect at once. Without the engine they do nothing.

local PREFIX = "EFFX"
local SEND_DELAY = 0.25                 -- sec after the last change (a slider dragged sends once it rests)

-- The choices: key (the engine's), label, kind (toggle or strength), tooltip. Strengths are 0-200%, 100% as made.
local OPTIONS = {
    { heading = "Emberforge Engine", column = 1 },
    { key = "engine", label = "Enable the Emberforge Engine", kind = "toggle",
      tip = "Everything the engine draws: its water and its atmosphere. Off, the game looks as it always did." },
    { heading = "Water" },
    { key = "water", label = "Reflective water", kind = "toggle",
      tip = "The engine's water: reflections, depth, colour and waves." },
    { key = "waves", label = "Wave height", kind = "strength", tip = "How tall the water's waves rise." },
    { key = "rings", label = "Ripple rings", kind = "strength",
      tip = "The rings where the water meets the shore, rocks and your legs." },
    { heading = "Lights" },
    { key = "lamps", label = "Lamps and lights", kind = "toggle",
      tip = "Lamps, windows, fire and spells lighting what is around them." },
    { key = "light", label = "Light strength", kind = "strength",
      tip = "How strongly they light their surroundings, their spill and their halos by night." },
    { heading = "Atmosphere", column = 2 },
    { key = "atmosphere", label = "Atmosphere", kind = "toggle",
      tip = "The world's light, haze and colour: bloom, haze, the night's mood and the colour grade." },
    { key = "bloom", label = "Bloom", kind = "strength", tip = "The glow around bright things: the sun, fire, spells." },
    { key = "haze", label = "Haze", kind = "strength", tip = "The haze in the distance and the air's light." },
    { key = "night", label = "Night and shade darkness", kind = "strength",
      tip = "How much darker and colder the night (and the shade by day) gets. 0%: no darker than the game's own." },
    { key = "grade", label = "Colour grade", kind = "strength",
      tip = "The warm day and cool night tint, the colour's richness and contrast." },
    { key = "vignette", label = "Vignette", kind = "strength", tip = "The darkening at the screen's edges." },
    { key = "ao", label = "Contact shadows", kind = "strength",
      tip = "Soft shadows where things meet (ambient occlusion)." },
}

local DEFAULTS = {}
for _, option in ipairs(OPTIONS) do
    if option.key then
        DEFAULTS[option.key] = option.kind == "toggle" and true or 1
    end
end

local settings
local controls = {}

local function Value(key)
    local value = settings and settings[key]
    if value == nil then
        return DEFAULTS[key]
    end
    return value
end

-- The choices as the engine reads them.
local function Payload()
    local parts = {}
    for _, option in ipairs(OPTIONS) do
        if option.key then
            local value = Value(option.key)
            if option.kind == "toggle" then
                value = value and 1 or 0
            else
                value = string.format("%.2f", value)
            end
            parts[#parts + 1] = option.key .. "=" .. value
        end
    end
    return table.concat(parts, ",")
end

local function Send()
    if SendAddonMessage and UnitName("player") then
        SendAddonMessage(PREFIX, Payload(), "WHISPER", UnitName("player"))
    end
end

-- A change sends once things rest (a dragged slider would send every step).
local sender = CreateFrame("Frame")
sender:Hide()
sender.left = 0
sender:SetScript("OnUpdate", function(self, elapsed)
    self.left = self.left - elapsed
    if self.left <= 0 then
        self:Hide()
        Send()
    end
end)

local function Changed()
    sender.left = SEND_DELAY
    sender:Show()
end

local function Set(key, value)
    settings[key] = value
    Changed()
end

-- The tab ----------------------------------------------------------------------------------------------------------

local panel = CreateFrame("Frame", "EmberforgeFXPanel", UIParent)
panel.name = "Emberforge FX"
panel:Hide()

local title = panel:CreateFontString(nil, "ARTWORK", "GameFontNormalLarge")
title:SetPoint("TOPLEFT", 16, -16)
title:SetText("Emberforge FX")
local subtitle = panel:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
subtitle:SetPoint("TOPLEFT", title, "BOTTOMLEFT", 0, -8)
subtitle:SetPoint("RIGHT", panel, "RIGHT", -32, 0)
subtitle:SetJustifyH("LEFT")
subtitle:SetText("The Emberforge Engine's looks, your way. 100% is as Emberforge made it. Changes take effect at once.")

local function Percent(value)
    return string.format("%d%%", math.floor(value * 100 + 0.5))
end

-- What may be changed: with the engine off, nothing but the engine's own toggle; with a section's toggle off, its
-- strengths. Greyed out, not hidden.
local function Usable(control)
    local option = control.option
    if option.key == "engine" then
        return true
    end
    if not Value("engine") then
        return false
    end
    return option.kind == "toggle" or not control.section or Value(control.section) and true or false
end

local function Refresh()
    for _, control in ipairs(controls) do
        local option = control.option
        if option.kind == "toggle" then
            control:SetChecked(Value(option.key) and true or false)
        else
            control.refreshing = true
            control:SetValue(Value(option.key))
            control.refreshing = false
            control.value:SetText(Percent(Value(option.key)))
        end
        local on = Usable(control)
        if on then
            control:Enable()
        else
            control:Disable()
        end
        if control.label then
            if on then
                control.label:SetTextColor(1, 0.82, 0)
            else
                control.label:SetTextColor(0.5, 0.5, 0.5)
            end
        end
    end
end

-- Two columns: the engine, the water and the lights; the atmosphere.
local COLUMN_X, TOP = { 16, 320 }, -64
local x, y, section = COLUMN_X[1], TOP, nil
for index, option in ipairs(OPTIONS) do
    if option.column then
        x, y = COLUMN_X[option.column], TOP
    end
    if option.heading then
        local heading = panel:CreateFontString(nil, "ARTWORK", "GameFontNormal")
        heading:SetPoint("TOPLEFT", x, y - 6)
        heading:SetText(option.heading)
        y = y - 28
    elseif option.kind == "toggle" then
        local check = CreateFrame("CheckButton", "EmberforgeFXCheck" .. index, panel, "UICheckButtonTemplate")
        check:SetPoint("TOPLEFT", x + 4, y)
        check.option = option
        check.label = _G[check:GetName() .. "Text"]
        if check.label then
            check.label:SetText(option.label)
        end
        check.tooltipText = option.tip
        check:SetScript("OnClick", function(self)
            Set(option.key, self:GetChecked() and true or false)
            Refresh()
        end)
        controls[#controls + 1] = check
        if option.key ~= "engine" then
            section = option.key
        end
        y = y - 30
    else
        local slider = CreateFrame("Slider", "EmberforgeFXSlider" .. index, panel, "OptionsSliderTemplate")
        slider:SetPoint("TOPLEFT", x + 12, y - 14)
        slider:SetWidth(220)
        slider:SetMinMaxValues(0, 2)
        slider:SetValueStep(0.05)
        slider.option = option
        slider.section = section
        slider.tooltipText = option.tip
        slider.label = _G[slider:GetName() .. "Text"]
        if slider.label then
            slider.label:SetText(option.label)
        end
        local low, high = _G[slider:GetName() .. "Low"], _G[slider:GetName() .. "High"]
        if low then low:SetText("0%") end
        if high then high:SetText("200%") end
        slider.value = slider:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
        slider.value:SetPoint("LEFT", slider, "RIGHT", 8, 0)
        slider:SetScript("OnValueChanged", function(self, value)
            value = math.floor(value * 20 + 0.5) / 20
            self.value:SetText(Percent(value))
            if not self.refreshing and settings and Value(option.key) ~= value then
                Set(option.key, value)
            end
        end)
        controls[#controls + 1] = slider
        y = y - 44
    end
end

local reset = CreateFrame("Button", "EmberforgeFXReset", panel, "UIPanelButtonTemplate")
reset:SetWidth(160)
reset:SetHeight(22)
reset:SetPoint("BOTTOMLEFT", 16, 16)
reset:SetText("Emberforge's own look")
reset:SetScript("OnClick", function()
    for key in pairs(settings) do
        settings[key] = nil
    end
    Refresh()
    Changed()
end)

-- The Interface Options' own buttons: Defaults puts the look back as made; Okay and Cancel keep what is set (it is
-- already in effect).
panel.default = function()
    reset:GetScript("OnClick")()
end
panel.okay = function() end
panel.cancel = function() end
panel:SetScript("OnShow", Refresh)
if InterfaceOptions_AddCategory then
    InterfaceOptions_AddCategory(panel)
end

SLASH_EMBERFORGEFX1 = "/effx"
SlashCmdList.EMBERFORGEFX = function()
    if InterfaceOptionsFrame_OpenToCategory then
        InterfaceOptionsFrame_OpenToCategory(panel)
        InterfaceOptionsFrame_OpenToCategory(panel)     -- the first call opens the frame, the second the tab
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("ADDON_LOADED")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:SetScript("OnEvent", function(_, event, name)
    if event == "ADDON_LOADED" and name == "Emberforge_FX" then
        EmberforgeFXSettings = EmberforgeFXSettings or {}
        settings = EmberforgeFXSettings
    elseif event == "PLAYER_ENTERING_WORLD" then
        settings = settings or EmberforgeFXSettings or {}
        Send()
    end
end)

-- For the tests.
EmberforgeFXDebug = { panel = panel, controls = controls, Payload = Payload, Refresh = Refresh,
    Settings = function() return settings end, sender = sender, reset = reset }
