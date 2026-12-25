-- Emberforge Meter: the settings window (/meters, or the cog on a meter's title bar). A list of sections on the left;
-- each is a page of checkboxes, sliders, dropdowns and colour swatches; its own scale and a close button at the top.
-- Every change is saved per character and applied to every window at once (M.SetOption). The Bars and Text pages
-- show a live preview (a small meter drawn with the current settings). The Windows page lists the meter windows:
-- create, show or hide, reset place, ungroup, delete.
local M = EmberforgeMeter
local S = M.S

local W, H = 800, 540
local TOP_H, NAV_W = 28, 170
local PAGE_X = NAV_W + 28
local COLUMN_2 = PAGE_X + 300
local CONTROL_W = 170
local LINE = 30

local opt = { pages = {}, nav = {}, controls = {} }
M.optionsState = opt

local frame = CreateFrame("Frame", "EmberforgeMeterOptions", UIParent)
M.options = frame
frame:SetWidth(W)
frame:SetHeight(H)
frame:SetPoint("CENTER")
frame:SetFrameStrata("DIALOG")
frame:SetClampedToScreen(true)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", function(self) self:StartMoving() end)
frame:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
M.Backdrop(frame)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeMeterOptions")

local top = M.Flat(frame, "BORDER", S.TITLE_BACK)
top:SetPoint("TOPLEFT", 1, -1)
top:SetPoint("TOPRIGHT", -1, -1)
top:SetHeight(TOP_H)
local heading = M.Text(frame, 13, S.GOLD, S.TITLE_FONT)
heading:SetPoint("TOP", 0, -1 - (TOP_H - 17) / 2)
heading:SetText("Emberforge Meter: Settings")
local close = M.GlyphButton(frame, "Close", nil, function() frame:Hide() end)
close:SetPoint("TOPRIGHT", -8, -1 - (TOP_H - S.BUTTON) / 2)

local navBack = M.Flat(frame, "BACKGROUND", { 0, 0, 0, 0.3 })
navBack:SetPoint("TOPLEFT", 1, -TOP_H - 1)
navBack:SetPoint("BOTTOMLEFT", 1, 1)
navBack:SetWidth(NAV_W)

local refreshing = false

-- Controls ------------------------------------------------------------------------------------------------------------

local function ControlName(path)
    return "EmberforgeMeterOption_" .. path:gsub("%.", "_")
end

local function Set(control, value)
    if refreshing then
        return
    end
    if control.def.set then
        control.def.set(value)
    else
        M.SetOption(control.def.path, value)
    end
    opt.Refresh()
end

local function Label(parent, text, x, y, size, color)
    local label = M.Text(parent, size or 12, color or S.WHITE)
    label:SetPoint("TOPLEFT", x, y)
    label:SetText(text)
    return label
end

local function FlatButton(parent, name, text, width, onClick)
    local button = CreateFrame("Button", name, parent)
    button:SetWidth(width)
    button:SetHeight(22)
    M.Backdrop(button, { 1, 1, 1, 0.07 }, { 1, 1, 1, 0.16 })
    button.text = M.Text(button, 12)
    button.text:SetPoint("CENTER")
    button.text:SetText(text)
    button:SetScript("OnEnter", function(self) self:SetBackdropColor(1, 0.82, 0.38, 0.22) end)
    button:SetScript("OnLeave", function(self) self:SetBackdropColor(1, 1, 1, 0.07) end)
    button:SetScript("OnClick", onClick)
    return button
end
M.FlatButton = FlatButton

local function Check(page, def, x, y)
    local box = CreateFrame("Button", ControlName(def.path), page)
    box:SetWidth(18)
    box:SetHeight(18)
    box:SetPoint("TOPLEFT", x, y - 2)
    M.Backdrop(box, { 0, 0, 0, 0.6 }, { 1, 1, 1, 0.3 })
    box.mark = box:CreateTexture(nil, "ARTWORK")
    box.mark:SetPoint("TOPLEFT", 2, -2)
    box.mark:SetPoint("BOTTOMRIGHT", -2, 2)
    box.mark:SetTexture(S.ART .. "Check")
    box.mark:SetVertexColor(unpack(S.GOLD))
    box.label = Label(page, def.label, x + 26, y - 4)
    box.def = def
    box:SetScript("OnClick", function(self) Set(self, not M.GetOption(def.path)) end)
    -- def.disabled(): greyed out and not clickable (Italic for a game font); def.labelFor(): the label as it reads now.
    box.Update = function(self)
        local off = def.disabled and def.disabled()
        if M.GetOption(def.path) and not off then
            self.mark:Show()
        else
            self.mark:Hide()
        end
        self:EnableMouse(not off)
        local shade = off and 0.45 or 1
        self.label:SetTextColor(S.WHITE[1] * shade, S.WHITE[2] * shade, S.WHITE[3] * shade)
        self.label:SetText(def.labelFor and def.labelFor() or def.label)
    end
    return box
end

local function Round(value, step)
    value = math.floor(value / step + 0.5) * step
    return tonumber(string.format("%.2f", value))
end

local function Slider(page, def, x, y)
    Label(page, def.label, x, y - 4)
    local slider = CreateFrame("Slider", ControlName(def.path), page)
    slider:SetOrientation("HORIZONTAL")
    slider:SetWidth(CONTROL_W - 50)
    slider:SetHeight(14)
    slider:SetPoint("TOPLEFT", x + 120, y - 5)
    slider:SetMinMaxValues(def.min, def.max)
    slider:SetValueStep(def.step)
    slider:EnableMouse(true)
    slider:EnableMouseWheel(true)
    local track = M.Flat(slider, "BACKGROUND", { 1, 1, 1, 0.14 })
    track:SetPoint("LEFT")
    track:SetPoint("RIGHT")
    track:SetHeight(6)
    slider:SetThumbTexture(S.FLAT)
    local thumb = slider:GetThumbTexture()
    if thumb then
        thumb:SetVertexColor(unpack(S.GOLD))
        thumb:SetWidth(8)
        thumb:SetHeight(14)
    end
    slider.valueText = M.Text(page, 12, S.GOLD)
    slider.valueText:SetPoint("LEFT", slider, "RIGHT", 10, 0)
    slider.def = def
    slider:SetScript("OnValueChanged", function(self, value)
        value = Round(value, def.step)
        self.valueText:SetText(string.format(def.format or "%s", value * (def.shown or 1)))
        if value ~= M.GetOption(def.path) then
            Set(self, value)
        end
    end)
    slider:SetScript("OnMouseWheel", function(self, delta)
        local value = math.min(def.max, math.max(def.min, (M.GetOption(def.path) or def.min) + delta * def.step))
        self:SetValue(value)
    end)
    slider.Update = function(self)
        local value = M.GetOption(def.path) or def.min
        self:SetValue(value)
        self.valueText:SetText(string.format(def.format or "%s", value * (def.shown or 1)))
    end
    return slider
end

local function Dropdown(page, def, x, y)
    Label(page, def.label, x, y - 4)
    local button = FlatButton(page, ControlName(def.path), "", CONTROL_W - 10, nil)
    button:SetPoint("TOPLEFT", x + 120, y)
    button.text:ClearAllPoints()
    button.text:SetPoint("LEFT", 8, 0)
    button.arrow = button:CreateTexture(nil, "ARTWORK")
    button.arrow:SetWidth(10)
    button.arrow:SetHeight(10)
    button.arrow:SetPoint("RIGHT", -6, 0)
    button.arrow:SetTexture(S.ART .. "Down")
    button.def = def
    button.Items = function(self)
        local items = {}
        for _, choice in ipairs(def.choices) do
            items[#items + 1] = { text = choice[2], checked = M.GetOption(def.path) == choice[1],
                func = function() Set(self, choice[1]) end }
        end
        return items
    end
    button:SetScript("OnClick", function(self) M.MenuOpen(self, self:Items()) end)
    button.Update = function(self)
        local value = M.GetOption(def.path)
        for _, choice in ipairs(def.choices) do
            if choice[1] == value then
                self.text:SetText(choice[2])
            end
        end
    end
    return button
end

local function Swatch(page, def, x, y)
    Label(page, def.label, x, y - 4)
    local button = CreateFrame("Button", ControlName(def.path), page)
    button:SetWidth(40)
    button:SetHeight(18)
    button:SetPoint("TOPLEFT", x + 120, y - 2)
    M.Backdrop(button, { 0, 0, 0, 1 }, { 1, 1, 1, 0.4 })
    button.color = M.Flat(button, "ARTWORK", { 1, 1, 1, 1 })
    button.color:SetPoint("TOPLEFT", 2, -2)
    button.color:SetPoint("BOTTOMRIGHT", -2, 2)
    button.def = def
    button:SetScript("OnClick", function(self)
        local color = M.GetOption(def.path)
        local previous = { color[1], color[2], color[3] }
        local function Apply()
            local r, g, b = ColorPickerFrame:GetColorRGB()
            Set(self, { r, g, b })
        end
        ColorPickerFrame:Hide()                     -- a picker already open for another swatch is closed first
        ColorPickerFrame.hasOpacity = false
        ColorPickerFrame.func = Apply
        ColorPickerFrame.opacityFunc = Apply
        ColorPickerFrame.cancelFunc = function() Set(self, previous) end
        ColorPickerFrame:SetColorRGB(color[1], color[2], color[3])
        ColorPickerFrame.previousValues = previous
        ShowUIPanel(ColorPickerFrame)
    end)
    button.Update = function(self)
        local color = M.GetOption(def.path)
        self.color:SetVertexColor(color[1], color[2], color[3])
    end
    return button
end

-- A live preview: a small meter (title bar and three rows) drawn with the current Bars, Text and Window settings.
local PREVIEW_W = 280
local SAMPLES = {
    { "Syrei", 1, true, "Interface\\Icons\\Spell_Shadow_ShadowWordPain", "644.8K", "(23.0K, 38.5%)" },
    { "Kaelith", 0.79, false, "Interface\\Icons\\Spell_Fire_FlameBolt", "512.3K", "(18.7K, 30.6%)" },
    { "Brannoc", 0.73, false, "Interface\\Icons\\Ability_Warrior_Cleave", "468.2K", "(18.0K, 27.9%)" },
}

local function Preview(page, def, x, y)
    local box = CreateFrame("Frame", "EmberforgeMeterOptionsPreview" .. def.key, page)
    box:SetPoint("TOPLEFT", x, y - 18)
    box:SetWidth(PREVIEW_W)
    M.Backdrop(box, { S.BACK[1], S.BACK[2], S.BACK[3], 0.8 }, S.EDGE)
    Label(page, "Preview", x, y, 12, S.MUTED)
    local titleBar = M.Flat(box, "BORDER", S.TITLE_BACK)
    titleBar:SetPoint("TOPLEFT", 1, -1)
    titleBar:SetPoint("TOPRIGHT", -1, -1)
    titleBar:SetHeight(S.TITLE_H)
    box.title = M.Text(box, 13)
    box.title:SetPoint("LEFT", titleBar, "LEFT", 6, 0)
    box.title:SetPoint("RIGHT", titleBar, "RIGHT", -40, 0)
    box.title:SetJustifyH("LEFT")
    box.clock = M.Text(box, 12, S.MUTED)
    box.clock:SetPoint("RIGHT", titleBar, "RIGHT", -6, 0)
    box.clock:SetText("1:42")
    box.rows = {}
    for index, sample in ipairs(SAMPLES) do
        local row = M.NewRow(box, box:GetName() .. "Row" .. index)
        row:EnableMouse(false)
        row.icon:SetTexture(sample[4])
        box.rows[index] = row
    end
    box.def = def
    box.Update = function(self)
        local db = M.db
        local b, t = db.bars, db.title
        self:SetBackdropColor(S.BACK[1], S.BACK[2], S.BACK[3], db.window.alpha)
        M.ApplyText(self.title, t)
        M.ApplyText(self.clock, t, t.size - 1, S.MUTED)
        self.title:SetText("Damage Done  " .. S.TITLE_MUTED_CODE .. "Cleave Training Dummy|r")
        for index, row in ipairs(self.rows) do
            local sample = SAMPLES[index]
            M.RowLook(row, b, db.text)
            row:ClearAllPoints()
            row:SetPoint("TOPLEFT", self, "TOPLEFT", S.PAD, -S.TITLE_H - S.PAD - (index - 1) * (b.height + b.spacing))
            row:SetPoint("RIGHT", self, "RIGHT", -S.PAD, 0)
            M.RowBar(row, M.RowColor(sample[1], sample[3]), b, sample[2])
            M.RowTexts(row, b.rank and index or nil, sample[1], sample[5], sample[6])
            row:Show()
        end
        self:SetHeight(S.TITLE_H + S.PAD * 2 + 3 * b.height + 2 * b.spacing + 2)
    end
    return box
end

-- Pages ---------------------------------------------------------------------------------------------------------------

local function Choices(...)
    local list = {}
    for i = 1, select("#", ...), 2 do
        list[#list + 1] = { select(i, ...), select(i + 1, ...) }
    end
    return list
end

local OUTLINES = Choices("none", "None", "thin", "Thin", "thick", "Thick", "mono", "Monochrome")
local FontChoices = {}
for _, font in ipairs(M.FONTS) do
    FontChoices[#FontChoices + 1] = { font.key, font.name }
end
local function BoldLabel(section)
    return function()
        return M.FontHasStyles(M.db[section].font) and "Bold" or "Bold (thick outline)"
    end
end
local function NoItalic(section)
    return function() return not M.FontHasStyles(M.db[section].font) end
end

local PAGES = {
    { key = "general", name = "General", text = "How the meter counts, how numbers read and when fights are cleared.",
        controls = {
            { kind = "header", label = "General" },
            { kind = "slider", path = "general.interval", label = "Update interval", min = 0.1, max = 1, step = 0.05,
                format = "%.2f sec" },
            { kind = "slider", path = "general.wheel", label = "Wheel speed", min = 1, max = 6, step = 1,
                format = "%d rows" },
            { kind = "dropdown", path = "general.numbers", label = "Number format",
                choices = Choices("short", "Short: 12.3K", "precise", "Precise: 12.35K", "full", "Full: 12,345") },
            { kind = "dropdown", path = "general.timeMeasure", label = "Time measure",
                choices = Choices("active", "Active time", "fight", "Fight time") },
            { kind = "column" },
            { kind = "header", label = "Fights" },
            { kind = "slider", path = "general.segments", label = "Fights kept", min = 1, max = 25, step = 1,
                format = "%d" },
            { kind = "dropdown", path = "general.erase", label = "Erase data", choices = Choices("manual", "Manually",
                "instance", "Entering an instance", "ask", "Ask in an instance") },
            { kind = "button", label = "Clear all fights now", func = function() M.ClearAll() end },
        } },
    { key = "bars", name = "Bars", text = "The rows' bars: how strong, how thick, their texture and colours.",
        controls = {
            { kind = "header", label = "Look" },
            { kind = "slider", path = "bars.alpha", label = "Opacity", min = 0.1, max = 1, step = 0.05,
                format = "%d%%", shown = 100 },
            { kind = "slider", path = "bars.brightness", label = "Brightness", min = 0.2, max = 1.2, step = 0.05,
                format = "%d%%", shown = 100 },
            { kind = "slider", path = "bars.saturation", label = "Saturation", min = 0, max = 1.5, step = 0.05,
                format = "%d%%", shown = 100 },
            { kind = "slider", path = "bars.height", label = "Thickness", min = 12, max = 32, step = 1,
                format = "%d px" },
            { kind = "slider", path = "bars.spacing", label = "Spacing", min = 0, max = 6, step = 1, format = "%d px" },
            { kind = "slider", path = "bars.track", label = "Background", min = 0, max = 0.4, step = 0.01,
                format = "%d%%", shown = 100 },
            { kind = "dropdown", path = "bars.texture", label = "Texture", choices = Choices("flat", "Flat",
                "gradient", "Gradient", "blizzard", "Blizzard", "raid", "Raid", "skills", "Skills") },
            { kind = "preview", key = "bars" },
            { kind = "column" },
            { kind = "header", label = "Colour" },
            { kind = "dropdown", path = "bars.colorBy", label = "Colour by",
                choices = Choices("palette", "Player palette", "single", "One colour") },
            { kind = "swatch", path = "bars.singleColor", label = "One colour" },
            { kind = "check", path = "bars.ownColored", label = "Your bar in its own colour" },
            { kind = "swatch", path = "bars.ownColor", label = "Your bar colour" },
            { kind = "header", label = "Show" },
            { kind = "check", path = "bars.icons", label = "Icons" },
            { kind = "slider", path = "bars.iconSize", label = "Icon size", min = 0.5, max = 1, step = 0.05,
                format = "%d%%", shown = 100 },
            { kind = "check", path = "bars.rank", label = "Rank number" },
            { kind = "check", path = "bars.total", label = "Total" },
            { kind = "check", path = "bars.perSecond", label = "Per second" },
            { kind = "check", path = "bars.percent", label = "Percent" },
        } },
    { key = "text", name = "Text", text = "Fonts, sizes and colours of the rows and the title bar.", controls = {
        { kind = "header", label = "Row text" },
        { kind = "dropdown", path = "text.font", label = "Font", choices = FontChoices },
        { kind = "slider", path = "text.size", label = "Size", min = 8, max = 20, step = 1, format = "%d" },
        { kind = "check", path = "text.bold", label = "Bold", labelFor = BoldLabel("text") },
        { kind = "check", path = "text.italic", label = "Italic", disabled = NoItalic("text") },
        { kind = "dropdown", path = "text.outline", label = "Outline", choices = OUTLINES },
        { kind = "check", path = "text.shadow", label = "Shadow" },
        { kind = "slider", path = "text.shadowStrength", label = "Shadow strength", min = 0.1, max = 1, step = 0.05,
            format = "%d%%", shown = 100 },
        { kind = "swatch", path = "text.color", label = "Name and total" },
        { kind = "swatch", path = "text.muted", label = "Rank and brackets" },
        { kind = "column" },
        { kind = "header", label = "Title text" },
        { kind = "dropdown", path = "title.font", label = "Font", choices = FontChoices },
        { kind = "slider", path = "title.size", label = "Size", min = 8, max = 18, step = 1, format = "%d" },
        { kind = "check", path = "title.bold", label = "Bold", labelFor = BoldLabel("title") },
        { kind = "check", path = "title.italic", label = "Italic", disabled = NoItalic("title") },
        { kind = "dropdown", path = "title.outline", label = "Outline", choices = OUTLINES },
        { kind = "check", path = "title.shadow", label = "Shadow" },
        { kind = "swatch", path = "title.color", label = "Colour" },
        { kind = "preview", key = "text" },
    } },
    { key = "title", name = "Title Bar", text = "Which buttons the title bar shows (its text: the Text page).",
        controls = {
            { kind = "header", label = "Buttons" },
            { kind = "check", path = "title.mode", label = "Mode" },
            { kind = "check", path = "title.segment", label = "Fight" },
            { kind = "check", path = "title.report", label = "Report (also in the mode menu)" },
            { kind = "check", path = "title.settings", label = "Settings" },
            { kind = "check", path = "title.reset", label = "Clear all fights (also in the fight menu)" },
            { kind = "check", path = "title.close", label = "Close" },
        } },
    { key = "window", name = "Window", text = "Background, border, scale and mouse.", controls = {
        { kind = "header", label = "Look" },
        { kind = "slider", path = "window.alpha", label = "Background", min = 0, max = 1, step = 0.05,
            format = "%d%%", shown = 100 },
        { kind = "check", path = "window.border", label = "Border" },
        { kind = "slider", path = "window.scale", label = "Scale", min = 0.6, max = 1.6, step = 0.05,
            format = "%.2f" },
        { kind = "column" },
        { kind = "header", label = "Mouse" },
        { kind = "check", path = "window.locked", label = "Locked", set = function(v) M.SetLocked(v) end },
        { kind = "check", path = "window.clickThrough", label = "Click-through in combat" },
    } },
    { key = "tooltips", name = "Tooltips", text = "The tooltip shown over a row.", controls = {
        { kind = "header", label = "Tooltips" },
        { kind = "dropdown", path = "tooltips.anchor", label = "Anchor",
            choices = Choices("side", "Beside the window", "cursor", "At the cursor", "above", "Above the row") },
        { kind = "slider", path = "tooltips.spells", label = "Abilities shown", min = 0, max = 10, step = 1,
            format = "%d" },
    } },
    { key = "windows", name = "Windows", text = "Every meter window: each has its own mode and fight.", controls = {} },
}
M.OPTION_PAGES = PAGES

local MAKERS = { check = Check, slider = Slider, dropdown = Dropdown, swatch = Swatch, preview = Preview }

local function BuildPage(def)
    local page = CreateFrame("Frame", "EmberforgeMeterOptionsPage" .. def.key, frame)
    page:SetPoint("TOPLEFT", frame, "TOPLEFT", 0, -TOP_H)
    page:SetPoint("BOTTOMRIGHT")
    page.controls = {}
    Label(page, def.name, PAGE_X, -16, 17, S.GOLD)
    Label(page, def.text, PAGE_X, -40, 12, S.MUTED)
    local x, y = PAGE_X, -80
    for _, control in ipairs(def.controls) do
        if control.kind == "column" then
            x, y = COLUMN_2, -80
        elseif control.kind == "header" then
            Label(page, control.label, x, y, 14, S.GOLD)
            y = y - 28
        elseif control.kind == "button" then
            FlatButton(page, nil, control.label, 200, control.func):SetPoint("TOPLEFT", x, y)
            y = y - LINE
        else
            page.controls[#page.controls + 1] = MAKERS[control.kind](page, control, x, y)
            y = y - LINE
        end
    end
    page:Hide()
    return page
end

-- The Windows page: a line per window, and Create.
local function BuildWindowsPage(page)
    page.lines = {}
    for index = 1, 10 do
        local y = -80 - (index - 1) * 30
        local line = {}
        line.text = Label(page, "", PAGE_X, y - 4, 12)
        line.show = FlatButton(page, "EmberforgeMeterOptionsShow" .. index, "Hide", 64, function()
            local window = M.windows[index]
            M.SetShown(window, not window.frame:IsShown())
        end)
        line.show:SetPoint("TOPLEFT", PAGE_X + 230, y)
        line.place = FlatButton(page, "EmberforgeMeterOptionsPlace" .. index, "Reset place", 92,
            function() M.ResetPosition(index) end)
        line.place:SetPoint("TOPLEFT", PAGE_X + 300, y)
        line.ungroup = FlatButton(page, "EmberforgeMeterOptionsUngroup" .. index, "Ungroup", 72, function()
            M.Ungroup(M.db.windows, index)
            opt.Refresh()
        end)
        line.ungroup:SetPoint("TOPLEFT", PAGE_X + 398, y)
        line.delete = FlatButton(page, "EmberforgeMeterOptionsDelete" .. index, "Delete", 64,
            function() M.DeleteWindow(index) end)
        line.delete:SetPoint("TOPLEFT", PAGE_X + 476, y)
        page.lines[index] = line
    end
    page.create = FlatButton(page, "EmberforgeMeterOptionsCreate", "Create window", 140, function() M.NewWindow() end)
    page.create:SetPoint("BOTTOMLEFT", PAGE_X, 24)
    page.Update = function()
        for index, line in ipairs(page.lines) do
            local conf = M.db.windows[index]
            local parts = { line.text, line.show, line.place, line.ungroup, line.delete }
            for _, part in ipairs(parts) do
                if conf then
                    part:Show()
                else
                    part:Hide()
                end
            end
            if conf then
                local window = M.windows[index]
                local shown = window and window.frame:IsShown()
                line.text:SetText("#" .. index .. "  " .. M.Mode(conf.mode).name
                    .. (conf.group and (S.MUTED_CODE .. "  (joined)|r") or ""))
                line.show.text:SetText(shown and "Hide" or "Show")
                line.ungroup:EnableMouse(conf.group ~= nil)
                line.ungroup.text:SetTextColor(conf.group and 1 or 0.5, conf.group and 1 or 0.5,
                    conf.group and 1 or 0.5)
            end
        end
    end
end

local function NavButton(def, index)
    local button = CreateFrame("Button", "EmberforgeMeterOptionsNav" .. def.key, frame)
    button:SetWidth(NAV_W - 12)
    button:SetHeight(26)
    button:SetPoint("TOPLEFT", 7, -TOP_H - 12 - (index - 1) * 28)
    button.back = M.Flat(button, "BACKGROUND", S.HIGHLIGHT)
    button.back:SetAllPoints()
    button.back:Hide()
    button.accent = M.Flat(button, "BORDER", S.GOLD)
    button.accent:SetWidth(3)
    button.accent:SetPoint("TOPLEFT")
    button.accent:SetPoint("BOTTOMLEFT")
    button.text = M.Text(button, 13)
    button.text:SetPoint("LEFT", 14, 0)
    button.text:SetText(def.name)
    button:SetScript("OnEnter", function(self) self.back:Show() end)
    button:SetScript("OnLeave", function(self)
        if opt.current ~= def.key then
            self.back:Hide()
        end
    end)
    button:SetScript("OnClick", function() M.ShowPage(def.key) end)
    button.key = def.key
    opt.nav[#opt.nav + 1] = button
end

for index, def in ipairs(PAGES) do
    NavButton(def, index)
end

-- The settings window's own scale, at the top left.
local scaleLabel = Label(frame, "Scale", 12, -7, 11, S.MUTED)
local scale = CreateFrame("Slider", "EmberforgeMeterOptionsScale", frame)
scale:SetOrientation("HORIZONTAL")
scale:SetWidth(100)
scale:SetHeight(12)
scale:SetPoint("LEFT", scaleLabel, "RIGHT", 8, 0)
scale:SetMinMaxValues(0.7, 1.5)
scale:SetValueStep(0.05)
scale:EnableMouse(true)
local scaleTrack = M.Flat(scale, "BACKGROUND", { 1, 1, 1, 0.14 })
scaleTrack:SetAllPoints()
scale:SetThumbTexture(S.FLAT)
local scaleThumb = scale:GetThumbTexture()
if scaleThumb then
    scaleThumb:SetVertexColor(unpack(S.GOLD))
    scaleThumb:SetWidth(6)
    scaleThumb:SetHeight(12)
end
local scaleValue = M.Text(frame, 11, S.GOLD)
scaleValue:SetPoint("LEFT", scale, "RIGHT", 6, 0)
scale:SetScript("OnValueChanged", function(_, value)
    value = Round(value, 0.05)
    scaleValue:SetText(string.format("%.2f", value))
    if not refreshing and value ~= M.db.options.scale then
        M.db.options.scale = value
        frame:SetScale(value)
    end
end)

function M.ShowPage(key)
    opt.current = key
    for _, def in ipairs(PAGES) do
        local page = opt.pages[def.key]
        if def.key == key and not page then
            page = BuildPage(def)
            if key == "windows" then
                BuildWindowsPage(page)
            end
            opt.pages[def.key] = page
        end
        if page then
            if def.key == key then
                page:Show()
            else
                page:Hide()
            end
        end
    end
    for _, button in ipairs(opt.nav) do
        if button.key == key then
            button.back:Show()
            button.accent:Show()
            button.text:SetTextColor(S.GOLD[1], S.GOLD[2], S.GOLD[3])
        else
            button.back:Hide()
            button.accent:Hide()
            button.text:SetTextColor(S.WHITE[1], S.WHITE[2], S.WHITE[3])
        end
    end
    opt.Refresh()
end

-- Reads every control of the page shown back from the saved settings.
function opt.Refresh()
    local page = opt.pages[opt.current or ""]
    if not page or not frame:IsShown() then
        return
    end
    refreshing = true
    for _, control in ipairs(page.controls) do
        control:Update()
    end
    if page.Update then
        page:Update()
    end
    refreshing = false
end
M.RefreshOptions = opt.Refresh

function M.OpenSettings(key)
    frame:SetScale(M.db.options.scale)
    refreshing = true
    scale:SetValue(M.db.options.scale)
    scaleValue:SetText(string.format("%.2f", M.db.options.scale))
    refreshing = false
    frame:Show()
    M.ShowPage(key or opt.current or "general")
end
