-- Emberforge Meter: the pieces every window is built from. The palette and sizes (S, mirrored in
-- client-patch/build_meter_art.py for its previews), texts, flat textures, the meter's own tooltip, title bar glyph
-- buttons, bar rows, and the hover menus: they open when the cursor reaches their button (no click), a submenu when
-- it reaches its entry, stay open while the cursor is over the button, the menu or a submenu, and close MENU_DELAY
-- sec after it leaves all of them.
local M = EmberforgeMeter

local S = {
    ART = "Interface\\AddOns\\Emberforge_Meter\\Art\\",
    FLAT = "Interface\\Buttons\\WHITE8X8",
    FONT = "Fonts\\ARIALN.TTF",
    TITLE_FONT = "Fonts\\FRIZQT__.TTF",
    GENERIC_ICON = "Interface\\Icons\\INV_Misc_QuestionMark",
    MELEE_ICON = "Interface\\Icons\\INV_Sword_04",
    TITLE_H = 22, PAD = 2, BUTTON = 14, BUTTON_GAP = 4, MENU_ROW = 20, MENU_ICON = 16, MENU_DELAY = 0.3,
    BACK = { 0.035, 0.032, 0.03 }, EDGE = { 0.22, 0.21, 0.20, 0.95 },
    TITLE_BACK = { 0.0, 0.0, 0.0, 0.55 }, TITLE_LINE = { 1, 1, 1, 0.07 },
    ROW_BACK = { 1, 1, 1, 0.035 },
    WHITE = { 0.97, 0.96, 0.93 }, MUTED = { 0.78, 0.75, 0.70 }, GOLD = { 1.0, 0.82, 0.38 },
    MUTED_CODE = "|cffd8d3ca", TITLE_MUTED_CODE = "|cffcfc9bf",
    GLYPH = { 0.86, 0.84, 0.80, 0.75 }, GLYPH_HOVER = { 1, 1, 1, 1 },
    PANEL_BACK = { 0.045, 0.042, 0.04, 0.96 }, PANEL_EDGE = { 0.26, 0.25, 0.23, 1 },
    HIGHLIGHT = { 1.0, 0.82, 0.38, 0.22 },
}
M.S = S

-- A FontString in the meter's chrome look (menus, settings, labels): a hard black shadow, or an outline. One line: a
-- string too long for its width ends in "..." instead of wrapping (its height fits one line only). Rows and title
-- bars take the Text page's styles instead (M.ApplyText).
function M.Text(parent, size, color, font, layer, outline)
    local text = parent:CreateFontString(nil, layer or "OVERLAY")
    M.SetFont(text, size, font, outline)
    text:SetTextColor(unpack(color or S.WHITE))
    if text.SetWordWrap then
        text:SetWordWrap(false)
    end
    return text
end

function M.SetFont(text, size, font, outline)
    text:SetFont(font or S.FONT, size, outline == "outline" and "OUTLINE" or "")
    if outline == "outline" then
        text:SetShadowColor(0, 0, 0, 0.6)
        text:SetShadowOffset(0.5, -0.5)
    else
        text:SetShadowColor(0, 0, 0, 1)
        text:SetShadowOffset(1, -1)
    end
    text.fontSize = size
end

-- A text style from the Text page (M.TextStyle: font file, bold, italic, outline, shadow) on a FontString, at
-- `size` (else the style's). A shipped font the client cannot load falls back to Arial Narrow.
function M.ApplyText(text, style, size, color)
    size = size or style.size
    local path, flags, sx, sy, alpha = M.TextStyle(style)
    if not text:SetFont(path, size, flags) then
        text:SetFont(S.FONT, size, flags)
    end
    text:SetShadowColor(0, 0, 0, alpha)
    text:SetShadowOffset(sx, sy)
    color = color or style.color
    text:SetTextColor(color[1], color[2], color[3])
    text.fontSize = size
    M.OneLine(text, size)
end

-- One line of `size`: tall enough for it, too short for two.
function M.OneLine(text, size)
    text:SetHeight(math.floor(size * 1.3 + 0.5))
end

function M.Flat(parent, layer, color)
    local texture = parent:CreateTexture(nil, layer or "BACKGROUND")
    texture:SetTexture(S.FLAT)
    texture:SetVertexColor(unpack(color))
    return texture
end

function M.Backdrop(frame, back, edge)
    frame:SetBackdrop({ bgFile = S.FLAT, edgeFile = S.FLAT, edgeSize = 1,
        insets = { left = 1, right = 1, top = 1, bottom = 1 } })
    frame:SetBackdropColor(unpack(back or S.PANEL_BACK))
    frame:SetBackdropBorderColor(unpack(edge or S.PANEL_EDGE))
end

-- A school's colour as a bar: a little deeper than the text colour, so white text stays readable on the pale ones
-- (the Bars page's brightness and opacity then apply to it like to any bar: M.BarColor).
local BAR_DEPTH = 0.74
function M.SchoolBar(school)
    local r, g, b = M.SchoolColor(school)
    return r * BAR_DEPTH, g * BAR_DEPTH, b * BAR_DEPTH
end

function M.IconOf(entry)
    if entry and entry.icon then
        return entry.icon
    elseif entry and entry.id == 0 then
        return S.MELEE_ICON
    end
    return S.GENERIC_ICON
end

-- The meter's own tooltip, in its palette (the game's GameTooltip is left as it is).
local tip = CreateFrame("GameTooltip", "EmberforgeMeterTooltip", UIParent, "GameTooltipTemplate")
M.tip = tip

-- anchor: "side" (beside the owner, toward the screen's middle), "cursor" or "above".
function M.TipStart(owner, anchor)
    if anchor == "cursor" then
        tip:SetOwner(owner, "ANCHOR_CURSOR")
    else
        tip:SetOwner(owner, "ANCHOR_NONE")
        tip:ClearAllPoints()
        if anchor == "above" then
            tip:SetPoint("BOTTOM", owner, "TOP", 0, 4)
        elseif (owner:GetLeft() or 0) > (UIParent:GetWidth() or 0) / 2 then
            tip:SetPoint("TOPRIGHT", owner, "TOPLEFT", -6, 0)
        else
            tip:SetPoint("TOPLEFT", owner, "TOPRIGHT", 6, 0)
        end
    end
    tip:SetBackdrop({ bgFile = S.FLAT, edgeFile = S.FLAT, edgeSize = 1,
        insets = { left = 1, right = 1, top = 1, bottom = 1 } })
    tip:SetBackdropColor(unpack(S.PANEL_BACK))       -- set each time: the template resets them on hide
    tip:SetBackdropBorderColor(unpack(S.PANEL_EDGE))
end

function M.TipLine(label, value, r, g, b)
    tip:AddDoubleLine(label, value, S.MUTED[1], S.MUTED[2], S.MUTED[3], r or S.WHITE[1], g or S.WHITE[2],
        b or S.WHITE[3])
end

-- A glyph button: a white glyph from Art, grey and half seen; white under the mouse. tipText: a tooltip (none for
-- the buttons that open a menu on hover).
function M.GlyphButton(parent, art, tipText, onClick, size)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(size or S.BUTTON)
    button:SetHeight(size or S.BUTTON)
    button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    button.glyph = button:CreateTexture(nil, "ARTWORK")
    button.glyph:SetAllPoints()
    button.glyph:SetTexture(S.ART .. art)
    button.glyph:SetVertexColor(unpack(S.GLYPH))
    button:SetScript("OnEnter", function(self)
        self.glyph:SetVertexColor(unpack(S.GLYPH_HOVER))
        if self.tipText then
            M.TipStart(self, "above")
            tip:AddLine(self.tipText, S.WHITE[1], S.WHITE[2], S.WHITE[3])
            tip:Show()
        end
        if self.onHover then
            self.onHover(self)
        end
    end)
    button:SetScript("OnLeave", function(self)
        self.glyph:SetVertexColor(unpack(S.GLYPH))
        if self.tipText then
            tip:Hide()
        end
    end)
    button:SetScript("OnClick", onClick)
    button.tipText = tipText
    return button
end

-- Bar textures (the Bars page): the game's plain white (Flat, and Gradient with a soft light-to-dark sheen over the
-- filled part) and three of its own status bar textures.
M.TEXTURES = {
    flat = S.FLAT,
    gradient = S.FLAT,
    blizzard = "Interface\\TargetingFrame\\UI-StatusBar",
    raid = "Interface\\RaidFrame\\Raid-Bar-Hp-Fill",
    skills = "Interface\\PaperDollInfoFrame\\UI-Character-Skills-Bar",
}

-- The fill's texture; the gradient's sheen and shade follow the filled part.
local function SetBarTexture(row, path)
    if row.barTexture == path then
        return
    end
    row.barTexture = path
    row.bar:SetStatusBarTexture(path)
    local fill = row.bar:GetStatusBarTexture()
    row.shine:ClearAllPoints()
    row.shine:SetPoint("TOPLEFT", fill, "TOPLEFT")
    row.shine:SetPoint("BOTTOMRIGHT", fill, "RIGHT")
    row.shade:ClearAllPoints()
    row.shade:SetPoint("TOPLEFT", fill, "LEFT")
    row.shade:SetPoint("BOTTOMRIGHT", fill, "BOTTOMRIGHT")
end

-- A bar row: a faint track, the icon (its border cropped, in a 1px dark inset), the bar, rank and name on the left,
-- the value on the right.
function M.NewRow(parent, name)
    local row = CreateFrame("Button", name, parent)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row:EnableMouseWheel(true)
    row.back = M.Flat(row, "BACKGROUND", S.ROW_BACK)
    row.back:SetAllPoints()
    row.inset = M.Flat(row, "BORDER", { 0, 0, 0, 0.9 })
    row.inset:SetPoint("LEFT")
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetPoint("TOPLEFT", row.inset, "TOPLEFT", 1, -1)
    row.icon:SetPoint("BOTTOMRIGHT", row.inset, "BOTTOMRIGHT", -1, 1)
    row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    row.bar = CreateFrame("StatusBar", nil, row)
    row.bar:SetMinMaxValues(0, 1)
    row.shine = row.bar:CreateTexture(nil, "OVERLAY")
    row.shine:SetTexture(S.FLAT)
    row.shine:SetGradientAlpha("VERTICAL", 1, 1, 1, 0, 1, 1, 1, 0.14)
    row.shade = row.bar:CreateTexture(nil, "OVERLAY")
    row.shade:SetTexture(S.FLAT)
    row.shade:SetGradientAlpha("VERTICAL", 0, 0, 0, 0.22, 0, 0, 0, 0)
    SetBarTexture(row, S.FLAT)
    row.glow = row.bar:CreateTexture(nil, "OVERLAY")
    row.glow:SetTexture(S.FLAT)
    row.glow:SetAllPoints(row)
    row.glow:SetVertexColor(1, 1, 1, 0.08)
    row.glow:Hide()
    row.right = M.Text(row.bar, 13)
    row.right:SetPoint("RIGHT", row.bar, "RIGHT", -4, 0)
    row.right:SetJustifyH("RIGHT")
    row.left = M.Text(row.bar, 13)
    row.left:SetPoint("LEFT", row.bar, "LEFT", 4, 0)
    row.left:SetPoint("RIGHT", row.right, "LEFT", -6, 0)
    row.left:SetJustifyH("LEFT")
    row:Hide()
    return row
end

-- Pure: the icon's side for a row `h` high at the Bars page's icon size (a share of the row, 2 px at the least).
function M.IconSide(h, share)
    return math.max(2, math.floor(h * math.min(1, math.max(0.3, share or 1)) + 0.5))
end

-- The look of a row from the Bars page (b) and the Text page's row style (t): height (fixed `height` for the
-- breakdown's rows, which always show icons), icon, texture, track, text.
function M.RowLook(row, b, t, height)
    local h = height or b.height
    local icons = height ~= nil or b.icons
    row:SetHeight(h)
    local side = M.IconSide(h, b.iconSize)
    row.inset:SetWidth(side)
    row.inset:SetHeight(side)
    row.bar:ClearAllPoints()
    if icons then
        row.inset:Show()
        row.icon:Show()
        row.bar:SetPoint("TOPLEFT", row, "TOPLEFT", side + 1, 0)
    else
        row.inset:Hide()
        row.icon:Hide()
        row.bar:SetPoint("TOPLEFT", row, "TOPLEFT", 0, 0)
    end
    row.bar:SetPoint("BOTTOMRIGHT", row, "BOTTOMRIGHT", 0, 0)
    SetBarTexture(row, M.TEXTURES[b.texture] or S.FLAT)
    if b.texture == "gradient" then
        row.shine:Show()
        row.shade:Show()
    else
        row.shine:Hide()
        row.shade:Hide()
    end
    row.back:SetVertexColor(1, 1, 1, b.track or S.ROW_BACK[4])
    M.ApplyText(row.left, t)
    M.ApplyText(row.right, t)
    row.mutedCode = M.ColorCode(t.muted)
end

-- A row's bar: `color` (0..1) after the Bars page's brightness, saturation and opacity, filled to `value` (0..1).
function M.RowBar(row, color, b, value)
    local r, g, bl, a = M.BarColor(color, b)
    row.bar:SetStatusBarColor(r, g, bl, a)
    row.bar:SetValue(value)
end

-- "|cmuted1.|r Name" and "1.31M |cmuted(13.4K, 22.6%)|r" (muted: the Text page's muted colour).
function M.RowTexts(row, rank, name, main, extra)
    local muted = row.mutedCode or S.MUTED_CODE
    row.left:SetText(rank and (muted .. rank .. ".|r " .. name) or name)
    row.right:SetText(extra ~= "" and (main .. " " .. muted .. extra .. "|r") or main)
end

-- Hover menus --------------------------------------------------------------------------------------------------------

-- An item: text, icon, checked, func(arg), arg, sub (a submenu's items), right (grey text on the right), disabled,
-- isTitle, separator, keepOpen.
local menu = { panels = {}, idle = 0 }
M.menu = menu

-- Pure: the idle time after `elapsed` more sec, and whether the menu closes now.
function M.MenuIdle(idle, over, elapsed, delay)
    if over then
        return 0, false
    end
    idle = idle + elapsed
    return idle, idle >= (delay or S.MENU_DELAY)
end

local function Close(level)
    for i = level, #menu.panels do
        local panel = menu.panels[i]
        panel:Hide()
        panel.items, panel.parentRow = nil, nil
    end
end

function M.MenuClose()
    Close(1)
    menu.anchor = nil
    menu.idle = 0
end

function M.MenuIsOpen(anchor)
    local panel = menu.panels[1]
    return panel ~= nil and panel:IsShown() and (anchor == nil or menu.anchor == anchor)
end

local OpenPanel                                 -- below

local function MenuRow(panel, index)
    local row = panel.rows[index]
    if row then
        return row
    end
    row = CreateFrame("Button", panel:GetName() .. "Item" .. index, panel)
    row:SetHeight(S.MENU_ROW)
    row:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    row.highlight = M.Flat(row, "BACKGROUND", S.HIGHLIGHT)
    row.highlight:SetAllPoints()
    row.highlight:Hide()
    row.line = M.Flat(row, "ARTWORK", { 1, 1, 1, 0.08 })
    row.line:SetHeight(1)
    row.line:SetPoint("LEFT", 8, 0)
    row.line:SetPoint("RIGHT", -8, 0)
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetWidth(S.MENU_ICON)
    row.icon:SetHeight(S.MENU_ICON)
    row.icon:SetPoint("LEFT", 6, 0)
    row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    row.arrow = row:CreateTexture(nil, "ARTWORK")
    row.arrow:SetWidth(10)
    row.arrow:SetHeight(10)
    row.arrow:SetPoint("RIGHT", -6, 0)
    row.arrow:SetTexture(S.ART .. "Arrow")
    row.check = row:CreateTexture(nil, "ARTWORK")
    row.check:SetWidth(12)
    row.check:SetHeight(12)
    row.check:SetPoint("RIGHT", -6, 0)
    row.check:SetTexture(S.ART .. "Check")
    row.check:SetVertexColor(unpack(S.GOLD))
    row.right = M.Text(row, 11, S.MUTED)
    row.right:SetPoint("RIGHT", -22, 0)
    row.right:SetJustifyH("RIGHT")
    row.text = M.Text(row, 12)
    row.text:SetPoint("LEFT", 6 + S.MENU_ICON + 6, 0)
    row.text:SetJustifyH("LEFT")
    M.OneLine(row.text, 12)
    row:SetScript("OnEnter", function(self)
        local item = self.item
        if not item or item.isTitle or item.separator then
            return
        end
        self.highlight:Show()
        if item.sub then
            OpenPanel(panel.level + 1, self, item.sub)
        else
            Close(panel.level + 1)
        end
    end)
    row:SetScript("OnLeave", function(self) self.highlight:Hide() end)
    row:SetScript("OnClick", function(self)
        local item = self.item
        if not item or item.isTitle or item.separator or item.disabled or item.sub then
            return
        end
        if not item.keepOpen then
            M.MenuClose()
        end
        if item.func then
            item.func(item.arg)
        end
    end)
    panel.rows[index] = row
    return row
end

local function Panel(level)
    local panel = menu.panels[level]
    if panel then
        return panel
    end
    panel = CreateFrame("Frame", "EmberforgeMeterMenu" .. level, UIParent)
    panel.level, panel.rows = level, {}
    panel:SetFrameStrata("FULLSCREEN_DIALOG")
    panel:SetClampedToScreen(true)
    panel:EnableMouse(true)
    M.Backdrop(panel)
    panel:Hide()
    menu.panels[level] = panel
    return panel
end

-- Shows `items` as menu `level`, beside `anchor` (the button, or the parent entry for a submenu).
function OpenPanel(level, anchor, items)
    local panel = Panel(level)
    if panel:IsShown() and panel.items == items and panel.parentRow == anchor then
        return panel
    end
    Close(level + 1)
    panel.items, panel.parentRow = items, anchor
    local width, y = 150, -4
    for index, item in ipairs(items) do
        local row = MenuRow(panel, index)
        row.item = item
        row:ClearAllPoints()
        row:SetPoint("TOPLEFT", 2, y)
        row:SetPoint("RIGHT", -2, 0)
        row.highlight:Hide()
        local h = item.separator and 8 or S.MENU_ROW
        row:SetHeight(h)
        y = y - h
        if item.separator then
            row.line:Show()
            row.text:SetText("")
            row.right:SetText("")
            row.icon:Hide()
            row.arrow:Hide()
            row.check:Hide()
        else
            row.line:Hide()
            row.text:SetText(item.text or "")
            row.right:SetText(item.right or "")
            if item.icon then
                row.icon:SetTexture(item.icon)
                row.icon:Show()
            else
                row.icon:Hide()
            end
            local color = (item.isTitle or item.checked) and S.GOLD or (item.disabled and { 0.5, 0.48, 0.45 })
                or S.WHITE
            row.text:SetTextColor(color[1], color[2], color[3])
            if item.sub then
                row.arrow:Show()
            else
                row.arrow:Hide()
            end
            if item.checked and not item.sub then
                row.check:Show()
            else
                row.check:Hide()
            end
            local w = (row.text:GetStringWidth() or 0) + (row.right:GetStringWidth() or 0) + S.MENU_ICON + 56
            width = math.max(width, w)
        end
        row:Show()
    end
    for index = #items + 1, #panel.rows do
        panel.rows[index]:Hide()
        panel.rows[index].item = nil
    end
    panel:SetWidth(width + 4)
    panel:SetHeight(-y + 4)
    panel:ClearAllPoints()
    local screenW, screenH = UIParent:GetWidth() or 0, UIParent:GetHeight() or 0
    if level == 1 then
        if (anchor:GetBottom() or 0) < screenH / 2 then
            panel:SetPoint("BOTTOMLEFT", anchor, "TOPLEFT", 0, 4)
        else
            panel:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -4)
        end
    elseif (anchor:GetRight() or 0) + width > screenW then
        panel:SetPoint("TOPRIGHT", anchor, "TOPLEFT", -4, 4)
    else
        panel:SetPoint("TOPLEFT", anchor, "TOPRIGHT", 4, 4)
    end
    panel:Show()
    return panel
end

local watch = CreateFrame("Frame", "EmberforgeMeterMenuWatch", UIParent)
watch:Hide()
menu.watch = watch
watch:SetScript("OnUpdate", function(self, elapsed)
    local first = menu.panels[1]
    if not first or not first:IsShown() then
        self:Hide()
        return
    end
    local over = menu.anchor ~= nil and MouseIsOver(menu.anchor)
    for _, panel in ipairs(menu.panels) do
        if not over and panel:IsShown() and MouseIsOver(panel) then
            over = true
        end
    end
    local close
    menu.idle, close = M.MenuIdle(menu.idle, over, elapsed)
    if close then
        M.MenuClose()
        self:Hide()
    end
end)

-- Opens a menu of `items` at `anchor` (or rebuilds it there).
function M.MenuOpen(anchor, items)
    menu.anchor, menu.idle = anchor, 0
    if menu.panels[1] then
        menu.panels[1].items = nil                  -- always redrawn: what is checked may have changed
    end
    OpenPanel(1, anchor, items)
    watch:Show()
end

-- A button that opens build()'s menu when the cursor reaches it (a click opens it too).
function M.HoverMenu(button, build)
    button.onHover = function(self)
        if not M.MenuIsOpen(self) then
            M.MenuOpen(self, build(self))
        end
    end
    button:SetScript("OnClick", function(self) M.MenuOpen(self, build(self)) end)
end
