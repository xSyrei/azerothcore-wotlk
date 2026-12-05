-- Offline test for the rune trackers (Emberforge_Runes' TrackerData.lua and Trackers.lua): loads them against a
-- mocked WoW 3.3.5 API whose widgets refuse any method the 3.3.5 client lacks (SetShown...), feeds them the server's
-- T messages (src/runes.cpp Track) and works the editor. Run: lua5.1 trackers_test.lua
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
    SetTextInsets SetOrientation SetThumbTexture GetThumbTexture]]):gmatch("%S+") do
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

-- A LibSharedMedia with one texture and one font of another add-on's.
local registered = {}
local lsm = {
    List = function(_, kind)
        return kind == "statusbar" and { "Emberforge Glaze", "ElvUI Norm", "Smooth" } or { "PT Sans Narrow" }
    end,
    Fetch = function(_, kind, name)
        local paths = { ["ElvUI Norm"] = "Interface\\AddOns\\ElvUI\\Media\\Textures\\NormTex",
            ["Smooth"] = "Interface\\AddOns\\SharedMedia\\statusbar\\Smooth",
            ["PT Sans Narrow"] = "Interface\\AddOns\\ElvUI\\Media\\Fonts\\PTSansNarrow.ttf" }
        return paths[name] or registered[name]
    end,
    Register = function(_, kind, name, path) registered[name] = path end,
}
LibStub = function(name, silent) return name == "LibSharedMedia-3.0" and lsm or nil end

EmberforgeRunesCatalog = { { id = 72, name = "Rune of the Plaguefield", icon = "Ability_Rune_Plaguefield" },
    { id = 65, name = "Rune of the Thousand Whispers", icon = "Ability_Rune_ThousandWhispers" },
    { id = 44, name = "Rune of Ember's Wrath", icon = "Ability_Rune_EmbersWrath" } }

dofile(DIR .. "TrackerData.lua")
dofile(DIR .. "Trackers.lua")
local T = EmberforgeTrackers
local events
for _, widget in ipairs(created) do
    if widget.scripts.OnEvent and widget.name ~= "EmberforgeTrackersMinimapButton" then
        events = widget
    end
end
local ticker
for _, widget in ipairs(created) do
    if widget.scripts.OnUpdate and not widget.name then
        ticker = ticker or widget
    end
end
local function Message(text)
    events.scripts.OnEvent(events, "CHAT_MSG_ADDON", "EFRN", text, "WHISPER", "Hero")
end
local function Tick(seconds)
    now = now + seconds
    ticker.scripts.OnUpdate(ticker, seconds)
end
events.scripts.OnEvent(events, "PLAYER_LOGIN")

-- Messages.
local parsed = T.Parse("T,72:1:7:10:0;65:1:2.5:5:12.3")
check(#parsed == 2 and parsed[1].id == "72:1" and parsed[1].value == 7 and parsed[1].most == 10
    and parsed[2].left == 12.3 and parsed[2].value == 2.5, "the server's message is read")
check(#T.Parse("T") == 0 and #T.Parse("S,1,2") == 0 and #T.Parse("T,bad") == 0, "an empty or foreign message: none")

-- Text.
check(T.Format("{name} {value} / {max} ({pct}%) {missing}", "Rot", 7, 10, 0) == "Rot 7 / 10 (70%) 3",
    "the tokens fill in")
check(T.Format("{time}", "x", 1, 5, 12.34) == "12s" and T.Format("{time}", "x", 1, 5, 4.3) == "4.3s"
    and T.Format("{time}", "x", 1, 5, 0) == "", "times read as seconds, nothing when none")
check(T.Format("{remain}", "Orb", 12, 12, 0) == "Ready" and T.Format("{remain}", "Orb", 9, 12, 0) == "3.0s",
    "the Orb's return: seconds, then Ready")

-- Bars.
Message("T,72:1:7:10:0;65:1:3:5:12")
check(T.order[1] == "72:1" and T.order[2] == "65:1", "both trackers are active, in the server's order")
Tick(0.016)
local rotBar
for _, widget in ipairs(created) do
    if widget.kind == "Frame" and widget.id == "72:1" and widget.status then
        rotBar = widget
    end
end
check(rotBar ~= nil and rotBar.shown, "the Rot bar shows")
check(rotBar.status.high > 9.9 and rotBar.status.value == 7, "it fills to 7 of 10")
check(rotBar.texts.RIGHT.text == "7 / 10" and rotBar.texts.LEFT.text == "Rot", "its texts")
check(rotBar.status.barTexture.texture == "Interface\\AddOns\\Emberforge_Runes\\Art\\TrackerGlaze",
    "the default UI's texture by default")
local breaks = 0
for _, line in ipairs(rotBar.breaks) do
    breaks = breaks + (line.shown and 1 or 0)
end
check(breaks == 9, "a break line between each of the 10 steps")
check(rotBar.markers[1] and rotBar.markers[1].label.text == "Ripe", "Rot's Ripe marker")
Message("T,72:1:10:10:0;65:1:3:5:12")
Tick(0.5)
check(rotBar.glow.shown, "a full bar glows")

-- A time counted down between messages (Ember's Wrath's Cinder Wound).
Message("T,44:1:6:6:6")
Tick(0.016)
local wound
for _, widget in ipairs(created) do
    if widget.id == "44:1" and widget.status then
        wound = widget
    end
end
check(wound and wound.shown and math.abs(wound.status.value - 6) < 0.1, "a window starts full")
Tick(2)
check(math.abs(wound.status.value - 4) < 0.1 and wound.texts.RIGHT.text == "4.0s", "and counts down by itself")
check(not rotBar.shown or T.active["72:1"] == nil, "a rune no longer sent: its bar goes")

-- Show rules: when not empty, in combat.
Message("T,72:1:0:10:0")
local rot = T.Settings("72:1")
rot.show = "active"
T.Refresh()
Tick(0.2)
check(not rotBar.shown, "When not empty: an empty Rot bar hides")
Message("T,72:1:4:10:0")
Tick(0.2)
check(rotBar.shown, "and comes back with Rot")
rot.show = "combat"
T.Refresh()
Tick(0.2)
check(not rotBar.shown, "In combat: hidden out of combat")
combat = true
events.scripts.OnEvent(events, "PLAYER_REGEN_DISABLED")
check(rotBar.shown, "shown in combat")
combat = false
rot.show = "always"

-- As a buff.
rot.asBuff = true
T.Refresh()
Tick(0.016)
local buff
for _, widget in ipairs(created) do
    if widget.id == "72:1" and widget.count then
        buff = widget
    end
end
check(buff and buff.shown and not rotBar.shown, "Display as buff: an icon instead of the bar")
check(buff.count.text == "4", "with its count")
rot.asBuff = false
T.Refresh()

-- Textures and fonts: ours, the game's, and other add-ons' through LibSharedMedia.
local textures = T.Media("statusbar")
local names = {}
for _, entry in ipairs(textures) do
    names[entry[1]] = entry
end
check(names["Emberforge Glaze"] and not names["Emberforge Glaze"][3], "our textures are listed first")
check(names["ElvUI Norm"] and names["ElvUI Norm"][3] and names["Smooth"], "other add-ons' textures are listed")
check(names["PT Sans Narrow"] == nil and T.Media("font")[#T.Media("font")][1] == "PT Sans Narrow",
    "other add-ons' fonts are listed")
check(registered["Emberforge Glaze"] and registered["Emberforge Cinzel"], "ours are shared back to other add-ons")
rot.texture = "Smooth"
rot.font = "PT Sans Narrow"
T.Refresh()
Tick(0.016)
check(rotBar.status.barTexture.texture == "Interface\\AddOns\\SharedMedia\\statusbar\\Smooth",
    "a shared texture is used")
check(rotBar.texts.LEFT.font[1] == "Interface\\AddOns\\ElvUI\\Media\\Fonts\\PTSansNarrow.ttf",
    "a shared font is used")
rot.texture = "Gone Texture"
T.Refresh()
check(rotBar.status.barTexture.texture == "Interface\\AddOns\\Emberforge_Runes\\Art\\TrackerGlaze",
    "a texture no longer shared falls back to the skin's")

-- Share strings.
rot.width = 300
rot.marks[#rot.marks + 1] = { value = 5, label = "Half", color = { 0.1, 0.2, 0.3 } }
local text = T.Export(rot)
check(text:sub(1, 5) == "EFT1:", "a share string")
local back = T.Import(text, "72:1")
check(back and back.width == 300 and back.marks[2].label == "Half" and back.marks[2].color[3] == 0.3
    and back.font == "PT Sans Narrow", "it reads back exactly")
check(T.Import("return os.exit()", "72:1") == nil and T.Import("EFT1:s999999:x", "72:1") == nil
    and T.Import("EFT1:tn1;", "72:1") == nil, "anything else is refused")
local partial = T.Import("EFT1:ts5:widthn260;s5:colors3:rede", "72:1")
check(partial and partial.width == 260 and type(partial.color) == "table", "a wrong type keeps the default")
check(T.Reset("72:1").width == 220, "Reset: the defaults again")

-- The editor: /runes bars opens it, /runes alone is still the rune panel.
SlashCmdList["EMBERFORGERUNES"]("")
check(panelOpened == 1, "/runes opens the rune panel")
SlashCmdList["EMBERFORGERUNES"]("bars")
local editor = EmberforgeTrackerEditor
check(editor and editor.shown, "/runes bars opens the tracker editor")
check(editor.rows[1] and editor.rows[1].shown and editor.rows[1].id == "72:1", "a list row for each active tracker")
check(editor.rows[1].name.text == "Rot" and editor.rows[1].selected, "the first one is selected")
check(editor.headers[1].text.text == "Plaguefield", "grouped under its rune")
check(#editor.tabs == 5 and editor.pages[1].shown and not editor.pages[2].shown, "five option tabs, Display first")
editor.tabs[4]:Click()
check(editor.pages[4].shown and not editor.pages[1].shown, "a tab shows its page")
Tick(0.016)
check(rotBar.shown, "the bars show while the editor is open")
local filled = editor.previewBar.status.value
Tick(0.7)
check(editor.previewBar.shown and editor.previewBar.status.high > 9.9 and filled ~= editor.previewBar.status.value,
    "a preview of the selected tracker, filling and draining to its real maximum")
check(editor.rows[1].value.text == "4 / 10", "the list shows each tracker's value")
rot = T.Settings("72:1")
rot.asBuff = true
editor.Select("72:1")
check(editor.previewBuff.shown and not editor.previewBar.shown and editor.rows[1].sub.text:match("^Buff icon"),
    "as a buff, the preview is an icon")
rot.asBuff = false
editor.Select("72:1")
local clicked = 0
for _, widget in ipairs(created) do
    if widget.kind == "Button" and widget.scripts.OnClick and widget.parent ~= nil
        and widget ~= EmberforgeTrackerEditor then
        local ok, problem = pcall(widget.scripts.OnClick, widget)
        if not ok then
            check(false, "a click in the editor: " .. tostring(problem))
        end
        clicked = clicked + 1
    end
end
check(clicked > 10, "every editor button clicks without an error (" .. clicked .. ")")
check(not editor.shown, "its close button closes it")       -- the loop clicked it
editor:Show()
SlashCmdList["EMBERFORGERUNEBARS"]()
check(not editor.shown, "/runebars closes it again")

-- The minimap button opens and closes the editor too.
local mapButton = EmberforgeTrackersMinimapButton
check(mapButton ~= nil, "a minimap button for the trackers")
local wasShown = editor.shown
mapButton.scripts.OnClick(mapButton, "LeftButton")
check(editor.shown ~= wasShown, "the minimap button toggles the editor")

if failures > 0 then
    print(failures .. " failed")
    os.exit(1)
end
print("all passed")
