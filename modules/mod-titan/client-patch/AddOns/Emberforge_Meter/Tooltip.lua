-- Emberforge Meter: the tooltip over a meter row, laid out like the popular meters' and kept live. A dark panel
-- attached beside the window at the row (or above the row, or where the cursor was: the Tooltips page), the name and
-- mode on top, then two sections, each under a small header bar: the abilities (icon, name, amount and share, a faint
-- bar behind each line for its share) and who they went to or came from. Holding Shift lists every ability, Ctrl
-- every target (the headers say so). While the cursor stays on the row it is rebuilt at the window's update interval
-- and at once when Shift or Ctrl changes, in place (its anchor is set once, when it opens).
local M = EmberforgeMeter
local S = M.S

local MAX_LINES = 40                                  -- an expanded section's cap, to stay on the screen
local TARGET_LINES = 5

-- Pure: the two sections' titles for a mode (the second nil when it has none).
function M.TipHeaders(mode)
    if mode.unit == "deaths" then
        return "Last events", nil
    elseif mode.unit == "uptime" then
        return "Auras", nil
    elseif mode.pool == "spells" or mode.pool == "zones" then
        return "Sources", mode.targetsLabel
    elseif mode.field == "taken" then
        return "Abilities", "Sources"
    elseif mode.targetsLabel == "Healed" then
        return "Spells", "Targets healed"
    end
    return "Spells", mode.targets and mode.targetsLabel or nil
end

-- Pure: the tooltip's sections for `item` in `mode`: { title, hint ("Shift" / "Ctrl"), expanded, more (lines left
-- out), lines = { { icon, label, main, extra, share (0..1), r, g, b } } }. opts: spells and targets (lines shown
-- folded), shift, ctrl.
function M.TipSections(segment, item, mode, opts)
    local sections = {}
    if not item then
        return sections
    end
    local spellsTitle, targetsTitle = M.TipHeaders(mode)
    local list = M.Abilities(item, mode, {})
    local total = item[mode.field] or 0
    local top = 0
    for _, entry in ipairs(list) do
        top = math.max(top, M.EntryValue(entry, mode))
    end
    local whole = mode.unit == "deaths" and top or (mode.unit == "uptime" and math.max(M.Duration(segment), 1)
        or total)
    local limit = opts.shift and MAX_LINES or math.max(1, opts.spells or 6)
    if mode.unit == "deaths" then
        limit = math.max(limit, #list)                -- a death's recap is shown whole
    end
    local spells = { title = spellsTitle, hint = "Shift", expanded = opts.shift and true or false, lines = {},
        more = math.max(0, #list - limit) }
    for index = 1, math.min(#list, limit) do
        local entry = list[index]
        local main, extra = M.EntryText(segment, item, mode, entry, total)
        if mode.unit == "deaths" then
            main = string.format("-%.1fs  ", entry.ago or 0) .. main
        end
        local value = M.EntryValue(entry, mode)
        local r, g, b = M.SchoolColor(entry.school)
        if entry.heal then
            r, g, b = 0.30, 0.78, 0.40
        end
        spells.lines[index] = { icon = M.IconOf(entry), label = entry.label or entry.name or "?", main = main,
            extra = extra, share = whole > 0 and math.min(1, value / whole) or 0, r = r, g = g, b = b }
    end
    if #spells.lines > 0 then
        sections[#sections + 1] = spells
    end
    if targetsTitle and mode.unit ~= "deaths" and mode.unit ~= "uptime" then
        local targets = {}
        local sum = M.Targets(item, mode, targets)
        local tLimit = opts.ctrl and MAX_LINES or math.max(1, opts.targets or TARGET_LINES)
        local section = { title = targetsTitle, hint = "Ctrl", expanded = opts.ctrl and true or false, lines = {},
            more = math.max(0, #targets - tLimit) }
        for index = 1, math.min(#targets, tLimit) do
            local target = targets[index]
            local main = mode.unit == "count" and tostring(target.total) or M.Abbrev(target.total)
            local c = M.NameColor(target.name)
            section.lines[index] = { label = target.name, main = main,
                extra = "(" .. M.Percent(target.total, sum) .. ")", share = sum > 0 and target.total / sum or 0,
                r = c[1], g = c[2], b = c[3] }
        end
        if #section.lines > 0 then
            sections[#sections + 1] = section
        end
    end
    return sections
end

-- Pure: the live refresh's clock. state: { wait, shift, ctrl }. Returns true when the tooltip is due a rebuild:
-- `interval` sec since the last, or Shift or Ctrl changed.
function M.TipTick(state, elapsed, interval, shift, ctrl)
    shift, ctrl = shift and true or false, ctrl and true or false
    state.wait = (state.wait or 0) + elapsed
    if shift ~= state.shift or ctrl ~= state.ctrl or state.wait >= interval then
        state.wait, state.shift, state.ctrl = 0, shift, ctrl
        return true
    end
    return false
end

-- The panel ------------------------------------------------------------------------------------------------------

local PAD, HEADER_H = 5, 18
local tip = CreateFrame("Frame", "EmberforgeMeterRowTip", UIParent)
M.rowTip = tip
tip:SetFrameStrata("TOOLTIP")
tip:SetClampedToScreen(true)
tip:EnableMouse(false)
M.Backdrop(tip, { 0.02, 0.02, 0.02, 0.94 }, { 0.30, 0.28, 0.25, 1 })
tip:Hide()
tip.headers, tip.lines, tip.state = {}, {}, {}
tip.name = M.Text(tip, 13)
tip.name:SetJustifyH("LEFT")
tip.mode = M.Text(tip, 12, S.MUTED)
tip.mode:SetJustifyH("RIGHT")
tip.footer = M.Text(tip, 10, { 0.55, 0.53, 0.50 })
tip.footer:SetJustifyH("LEFT")
tip.footer:SetText("Click: breakdown")
tip.empty = M.Text(tip, 12, S.MUTED)
tip.empty:SetText("Nothing in this fight.")

local function Header(index)
    local h = tip.headers[index]
    if h then
        return h
    end
    h = {}
    h.back = M.Flat(tip, "BORDER", { 1, 1, 1, 0.08 })
    h.back:SetHeight(HEADER_H)
    h.accent = M.Flat(tip, "ARTWORK", S.GOLD)
    h.accent:SetWidth(2)
    h.accent:SetHeight(HEADER_H)
    h.text = M.Text(tip, 12, S.GOLD)
    h.text:SetJustifyH("LEFT")
    h.hint = CreateFrame("Frame", nil, tip)
    h.hint:SetHeight(13)
    h.hint:SetWidth(34)
    M.Backdrop(h.hint, { 0, 0, 0, 0.5 }, { 1, 1, 1, 0.18 })
    h.hintText = M.Text(h.hint, 10, S.MUTED)
    h.hintText:SetPoint("CENTER", 0, 0)
    h.more = M.Text(tip, 10, S.MUTED)
    h.more:SetJustifyH("RIGHT")
    tip.headers[index] = h
    return h
end

local function Line(index)
    local l = tip.lines[index]
    if l then
        return l
    end
    l = {}
    l.bar = M.Flat(tip, "BORDER", { 1, 1, 1, 0.1 })
    l.icon = tip:CreateTexture(nil, "ARTWORK")
    l.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    l.value = M.Text(tip, 12)
    l.value:SetJustifyH("RIGHT")
    l.label = M.Text(tip, 12)
    l.label:SetJustifyH("LEFT")
    tip.lines[index] = l
    return l
end

local VALUE = { 1.0, 0.86, 0.52 }

-- Rebuilds the panel for its row's current item (in place: its anchor is left as it is).
function M.RefreshRowTip()
    local window, row = tip.window, tip.row
    local item = row and row.item
    if not window or not window.conf or not item then
        tip:Hide()
        return
    end
    local mode, segment = window:Mode(), M.Segment(window.segment)
    local style = M.db.text
    local size = math.max(10, math.min(16, style.size - 1))
    local lineH = math.max(16, size + 5)
    local width = math.min(380, math.max(250, window.frame:GetWidth() or 0))
    tip:SetWidth(width)
    local tips = M.db.tooltips
    local sections = M.TipSections(segment, item, mode, { spells = tips.spells, shift = IsShiftKeyDown(),
        ctrl = IsControlKeyDown() })
    tip.sections = sections
    local y = -PAD
    local color = window:Color(item, mode)
    M.ApplyText(tip.name, style, size + 1, color)
    tip.name:SetText(item.name or "?")
    M.ApplyText(tip.mode, style, size - 1, S.MUTED)
    tip.mode:SetText(mode.name)
    tip.name:ClearAllPoints()
    tip.name:SetPoint("TOPLEFT", PAD + 1, y)
    tip.name:SetPoint("RIGHT", tip.mode, "LEFT", -6, 0)
    tip.mode:ClearAllPoints()
    tip.mode:SetPoint("TOPRIGHT", -PAD - 1, y - 1)
    y = y - (size + 1) * 1.3 - 3
    local usedLines = 0
    for index, section in ipairs(sections) do
        local h = Header(index)
        h.back:ClearAllPoints()
        h.back:SetPoint("TOPLEFT", 1, y)
        h.back:SetPoint("TOPRIGHT", -1, y)
        h.accent:ClearAllPoints()
        h.accent:SetPoint("TOPLEFT", 1, y)
        M.ApplyText(h.text, style, size, S.GOLD)
        h.text:ClearAllPoints()
        h.text:SetPoint("LEFT", h.back, "LEFT", PAD + 3, 0)
        h.text:SetText(section.title)
        h.hint:ClearAllPoints()
        h.hint:SetPoint("RIGHT", h.back, "RIGHT", -PAD, 0)
        h.hintText:SetText(section.hint)
        local hc = section.expanded and S.GOLD or S.MUTED
        h.hintText:SetTextColor(hc[1], hc[2], hc[3])
        h.hint:SetBackdropBorderColor(hc[1], hc[2], hc[3], section.expanded and 0.7 or 0.18)
        h.more:ClearAllPoints()
        h.more:SetPoint("RIGHT", h.hint, "LEFT", -6, 0)
        h.more:SetText(section.more > 0 and ("+" .. section.more .. " more") or "")
        for _, part in ipairs({ h.back, h.accent, h.text, h.hint, h.more }) do
            part:Show()
        end
        y = y - HEADER_H - 1
        for _, info in ipairs(section.lines) do
            usedLines = usedLines + 1
            local l = Line(usedLines)
            local inner = width - 2
            l.bar:ClearAllPoints()
            l.bar:SetPoint("TOPLEFT", 1, y)
            l.bar:SetHeight(lineH - 1)
            l.bar:SetWidth(math.max(1, inner * info.share))
            l.bar:SetVertexColor(info.r, info.g, info.b, 0.2)
            local x = PAD
            if info.icon then
                l.icon:ClearAllPoints()
                l.icon:SetPoint("TOPLEFT", x, y - 1)
                l.icon:SetWidth(lineH - 3)
                l.icon:SetHeight(lineH - 3)
                l.icon:SetTexture(info.icon)
                l.icon:Show()
                x = x + lineH
            else
                l.icon:Hide()
                x = x + 3
            end
            M.ApplyText(l.value, style, size, VALUE)
            l.value:ClearAllPoints()
            l.value:SetPoint("RIGHT", tip, "TOPRIGHT", -PAD - 1, y - (lineH - 1) / 2)
            l.value:SetText(info.extra ~= "" and (info.main .. " " .. info.extra) or info.main)
            M.ApplyText(l.label, style, size, S.WHITE)
            l.label:ClearAllPoints()
            l.label:SetPoint("LEFT", tip, "TOPLEFT", x, y - (lineH - 1) / 2)
            l.label:SetPoint("RIGHT", l.value, "LEFT", -8, 0)
            l.label:SetText(info.label)
            for _, part in ipairs({ l.bar, l.value, l.label }) do
                part:Show()
            end
            y = y - lineH
        end
        y = y - 3
    end
    for index = #sections + 1, #tip.headers do
        local h = tip.headers[index]
        for _, part in ipairs({ h.back, h.accent, h.text, h.hint, h.more }) do
            part:Hide()
        end
    end
    for index = usedLines + 1, #tip.lines do
        local l = tip.lines[index]
        for _, part in ipairs({ l.bar, l.icon, l.value, l.label }) do
            part:Hide()
        end
    end
    if #sections == 0 then
        tip.empty:ClearAllPoints()
        tip.empty:SetPoint("TOPLEFT", PAD + 1, y - 2)
        tip.empty:Show()
        y = y - 18
    else
        tip.empty:Hide()
    end
    tip.footer:ClearAllPoints()
    tip.footer:SetPoint("TOPLEFT", PAD + 1, y - 1)
    y = y - 14
    tip:SetHeight(-y + PAD - 2)
end

-- Opens the panel for a row of `window`: beside the window at the row (toward the screen's middle), above the row,
-- or at the cursor (the Tooltips page). Placed once: later rebuilds keep it there.
function M.ShowRowTip(window, row)
    tip.window, tip.row = window, row
    tip.state.wait, tip.state.shift, tip.state.ctrl = 0, IsShiftKeyDown() and true or false,
        IsControlKeyDown() and true or false
    tip:ClearAllPoints()
    local anchor = M.db.tooltips.anchor
    local frame = window.frame
    if anchor == "cursor" and GetCursorPosition then
        local x, y = GetCursorPosition()
        local scale = UIParent:GetEffectiveScale() or 1
        tip:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", x / scale + 12, y / scale + 12)
    elseif anchor == "above" then
        tip:SetPoint("BOTTOMLEFT", row, "TOPLEFT", 0, 4)
    elseif (frame:GetLeft() or 0) > (UIParent:GetWidth() or 0) / 2 then
        tip:SetPoint("TOPRIGHT", row, "TOPLEFT", -S.PAD - 3, 0)
    else
        tip:SetPoint("TOPLEFT", row, "TOPRIGHT", S.PAD + 3, 0)
    end
    tip:SetScale(frame:GetScale() or 1)
    M.RefreshRowTip()
    if row.item then
        tip:Show()
    end
end

function M.HideRowTip(row)
    if row == nil or tip.row == row then
        tip:Hide()
        tip.window, tip.row = nil, nil
    end
end

tip:SetScript("OnUpdate", function(self, elapsed)
    local row = self.row
    if not row or not row:IsShown() or not MouseIsOver(row) then
        M.HideRowTip()                              -- the row went away under the cursor (or no OnLeave came)
        return
    end
    if M.TipTick(self.state, elapsed, M.db.general.interval, IsShiftKeyDown(), IsControlKeyDown()) then
        M.RefreshRowTip()
    end
end)
