-- Offline test for the Spellblade's Bind Spell School window (Emberforge_Runes' Spellblade.lua): loads it against a
-- mocked WoW 3.3.5 API whose widgets refuse any method the 3.3.5 client lacks (SetShown, SetSize...), feeds it the
-- server's SB, SBL and SBE messages (src/runes.cpp SendBind) and picks. Run: lua5.1 spellblade_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Runes/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- Widgets: only the methods a 3.3.5 frame, texture or font string has (those the trackers use, and their kin).
local ALLOWED = {}
for name in ([[AddLine ClearAllPoints ClearFocus CreateFontString CreateTexture EnableMouse GetChecked GetFont
    GetFontString GetFrameLevel GetName GetPoint GetStatusBarTexture GetStringWidth GetText GetValue GetWidth GetHeight
    HasFocus Hide HighlightText IsShown LockHighlight RegisterEvent RegisterForDrag SetAllPoints SetAlpha SetAutoFocus
    SetBackdrop SetBackdropBorderColor SetBackdropColor SetBlendMode SetChecked SetClampedToScreen SetDesaturated
    SetFont SetFrameLevel SetFrameStrata SetHeight SetHighlightTexture SetHorizTile SetJustifyH SetMaxLetters
    SetMinMaxValues SetMovable SetOwner SetPoint SetScale SetScript GetScript SetScrollChild SetShadowOffset
    SetStatusBarColor SetStatusBarTexture SetTexCoord SetText SetTextColor SetTexture SetToplevel SetValue
    SetValueStep SetVertexColor SetWidth Show StartMoving StopMovingOrSizing UnlockHighlight UnregisterEvent
    SetJustifyV SetNormalTexture SetPushedTexture GetParent SetParent Enable Disable SetColorRGB
    GetColorRGB SetFontString EnableMouseWheel SetVerticalScroll GetVerticalScroll
    SetTextInsets SetOrientation SetThumbTexture GetThumbTexture RegisterForClicks SetHyperlink]]):gmatch("%S+") do
    ALLOWED[name] = true
end
local Widget = {}
Widget.__index = function(self, key)
    local method = rawget(Widget, key)
    if method then
        return method
    end
    if type(key) == "string" and key:match("^[A-Z]") then
        if not ALLOWED[key] then
            error("the 3.3.5 client has no " .. key, 2)
        end
        return function() end
    end
end
local created = {}
local function NewWidget(kind, name)
    local widget = setmetatable({ kind = kind, shown = true, scripts = {}, text = "", points = {} }, Widget)
    if name then
        _G[name] = widget
        for _, part in ipairs({ "Text", "Low", "High", "Left", "Right", "Middle" }) do
            _G[name .. part] = setmetatable({ kind = "FontString", shown = true, scripts = {}, text = "" }, Widget)
        end
    end
    created[#created + 1] = widget
    return widget
end
function Widget:CreateTexture() return NewWidget("Texture") end
function Widget:CreateFontString() return NewWidget("FontString") end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:GetScript(event) return self.scripts[event] end
function Widget:Show()
    local was = self.shown
    self.shown = true
    if not was and self.scripts.OnShow then
        self.scripts.OnShow(self)
    end
end
function Widget:Hide()
    local was = self.shown
    self.shown = false
    if was and self.scripts.OnHide then
        self.scripts.OnHide(self)
    end
end
function Widget:IsShown() return self.shown and 1 or nil end         -- 1 or nil, as the 3.3.5 client
function Widget:SetText(text) self.text = text end
function Widget:GetText() return self.text end
function Widget:SetFont(path, size, flags)
    if path and (path:match("^Fonts") or path:match("^Interface")) then
        self.font = { path, size, flags }
    end
end
function Widget:GetFont() return self.font and self.font[1], self.font and self.font[2] end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetStatusBarTexture(texture)
    self.barTexture = self.barTexture or NewWidget("Texture")
    self.barTexture.texture = texture
end
function Widget:GetStatusBarTexture() return self.barTexture end
function Widget:SetStatusBarColor(r, g, b) self.color = { r, g, b } end
function Widget:SetMinMaxValues(low, high) self.low, self.high = low, high end
function Widget:SetValue(value)
    self.value = value
    if self.scripts.OnValueChanged then
        self.scripts.OnValueChanged(self, value)
    end
end
function Widget:GetValue() return self.value end
function Widget:SetChecked(checked) self.checked = checked and 1 or nil end
function Widget:GetChecked() return self.checked end
function Widget:SetWidth(width) self.width = width end
function Widget:GetWidth() return self.width or 100 end
function Widget:SetHeight(height) self.height = height end
function Widget:GetHeight() return self.height or 20 end
function Widget:GetName() return self.name end
function Widget:GetFrameLevel() return self.level or 1 end
function Widget:SetFrameLevel(level) self.level = level end
function Widget:SetPoint(...) self.points[#self.points + 1] = { ... } end
function Widget:ClearAllPoints() self.points = {} end
function Widget:GetPoint() local p = self.points[1] or {} return p[1], p[2], p[3], p[4], p[5] end
function Widget:GetStringWidth() return #(self.text or "") * 6 end
function Widget:GetThumbTexture() self.thumb = self.thumb or NewWidget("Texture") return self.thumb end
function Widget:GetFontString() self.fontString = self.fontString or NewWidget("FontString") return self.fontString end
function Widget:SetAlpha(alpha) self.alpha = alpha end
function Widget:SetDesaturated(desaturated) self.desaturated = desaturated end
function Widget:SetVertexColor(...) self.vertex = { ... } end
function Widget:HasFocus() return false end
function Widget:Click() if self.scripts.OnClick then self.scripts.OnClick(self) end end

function CreateFrame(kind, name, parent)
    local widget = NewWidget(kind, name)
    widget.name = name
    widget.parent = parent
    return widget
end

UIParent = NewWidget("Frame", "UIParent")
GameTooltip = NewWidget("GameTooltip", "GameTooltip")
ColorPickerFrame = NewWidget("ColorSelect", "ColorPickerFrame")
OpacitySliderFrame = NewWidget("Slider", "OpacitySliderFrame")
STANDARD_TEXT_FONT = "Fonts\\FRIZQT__.TTF"
UISpecialFrames = {}
tinsert = table.insert
wipe = function(t) for k in pairs(t) do t[k] = nil end return t end
local now = 100
function GetTime() return now end
function UnitName() return "Hero" end
local combat = false
function InCombatLockdown() return combat and 1 or nil end
function UnitAffectingCombat() return combat and 1 or nil end
local sent = {}
function SendAddonMessage(prefix, message) sent[#sent + 1] = prefix .. " " .. message end
function IsAddOnLoaded() return nil end
function ShowUIPanel(frame) frame:Show() end
function FauxScrollFrame_Update() end
function FauxScrollFrame_GetOffset() return 0 end
function FauxScrollFrame_OnVerticalScroll() end
SlashCmdList = {}
local panelOpened = 0
SlashCmdList["EMBERFORGERUNES"] = function() panelOpened = panelOpened + 1 end
local SPELLS = { [133] = { "Fireball", "Interface\\Icons\\Spell_Fire_FlameBolt" },
    [116] = { "Frostbolt", "Interface\\Icons\\Spell_Frost_FrostBolt02" },
    [403] = { "Lightning Bolt", "Interface\\Icons\\Spell_Nature_Lightning" } }
function GetSpellInfo(id)
    local spell = SPELLS[id]
    if spell then
        return spell[1], "", spell[2]
    end
end

dofile(DIR .. "Spellblade.lua")
local D = EmberforgeSpellbladeDebug
local function Receive(message)
    D.OnMessage(message)
end

-- The list arriving in pieces, the window opened by the cast.
Receive("SB,1,0,0,0")
Receive("SBL,403:3,133:0")
Receive("SBL,116:1")
check(D.Frame() == nil, "no window before the list's end")
Receive("SBE")
local frame = D.Frame()
check(frame and frame:IsShown(), "Bind Spell School's cast opens the window")
check(#D.bind.spells == 3 and D.bind.spells[1].id == 133 and D.bind.spells[2].id == 116
    and D.bind.spells[3].id == 403, "the spells sorted by school (Fire, Frost, Nature)")

-- A pick and the bind.
local buttons = {}
for _, widget in ipairs(created) do
    if widget.kind == "Button" and widget.spell then
        buttons[widget.spell] = widget
    end
end
buttons[116].scripts.OnClick(buttons[116], "LeftButton")
check(D.bind.pick[1] == 116, "a click picks the main hand's spell")
buttons[133].scripts.OnClick(buttons[133], "RightButton")
check(D.bind.pick[1] == 133 and D.bind.pick[2] == 0, "without Twin Bind a right click picks the main hand's too")
sent = {}
for _, widget in ipairs(created) do
    if widget.kind == "Button" and widget.text == "Bind" then
        widget.scripts.OnClick(widget)
    end
end
check(sent[1] == "EFRN BIND,133", "Bind sends the pick: " .. tostring(sent[1]))
check(not frame:IsShown(), "and closes the window")

-- Twin Bind: two different spells.
Receive("SB,1,1,133,0")
Receive("SBL,403:3,133:0,116:1")
Receive("SBE")
check(frame:IsShown(), "opened again")
buttons[403].scripts.OnClick(buttons[403], "RightButton")
check(D.bind.pick[2] == 403, "with Twin Bind a right click picks the off hand's")
buttons[403].scripts.OnClick(buttons[403], "LeftButton")
check(D.bind.pick[1] == 403 and D.bind.pick[2] == 0, "one spell is never in both hands")
buttons[116].scripts.OnClick(buttons[116], "RightButton")
sent = {}
for _, widget in ipairs(created) do
    if widget.kind == "Button" and widget.text == "Bind" then
        widget.scripts.OnClick(widget)
    end
end
check(sent[1] == "EFRN BIND,403,116", "Twin Bind sends both: " .. tostring(sent[1]))

-- The list asked for (a bind the server answers): no window unless asked.
Receive("SB,0,0,133,0")
Receive("SBL,133:0")
Receive("SBE")
check(not frame:IsShown(), "the server's answer to a bind does not open the window")
sent = {}
SlashCmdList.EMBERFORGESPELLBLADE("")
check(sent[1] == "EFRN BINDLIST", "/spellblade asks for the list")
Receive("SB,0,0,133,0")
Receive("SBL,133:0")
Receive("SBE")
check(frame:IsShown(), "and opens the window as it comes")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
