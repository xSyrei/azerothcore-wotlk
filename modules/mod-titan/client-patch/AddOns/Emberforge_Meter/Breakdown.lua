-- Emberforge Meter: the breakdown (a click on a row). A header (portrait or icon, "Damage Done of" and the name, the
-- fight's summary), two tabs, and below them:
--   Spells: the abilities as bars (icon, rank, name, value, share), a targets section under them (who they hit, who
--     healed them, what was interrupted: per mode), and the detail of the selected ability on the right (hits,
--     normal and critical hits with min, max and average, crit %, periodic ticks, misses by type, overhealing).
--   Auras: the buffs on them (uptime over the fight) and, under them, the debuffs they kept on enemies.
-- For Deaths the list is the last events before their last death, oldest first, with the health left after each.
local M = EmberforgeMeter
local S = M.S

local W, H = 720, 482
local TITLE_H, HEADER_H = 24, 56
local LIST_X, LIST_W, PANEL_X = 8, 356, 372
local ROW_H, ROW_GAP, LIST_ROWS, TARGET_ROWS = 20, 1, 12, 5
local TEXT, SMALL = 13, 12
local LINE_H = 17

local bd = { tab = "spells", list = {}, targets = {}, lines = {}, offset = 0, tOffset = 0, rows = {}, tRows = {},
    details = {} }
M.bd = bd

local frame = CreateFrame("Frame", "EmberforgeMeterBreakdown", UIParent)
M.breakdown = frame
frame:SetWidth(W)
frame:SetHeight(H)
frame:SetPoint("CENTER", UIParent, "CENTER", 0, 60)
frame:SetFrameStrata("HIGH")
frame:SetClampedToScreen(true)
frame:SetMovable(true)
frame:EnableMouse(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", function(self) self:StartMoving() end)
frame:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
M.Backdrop(frame)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgeMeterBreakdown")       -- Escape closes it

local titleBar = M.Flat(frame, "BORDER", S.TITLE_BACK)
titleBar:SetPoint("TOPLEFT", 1, -1)
titleBar:SetPoint("TOPRIGHT", -1, -1)
titleBar:SetHeight(TITLE_H)
local title = M.Text(frame, 12, S.GOLD, S.TITLE_FONT)
title:SetPoint("TOP", 0, -1 - (TITLE_H - 16) / 2)
title:SetText("Emberforge Meter: Breakdown")
local close = M.GlyphButton(frame, "Close", nil, function() frame:Hide() end)
close:SetPoint("TOPRIGHT", -6, -1 - (TITLE_H - S.BUTTON) / 2)

-- Header.
local portrait = frame:CreateTexture(nil, "ARTWORK")
portrait:SetWidth(42)
portrait:SetHeight(42)
portrait:SetPoint("TOPLEFT", 10, -TITLE_H - 7)
local portraitEdge = M.Flat(frame, "BORDER", { 0, 0, 0, 0.9 })
portraitEdge:SetPoint("TOPLEFT", portrait, "TOPLEFT", -1, 1)
portraitEdge:SetPoint("BOTTOMRIGHT", portrait, "BOTTOMRIGHT", 1, -1)
local heading = M.Text(frame, SMALL, S.MUTED)
heading:SetPoint("TOPLEFT", portrait, "TOPRIGHT", 10, -3)
heading:SetJustifyH("LEFT")
local who = M.Text(frame, 17, S.WHITE, S.TITLE_FONT)
who:SetPoint("TOPLEFT", heading, "BOTTOMLEFT", 0, -4)
who:SetPoint("RIGHT", frame, "LEFT", LIST_X + LIST_W, 0)
who:SetJustifyH("LEFT")
M.OneLine(who, 17)
local summary = M.Text(frame, SMALL, S.MUTED)
summary:SetPoint("TOPRIGHT", -12, -TITLE_H - 38)
summary:SetPoint("LEFT", frame, "LEFT", PANEL_X, 0)
summary:SetJustifyH("RIGHT")
M.OneLine(summary, SMALL)

local Refresh                                    -- below

-- Tabs.
local tabs = {}
local function Tab(key, label, icon, index)
    local tab = CreateFrame("Button", "EmberforgeMeterBreakdownTab" .. key, frame)
    tab:SetWidth(104)
    tab:SetHeight(22)
    tab:SetPoint("TOPLEFT", frame, "TOPLEFT", PANEL_X + (index - 1) * 110, -TITLE_H - 8)
    tab.back = M.Flat(tab, "BACKGROUND", { 1, 1, 1, 0.06 })
    tab.back:SetAllPoints()
    tab.line = M.Flat(tab, "BORDER", S.GOLD)
    tab.line:SetHeight(2)
    tab.line:SetPoint("BOTTOMLEFT")
    tab.line:SetPoint("BOTTOMRIGHT")
    tab.icon = tab:CreateTexture(nil, "ARTWORK")
    tab.icon:SetWidth(16)
    tab.icon:SetHeight(16)
    tab.icon:SetPoint("LEFT", 6, 0)
    tab.icon:SetTexture(icon)
    tab.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    tab.text = M.Text(tab, SMALL)
    tab.text:SetPoint("LEFT", tab.icon, "RIGHT", 6, 0)
    tab.text:SetText(label)
    tab.key = key
    tab:SetScript("OnClick", function()
        bd.tab, bd.offset, bd.tOffset, bd.selected = key, 0, 0, nil
        Refresh()
    end)
    tabs[#tabs + 1] = tab
    return tab
end
Tab("spells", "Spells", "Interface\\Icons\\Spell_Fire_FlameBolt", 1)
Tab("auras", "Auras", "Interface\\Icons\\Spell_Holy_WordFortitude", 2)

-- Lists.
local TOP = TITLE_H + HEADER_H + 4
local function ListRow(rows, index, y, nameBase, onWheel)
    local row = rows[index]
    if row then
        return row
    end
    row = M.NewRow(frame, nameBase .. index)
    row:SetPoint("TOPLEFT", frame, "TOPLEFT", LIST_X, -y)
    row:SetWidth(LIST_W)
    M.RowLook(row, M.db.bars, M.db.text, ROW_H)      -- the Bars and Text pages' look, at the list's fixed height
    row.selected = CreateFrame("Frame", nil, row)      -- a gold outline round the selected ability
    row.selected:SetAllPoints()
    row.selected:SetFrameLevel(row:GetFrameLevel() + 3)
    row.selected:SetBackdrop({ edgeFile = S.FLAT, edgeSize = 1 })
    row.selected:SetBackdropBorderColor(S.GOLD[1], S.GOLD[2], S.GOLD[3], 1)
    row.selected:Hide()
    row:SetScript("OnMouseWheel", function(_, delta) onWheel(delta) end)
    row:SetScript("OnEnter", function(self) self.glow:Show() end)
    row:SetScript("OnLeave", function(self) self.glow:Hide() end)
    row:SetScript("OnClick", function(self)
        if self.entry then
            bd.selected = self.entry
            Refresh()
        end
    end)
    rows[index] = row
    return row
end

local function ScrollList(delta)
    bd.offset = math.min(math.max(0, #bd.list - LIST_ROWS), math.max(0, bd.offset - delta))
    Refresh()
end
local function ScrollTargets(delta)
    bd.tOffset = math.min(math.max(0, #bd.targets - TARGET_ROWS), math.max(0, bd.tOffset - delta))
    Refresh()
end

for index = 1, LIST_ROWS do
    ListRow(bd.rows, index, TOP + (index - 1) * (ROW_H + ROW_GAP), "EmberforgeMeterSpell", ScrollList)
end
local listEnd = TOP + LIST_ROWS * (ROW_H + ROW_GAP)
local emptyList = M.Text(frame, SMALL, S.MUTED)
emptyList:SetPoint("TOP", frame, "TOPLEFT", LIST_X + LIST_W / 2, -TOP - 30)
local targetsLabel = M.Text(frame, TEXT, S.GOLD, S.TITLE_FONT)
targetsLabel:SetPoint("TOPLEFT", LIST_X + 2, -listEnd - 8)
local targetsTop = listEnd + 28
for index = 1, TARGET_ROWS do
    ListRow(bd.tRows, index, targetsTop + (index - 1) * (ROW_H + ROW_GAP), "EmberforgeMeterTarget", ScrollTargets)
end

-- The detail panel.
local panel = CreateFrame("Frame", "EmberforgeMeterDetail", frame)
panel:SetPoint("TOPLEFT", frame, "TOPLEFT", PANEL_X, -TOP)
panel:SetPoint("BOTTOMRIGHT", frame, "BOTTOMRIGHT", -8, 10)
M.Backdrop(panel, { 1, 1, 1, 0.03 }, { 1, 1, 1, 0.08 })
local dIcon = panel:CreateTexture(nil, "ARTWORK")
dIcon:SetWidth(30)
dIcon:SetHeight(30)
dIcon:SetPoint("TOPLEFT", 10, -10)
dIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
local dName = M.Text(panel, 15, S.WHITE, S.TITLE_FONT)
dName:SetPoint("TOPLEFT", dIcon, "TOPRIGHT", 10, 0)
dName:SetPoint("RIGHT", panel, "RIGHT", -10, 0)
dName:SetJustifyH("LEFT")
M.OneLine(dName, 15)
local dSchool = M.Text(panel, SMALL, S.MUTED)
dSchool:SetPoint("TOPLEFT", dName, "BOTTOMLEFT", 0, -2)
local dEmpty = M.Text(panel, SMALL, S.MUTED)
dEmpty:SetPoint("CENTER")
dEmpty:SetText("Click an ability to see its detail.")
-- Normal against critical damage, as a split bar under the name.
local SPLIT_W = W - PANEL_X - 8 - 24
local splitNormal = M.Flat(panel, "ARTWORK", { 0.85, 0.83, 0.78, 0.9 })
splitNormal:SetPoint("TOPLEFT", 12, -48)
splitNormal:SetHeight(5)
local splitCrit = M.Flat(panel, "ARTWORK", S.GOLD)
splitCrit:SetPoint("LEFT", splitNormal, "RIGHT", 0, 0)
splitCrit:SetHeight(5)
local COLUMN_W = (SPLIT_W - 16) / 2
local DETAIL_TOP, PANEL_H = 62, H - TOP - 10
local function DetailLine(index)
    local line = bd.details[index]
    if line then
        return line
    end
    line = { label = M.Text(panel, SMALL, S.MUTED), value = M.Text(panel, SMALL, S.WHITE) }
    line.label:SetJustifyH("LEFT")
    line.value:SetJustifyH("RIGHT")
    bd.details[index] = line
    return line
end

-- Sections (a header and its lines) two a row, left then right, each row under the taller of the two above.
-- Pure: fills `out` with { column, row } per line of `lines`, row counted in lines (headers take 1.4).
function M.DetailGrid(lines, out)
    for i = #out, 1, -1 do
        out[i] = nil
    end
    local section, top, heights = 0, 0, { 0, 0 }
    for i, info in ipairs(lines) do
        if info.header or i == 1 then
            section = section + 1
            if section % 2 == 1 and section > 1 then
                top = top + math.max(heights[1], heights[2]) + 0.6
                heights[1], heights[2] = 0, 0
            end
        end
        local column = (section - 1) % 2 + 1
        out[i] = out[i] or {}
        out[i].column, out[i].row = column - 1, top + heights[column]
        heights[column] = heights[column] + (info.header and 1.4 or 1)
    end
    return out
end
local grid = {}

-- Data ----------------------------------------------------------------------------------------------------------------

function M.BreakdownShows(window)
    return frame:IsShown() and bd.window == window
end

local function Item(segment, mode)
    return segment and segment[mode.pool][bd.guid]
end

-- What the lists show on the Auras tab.
local BUFFS, DEBUFFS = M.Mode("buffs"), M.Mode("debuffs")

local function FillRow(row, rank, entry, value, top, main, extra, r, g, b)
    row.entry = entry
    row.icon:SetTexture(M.IconOf(entry))
    row.rgb = row.rgb or {}
    row.rgb[1], row.rgb[2], row.rgb[3] = r, g, b
    M.RowBar(row, row.rgb, M.db.bars, top > 0 and value / top or 0)
    M.RowTexts(row, rank, entry.label or entry.name, main, extra)
    if bd.selected == entry then
        row.selected:Show()
    else
        row.selected:Hide()
    end
    row:Show()
end

local function DrawDetail(segment, item, mode, entry)
    if not entry then
        dIcon:Hide()
        dName:SetText("")
        dSchool:SetText("")
        splitNormal:Hide()
        splitCrit:Hide()
        dEmpty:Show()
        for _, line in ipairs(bd.details) do
            line.label:Hide()
            line.value:Hide()
        end
        return
    end
    dEmpty:Hide()
    dIcon:Show()
    dIcon:SetTexture(M.IconOf(entry))
    local r, g, b, school = M.SchoolColor(entry.school)
    dName:SetText(entry.label or entry.name)
    dName:SetTextColor(r, g, b)
    dSchool:SetText(school)
    local total = (entry.nTotal or 0) + (entry.cTotal or 0)
    if mode.unit == "amount" and total > 0 then
        local crit = entry.cTotal / total
        splitNormal:SetWidth(math.max(1, SPLIT_W * (1 - crit)))
        splitCrit:SetWidth(math.max(1, SPLIT_W * crit))
        splitNormal:Show()
        splitCrit:Show()
    else
        splitNormal:Hide()
        splitCrit:Hide()
    end
    local lines = M.DetailLines(segment, item, mode, entry, bd.lines)
    M.DetailGrid(lines, grid)
    local used = 0
    for i, info in ipairs(lines) do
        local x, y = 12 + grid[i].column * (COLUMN_W + 16), -DETAIL_TOP - grid[i].row * LINE_H
        used = used + 1
        local line = DetailLine(used)
        line.label:ClearAllPoints()
        line.label:SetPoint("TOPLEFT", panel, "TOPLEFT", x, y)
        line.value:ClearAllPoints()
        line.value:SetPoint("TOPRIGHT", panel, "TOPLEFT", x + COLUMN_W, y)
        if info.header then
            line.label:SetFont(S.TITLE_FONT, SMALL + 1)
            line.label:SetTextColor(S.GOLD[1], S.GOLD[2], S.GOLD[3])
            line.label:SetText(info.header)
            line.value:SetText("")
        else
            line.label:SetFont(S.FONT, SMALL)
            line.label:SetTextColor(S.MUTED[1], S.MUTED[2], S.MUTED[3])
            line.label:SetText(info.label)
            line.value:SetText(tostring(info.value))
            line.value:SetTextColor(info.r or S.WHITE[1], info.g or S.WHITE[2], info.b or S.WHITE[3])
        end
        if -y + LINE_H <= PANEL_H then
            line.label:Show()
            line.value:Show()
        else
            line.label:Hide()                       -- past the panel's bottom
            line.value:Hide()
        end
    end
    for index = used + 1, #bd.details do
        bd.details[index].label:Hide()
        bd.details[index].value:Hide()
    end
end

function Refresh()
    local window = bd.window
    if not window or not window.conf then
        frame:Hide()
        return
    end
    local segment = M.Segment(window.segment)
    local mode = window:Mode()
    local item = Item(segment, mode)
    bd.item = item
    for _, tab in ipairs(tabs) do
        if tab.key == bd.tab then
            tab.line:Show()
            tab.text:SetTextColor(S.GOLD[1], S.GOLD[2], S.GOLD[3])
        else
            tab.line:Hide()
            tab.text:SetTextColor(S.MUTED[1], S.MUTED[2], S.MUTED[3])
        end
    end
    local name = item and item.name or bd.name or "?"
    heading:SetText(mode.name .. " of")
    who:SetText(name)
    local color = window:Color(item or { name = name }, mode)
    who:SetTextColor(color[1], color[2], color[3])
    local unit = mode.pool == "actors" and M.UnitOf(bd.guid)
    if unit and SetPortraitTexture then
        SetPortraitTexture(portrait, unit)
        portrait:SetTexCoord(0.1, 0.9, 0.1, 0.9)
    else
        portrait:SetTexture(M.IconOf(item and M.TopAbility(item, mode) or { icon = mode.icon }))
        portrait:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    end
    if item then
        local value = item[mode.field] or 0
        local text = M.SegmentName(window.segment) .. "  ·  " .. M.Clock(M.Duration(segment))
        if mode.unit == "amount" then
            text = text .. "  ·  " .. M.Abbrev(value) .. "  ·  " .. M.Abbrev(M.PerSecond(segment, item, mode, value))
                .. " per sec"
            if mode.act and M.opts.timeMeasure ~= "fight" then
                text = text .. "  ·  active " .. M.Clock(item[mode.act])
            end
        else
            text = text .. "  ·  " .. M.ValueText(segment, item, mode, value)
        end
        summary:SetText(text)
    else
        summary:SetText("Nothing in this fight.")
    end

    -- The two lists: abilities and targets (Spells), or buffs and debuffs (Auras).
    local listMode, targetMode = mode, nil
    if bd.tab == "auras" then
        listMode, targetMode = BUFFS, DEBUFFS
        if M.Live() then
            M.FoldAuras()
        end
        if mode.pool ~= "actors" then
            item = nil
        end
    end
    M.Abilities(item, listMode, bd.list)
    local targetSum = 0
    if targetMode then
        M.Abilities(item, targetMode, bd.targets)
        targetsLabel:SetText("Debuffs kept on enemies")
    elseif mode.targets then
        targetSum = M.Targets(item, mode, bd.targets)
        targetsLabel:SetText(mode.targetsLabel .. ":")
    else
        for i = #bd.targets, 1, -1 do
            bd.targets[i] = nil
        end
        targetsLabel:SetText("")
    end
    bd.offset = math.min(bd.offset, math.max(0, #bd.list - LIST_ROWS))
    bd.tOffset = math.min(bd.tOffset, math.max(0, #bd.targets - TARGET_ROWS))
    local found = false
    for _, entry in ipairs(bd.list) do
        found = found or entry == bd.selected
    end
    for _, entry in ipairs(targetMode and bd.targets or {}) do
        found = found or entry == bd.selected
    end
    if not found then
        bd.selected = bd.list[1]
    end

    local whole = item and (item[listMode.field] or 0) or 0
    local top = bd.list[1] and M.EntryValue(bd.list[1], listMode) or 0
    if listMode.unit == "deaths" or listMode.unit == "uptime" then
        top = listMode.unit == "uptime" and math.max(M.Duration(segment), 1) or 0
        for _, entry in ipairs(bd.list) do
            if listMode.unit == "deaths" then
                top = math.max(top, entry.total)
            end
        end
    end
    for index, row in ipairs(bd.rows) do
        local entry = bd.list[bd.offset + index]
        if entry then
            local r, g, b = M.SchoolBar(entry.school)
            if entry.heal then
                r, g, b = 0.30, 0.78, 0.40
            end
            local main, extra = M.EntryText(segment, item, listMode, entry, whole)
            if listMode.unit == "deaths" then
                main = string.format("-%.1fs  ", entry.ago or 0) .. main
            end
            FillRow(row, bd.offset + index, entry, M.EntryValue(entry, listMode), top, main, extra, r, g, b)
        else
            row.entry = nil
            row:Hide()
        end
    end
    emptyList:SetText(#bd.list == 0 and (bd.tab == "auras" and "No auras recorded." or "Nothing here.") or "")

    local tTop = bd.targets[1] and (targetMode and math.max(M.Duration(segment), 1) or bd.targets[1].total) or 0
    for index, row in ipairs(bd.tRows) do
        local target = bd.targets[bd.tOffset + index]
        if target and targetMode then
            local r, g, b = M.SchoolBar(target.school)
            local main, extra = M.EntryText(segment, item, targetMode, target, 0)
            FillRow(row, bd.tOffset + index, target, target.total, tTop, main, extra, r, g, b)
        elseif target then
            local c = M.NameColor(target.name)
            local main = mode.unit == "amount" and M.Abbrev(target.total) or tostring(target.total)
            FillRow(row, bd.tOffset + index, target, target.total, tTop, main,
                "(" .. M.Percent(target.total, targetSum) .. ")", c[1], c[2], c[3])
            row.icon:SetTexture("Interface\\Icons\\Ability_Hunter_SniperShot")
            row.selected:Hide()
            row.entry = nil                         -- a target has no detail
        else
            row.entry = nil
            row:Hide()
        end
    end
    local selectedMode = listMode
    if targetMode then
        for _, entry in ipairs(bd.targets) do
            if entry == bd.selected then
                selectedMode = targetMode
            end
        end
    end
    DrawDetail(segment, item, selectedMode, bd.selected)
end
M.RefreshBreakdown = Refresh

function M.OpenBreakdown(window, guid)
    local segment = M.Segment(window.segment)
    local item = segment and segment[window:Mode().pool][guid]
    if bd.window ~= window or bd.guid ~= guid then
        bd.selected, bd.offset, bd.tOffset = nil, 0, 0
    end
    bd.window, bd.guid, bd.name = window, guid, item and item.name
    frame:Show()
    Refresh()
end

-- The Bars and Text pages' look on the lists' rows (their height and icons stay: the layout is fixed).
function M.ApplyBreakdownLook()
    for _, row in ipairs(bd.rows) do
        M.RowLook(row, M.db.bars, M.db.text, ROW_H)
    end
    for _, row in ipairs(bd.tRows) do
        M.RowLook(row, M.db.bars, M.db.text, ROW_H)
    end
    if frame:IsShown() then
        Refresh()
    end
end
