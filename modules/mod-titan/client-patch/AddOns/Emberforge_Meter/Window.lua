-- Emberforge Meter: the meter windows. Each has its own mode and fight: a title bar (mode and fight on one line, the
-- fight's clock, then the buttons: mode, fight and report open their menus on hover; settings, clear and close), a
-- bar a row scaled to the top one, and while the cursor is over it the lock button and the resize grip (bottom
-- right). Drag it from anywhere (the game starts a drag only once the mouse has moved a few pixels, so a click on a
-- row still opens the breakdown) unless locked. Dropped within SNAP px of another window's edge, it snaps flush
-- against it and joins it: joined windows move together until ungrouped. Everything is saved per character.
local M = EmberforgeMeter
local S = M.S

local SNAP = 12                                  -- px from another window's edge to snap and join
local MIN_W, MIN_H, MAX_W, MAX_H = 170, 60, 800, 900
local MAX_WINDOWS = 10
local ROWS_AT_FIRST = 8

M.windows = {}

-- Snapping and groups (pure) ----------------------------------------------------------------------------------------

-- rect and others: { left, bottom, width, height[, id] } in one coordinate space. If rect is within `dist` of an
-- edge of one of `others` (and overlaps it along that edge), returns the left and bottom that put it flush against
-- that edge (its other edge aligned when within `dist` too), the other's id and the side ("left", "right", "top",
-- "bottom": where rect ends up). Else nil.
function M.Snap(rect, others, dist)
    local best, bestX, bestY, bestId, bestSide = dist + 0.001, nil, nil, nil, nil
    local right, top = rect.left + rect.width, rect.bottom + rect.height
    for _, o in ipairs(others) do
        local oRight, oTop = o.left + o.width, o.bottom + o.height
        local vertical = rect.bottom <= oTop + dist and top >= o.bottom - dist
        local horizontal = rect.left <= oRight + dist and right >= o.left - dist
        local function AlignY()
            if math.abs(top - oTop) <= dist then
                return oTop - rect.height
            elseif math.abs(rect.bottom - o.bottom) <= dist then
                return o.bottom
            end
            return rect.bottom
        end
        local function AlignX()
            if math.abs(rect.left - o.left) <= dist then
                return o.left
            elseif math.abs(right - oRight) <= dist then
                return oRight - rect.width
            end
            return rect.left
        end
        local function Try(d, x, y, side)
            if d < best then
                best, bestX, bestY, bestId, bestSide = d, x, y, o.id, side
            end
        end
        if vertical then
            Try(math.abs(rect.left - oRight), oRight, AlignY(), "right")
            Try(math.abs(right - o.left), o.left - rect.width, AlignY(), "left")
        end
        if horizontal then
            Try(math.abs(rect.bottom - oTop), AlignX(), oTop, "top")
            Try(math.abs(top - o.bottom), AlignX(), o.bottom - rect.height, "bottom")
        end
    end
    if bestId == nil then
        return nil
    end
    return bestX, bestY, bestId, bestSide
end

-- confs: the saved windows; a group is a number shared by its members' `group`.
function M.JoinGroups(confs, a, b)
    local ga, gb = confs[a].group, confs[b].group
    if ga and gb then
        if ga ~= gb then
            for _, conf in ipairs(confs) do
                if conf.group == gb then
                    conf.group = ga
                end
            end
        end
    elseif ga then
        confs[b].group = ga
    elseif gb then
        confs[a].group = gb
    else
        local id = 0
        for _, conf in ipairs(confs) do
            id = math.max(id, conf.group or 0)
        end
        confs[a].group, confs[b].group = id + 1, id + 1
    end
end

-- Fills `out` with the indexes of the windows joined to window `index` (not itself).
function M.GroupMembers(confs, index, out)
    out = out or {}
    for i = #out, 1, -1 do
        out[i] = nil
    end
    local group = confs[index] and confs[index].group
    if group then
        for i, conf in ipairs(confs) do
            if i ~= index and conf.group == group then
                out[#out + 1] = i
            end
        end
    end
    return out
end

-- A group of one is no group.
function M.TidyGroups(confs)
    local counts = {}
    for _, conf in ipairs(confs) do
        if conf.group then
            counts[conf.group] = (counts[conf.group] or 0) + 1
        end
    end
    for _, conf in ipairs(confs) do
        if conf.group and counts[conf.group] < 2 then
            conf.group = nil
        end
    end
end

-- Splits window `index`'s whole group.
function M.Ungroup(confs, index)
    local group = confs[index] and confs[index].group
    if not group then
        return
    end
    for _, conf in ipairs(confs) do
        if conf.group == group then
            conf.group = nil
        end
    end
end

-- A window --------------------------------------------------------------------------------------------------------

local W = {}
W.__index = W

local function Locked()
    return M.db.window.locked
end

local function FirstHeight()
    local b = M.db.bars
    return S.TITLE_H + S.PAD * 2 + ROWS_AT_FIRST * b.height + (ROWS_AT_FIRST - 1) * b.spacing + 2
end

function W:Rect()
    local frame = self.frame
    return { left = frame:GetLeft() or 0, bottom = frame:GetBottom() or 0, width = frame:GetWidth() or 0,
        height = frame:GetHeight() or 0, id = self.index }
end

-- Anchors the window by its bottom left corner and saves it there.
function W:PlaceAt(x, y)
    self.frame:ClearAllPoints()
    self.frame:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", x, y)
    if self.conf then
        self.conf.x, self.conf.y = x, y
    end
end

function W:SavePlace()
    local left, bottom = self.frame:GetLeft(), self.frame:GetBottom()
    if left and bottom then
        self:PlaceAt(left, bottom)
    end
    self.conf.width, self.conf.height = self.frame:GetWidth(), self.frame:GetHeight()
end

function W:StartDrag()
    if Locked() or self.dragging then
        return
    end
    M.MenuClose()
    M.tip:Hide()
    self.dragging = true
    local left, bottom = self.frame:GetLeft() or 0, self.frame:GetBottom() or 0
    self.followers = M.GroupMembers(M.db.windows, self.index, self.followers)
    for _, i in ipairs(self.followers) do
        local other = M.windows[i]
        if other and other.frame:IsShown() then           -- joined windows ride along, anchored to this one
            local x, y = (other.frame:GetLeft() or 0) - left, (other.frame:GetBottom() or 0) - bottom
            other.frame:ClearAllPoints()
            other.frame:SetPoint("BOTTOMLEFT", self.frame, "BOTTOMLEFT", x, y)
        end
    end
    self.frame:StartMoving()
end

function W:StopDrag()
    if not self.dragging then
        return
    end
    self.dragging = false
    self.frame:StopMovingOrSizing()
    self.frame:SetUserPlaced(false)                 -- placed by the add-on, not the game's layout cache
    self.movedAt = GetTime()                        -- the release after a drag is not a click
    local rect = self:Rect()
    local others = {}
    local joined = {}
    for _, i in ipairs(self.followers) do
        joined[i] = true
    end
    for i, other in ipairs(M.windows) do
        if i ~= self.index and not joined[i] and other.conf and other.frame:IsShown() then
            others[#others + 1] = other:Rect()
        end
    end
    local x, y, target = M.Snap(rect, others, SNAP)
    self:PlaceAt(x or rect.left, y or rect.bottom)
    for _, i in ipairs(self.followers) do
        local other = M.windows[i]
        if other and other.frame:IsShown() then
            other:SavePlace()
        end
    end
    if target then
        M.JoinGroups(M.db.windows, self.index, target)
    end
end

function W:JustMoved()
    return self.movedAt ~= nil and GetTime() - self.movedAt < 0.2
end

function W:Mode()
    return M.Mode(self.conf and self.conf.mode)
end

function W:SetMode(key)
    self.conf.mode, self.offset = key, 0
    self:Refresh()
end

function W:SetSegment(index)
    self.segment, self.offset = index, 0
    self.conf.segment = index ~= -1 and 0 or -1     -- a past fight is not kept across logins
    self:Refresh()
end

-- Menus -----------------------------------------------------------------------------------------------------------

function W:ModeMenu()
    local items = {}
    local current = self:Mode()
    for _, category in ipairs(M.CATEGORIES) do
        local sub = {}
        for _, mode in ipairs(category.modes) do
            sub[#sub + 1] = { text = mode.name, icon = mode.icon, checked = mode == current,
                func = function() self:SetMode(mode.key) end }
        end
        items[#items + 1] = { text = category.name, icon = category.icon, sub = sub,
            checked = category.key == current.category }
    end
    items[#items + 1] = { separator = true }
    items[#items + 1] = { text = "New window", icon = "Interface\\Icons\\INV_Misc_Note_01",
        func = function() M.NewWindow() end }
    if self.conf.group then
        items[#items + 1] = { text = "Ungroup", icon = "Interface\\Icons\\Ability_Rogue_Disguise",
            func = function() M.Ungroup(M.db.windows, self.index) end }
    end
    items[#items + 1] = { text = Locked() and "Unlock windows" or "Lock windows",
        icon = "Interface\\Icons\\INV_Misc_Key_03", func = function() M.SetLocked(not Locked()) end }
    items[#items + 1] = { text = "Settings", icon = "Interface\\Icons\\INV_Misc_Gear_01",
        func = function() M.OpenSettings() end }
    return items
end

function W:SegmentMenu()
    local items = {
        { text = "Current fight", icon = "Interface\\Icons\\Ability_DualWield", checked = self.segment == 0,
            right = M.Segment(0) and M.Clock(M.Duration(M.Segment(0))) or nil,
            func = function() self:SetSegment(0) end },
        { text = "Overall", icon = "Interface\\Icons\\INV_Misc_Book_09", checked = self.segment == -1,
            right = M.Clock(M.Duration(M.overall)), func = function() self:SetSegment(-1) end },
    }
    if #M.history > 0 then
        items[#items + 1] = { separator = true }
    end
    for index, fight in ipairs(M.history) do
        items[#items + 1] = { text = fight.name, checked = self.segment == index, right = M.Clock(M.Duration(fight)),
            func = function() self:SetSegment(index) end }
    end
    items[#items + 1] = { separator = true }
    items[#items + 1] = { text = "Clear all fights", icon = "Interface\\Icons\\Spell_Shadow_SacrificialShield",
        func = function() M.ClearAll() end }
    return items
end

-- Report: the top N of what this window shows, to a channel.
function W:Report(channel, target)
    local lines = M.ReportLines(self.segment, self.conf.mode, M.db.general.reportLines)
    if #lines == 0 then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff8000Emberforge Meter|r: nothing to report.")
        return
    end
    for _, line in ipairs(lines) do
        SendChatMessage(line, channel, nil, target)
    end
end

function W:ReportMenu()
    local target = UnitIsPlayer("target") and UnitName("target")
    local lines = {}
    for _, count in ipairs({ 3, 5, 10, 15, 25 }) do
        lines[#lines + 1] = { text = "Top " .. count, checked = M.db.general.reportLines == count,
            func = function() M.db.general.reportLines = count end }
    end
    return {
        { text = "Report the top " .. M.db.general.reportLines, isTitle = true },
        { text = "Say", icon = "Interface\\Icons\\Spell_Holy_Silence", func = function() self:Report("SAY") end },
        { text = "Party", icon = "Interface\\Icons\\INV_Misc_GroupNeedMore", disabled = GetNumPartyMembers() == 0,
            func = function() self:Report("PARTY") end },
        { text = "Raid", icon = "Interface\\Icons\\INV_Misc_GroupLooking", disabled = GetNumRaidMembers() == 0,
            func = function() self:Report("RAID") end },
        { text = "Guild", icon = "Interface\\Icons\\INV_Shirt_GuildTabard_01", disabled = not IsInGuild(),
            func = function() self:Report("GUILD") end },
        { text = target and ("Whisper " .. target) or "Whisper (target a player)",
            icon = "Interface\\Icons\\INV_Letter_15", disabled = not target,
            func = function() self:Report("WHISPER", target) end },
        { separator = true },
        { text = "How many", icon = "Interface\\Icons\\INV_Misc_Note_02", sub = lines },
    }
end

-- Rows and tooltips -----------------------------------------------------------------------------------------------

function W:RowTooltip(row)
    local item, segment = row.item, M.Segment(self.segment)
    if not item or not segment then
        return
    end
    local mode = self:Mode()
    local tip, tips = M.tip, M.db.tooltips
    local color = self:Color(item, mode)
    M.TipStart(row, tips.anchor)
    tip:AddDoubleLine(item.name, mode.name, color[1], color[2], color[3], S.MUTED[1], S.MUTED[2], S.MUTED[3])
    local list = M.Abilities(item, mode, self.tipList)
    local total = item[mode.field] or 0
    local count = mode.unit == "deaths" and #list or math.min(tips.spells, #list)
    for index = 1, count do
        local entry = list[index]
        local main, extra = M.EntryText(segment, item, mode, entry, total)
        local r, g, b = M.SchoolColor(entry.school)
        if mode.unit == "deaths" then
            main = string.format("-%.1fs  ", entry.ago or 0) .. main
        end
        tip:AddDoubleLine("|T" .. M.IconOf(entry) .. ":16|t " .. entry.label, main .. " " .. S.MUTED_CODE .. extra
            .. "|r", r, g, b, S.WHITE[1], S.WHITE[2], S.WHITE[3])
    end
    if mode.field == "healing" and (item.overheal or 0) > 0 then
        M.TipLine("Overhealing", M.Abbrev(item.overheal) .. " (" .. M.Percent(item.overheal, item.overheal
            + item.healing) .. ")")
    end
    tip:AddLine("Click: breakdown", S.MUTED[1], S.MUTED[2], S.MUTED[3])
    tip:Show()
end

-- A row's colour: yours (the Bars page), a stable one per name, or the school's for a spell.
function W:Color(item, mode)
    if mode.pool == "spells" or mode.pool == "zones" then
        local r, g, b = M.SchoolBar(item.school)
        self.schoolColor = self.schoolColor or {}
        self.schoolColor[1], self.schoolColor[2], self.schoolColor[3] = r, g, b
        return self.schoolColor
    end
    return M.NameColor(item.name, item.mine)
end

function W:Row(index)
    local row = self.rows[index]
    if row then
        return row
    end
    row = M.NewRow(self.frame, self.frame:GetName() .. "Row" .. index)
    row:RegisterForDrag("LeftButton")
    row:SetScript("OnDragStart", function() self:StartDrag() end)
    row:SetScript("OnDragStop", function() self:StopDrag() end)
    row:SetScript("OnMouseWheel", function(_, delta) self:Scroll(delta) end)
    row:SetScript("OnClick", function(r, mouse)
        if self:JustMoved() then
            return
        elseif mouse == "RightButton" then
            M.MenuOpen(self.modeButton, self:ModeMenu())
        elseif r.item then
            M.OpenBreakdown(self, r.item.guid)
        end
    end)
    row:SetScript("OnEnter", function(r)
        r.glow:Show()
        self:RowTooltip(r)
    end)
    row:SetScript("OnLeave", function(r)
        r.glow:Hide()
        M.tip:Hide()
    end)
    M.RowLook(row, M.db.bars)
    self.rows[index] = row
    return row
end

function W:Scroll(delta)
    local most = math.max(0, #self.ranked - self.visible)
    self.offset = math.min(most, math.max(0, self.offset - delta * M.db.general.wheel))
    self:Refresh()
end

function W:Layout()
    local b = M.db.bars
    local height = (self.frame:GetHeight() or 0) - S.TITLE_H - S.PAD * 2 + b.spacing
    self.visible = math.max(1, math.floor(height / (b.height + b.spacing)))
    for index = 1, math.max(self.visible, #self.rows) do
        local row = self:Row(index)
        row:ClearAllPoints()
        row:SetPoint("TOPLEFT", self.frame, "TOPLEFT", S.PAD, -S.TITLE_H - S.PAD - (index - 1) * (b.height
            + b.spacing))
        row:SetPoint("RIGHT", self.frame, "RIGHT", -S.PAD, 0)
    end
end

-- Look and refresh --------------------------------------------------------------------------------------------------

-- Applies every look setting (window, title bar, bars) to this window.
function W:ApplyLook()
    local db = M.db
    local frame = self.frame
    frame:SetScale(db.window.scale)
    frame:SetBackdropColor(S.BACK[1], S.BACK[2], S.BACK[3], db.window.alpha)
    frame:SetBackdropBorderColor(S.EDGE[1], S.EDGE[2], S.EDGE[3], db.window.border and S.EDGE[4] or 0)
    local t = db.title
    M.SetFont(self.title, t.fontSize, S.TITLE_FONT)
    M.OneLine(self.title, t.fontSize)
    M.SetFont(self.clock, t.fontSize - 1)
    M.OneLine(self.clock, t.fontSize)
    local last
    for _, button in ipairs(self.buttons) do
        button:ClearAllPoints()
        if t[button.key] then
            if last then
                button:SetPoint("RIGHT", last, "LEFT", -S.BUTTON_GAP, 0)
            else
                button:SetPoint("RIGHT", self.titleBar, "RIGHT", -5, 0)
            end
            button:Show()
            last = button
        else
            button:Hide()
        end
    end
    self.clock:ClearAllPoints()
    if last then
        self.clock:SetPoint("RIGHT", last, "LEFT", -6, 0)
    else
        self.clock:SetPoint("RIGHT", self.titleBar, "RIGHT", -6, 0)
    end
    self.title:SetPoint("RIGHT", self.clock, "LEFT", -6, 0)
    for _, row in ipairs(self.rows) do
        M.RowLook(row, db.bars)
    end
    self:Layout()
    self:SetClickable(not (db.window.clickThrough and self.inCombat))
end

function W:SetClickable(clickable)
    self.frame:EnableMouse(clickable)
    self.titleBar:EnableMouse(clickable)
    for _, row in ipairs(self.rows) do
        row:EnableMouse(clickable)
    end
    for _, button in ipairs(self.buttons) do
        button:EnableMouse(clickable)
    end
end

function W:Refresh()
    if not self.conf then
        return
    end
    local db = M.db
    self.serial = M.serial
    local segment = M.Segment(self.segment)
    local mode = self:Mode()
    self.title:SetText(mode.name .. "  " .. S.TITLE_MUTED_CODE .. M.SegmentName(self.segment) .. "|r")
    self.clock:SetText(segment and M.Clock(M.Duration(segment)) or "")
    self.sum = M.Rank(segment, mode, self.ranked)
    local ranked = self.ranked
    self.offset = math.min(self.offset, math.max(0, #ranked - self.visible))
    local top = ranked[1] and ranked[1].sortValue or 0
    local b = db.bars
    for index, row in ipairs(self.rows) do
        local item = index <= self.visible and ranked[self.offset + index]
        row.item = item or nil
        if item then
            local color = self:Color(item, mode)
            row.bar:SetStatusBarColor(color[1], color[2], color[3], 1)
            row.bar:SetValue(top > 0 and item.sortValue / top or 0)
            if b.icons then
                row.icon:SetTexture(M.IconOf(M.TopAbility(item, mode)))
            end
            local main, extra = M.ValueParts(segment, item, mode, self.sum, b)
            M.RowTexts(row, b.rank and (self.offset + index) or nil, item.name, main, extra)
            row:Show()
        else
            row:Hide()
        end
    end
    if #ranked == 0 then
        self.empty:SetText(segment and "Nothing yet." or "No fights yet.")
        self.empty:Show()
    else
        self.empty:Hide()
    end
    if M.BreakdownShows and M.BreakdownShows(self) then
        M.RefreshBreakdown()
    end
end

function W:UpdateHover()
    local over = MouseIsOver(self.frame)
    if over and not Locked() then
        self.grip:Show()
    else
        self.grip:Hide()
    end
    if over then
        local art = Locked() and "Lock" or "Unlock"
        if self.lockArt ~= art then
            self.lockArt = art
            self.lock.glyph:SetTexture(S.ART .. art)
        end
        self.lock:Show()
    else
        self.lock:Hide()
    end
end

-- Building a window -------------------------------------------------------------------------------------------------

local function NewWindow(index)
    local self = setmetatable({ index = index, rows = {}, ranked = {}, tipList = {}, offset = 0, visible = 0,
        sum = 0, segment = 0, buttons = {} }, W)
    local name = "EmberforgeMeterWindow" .. index
    local frame = CreateFrame("Frame", name, UIParent)
    self.frame = frame
    frame:SetFrameStrata("MEDIUM")
    frame:SetClampedToScreen(true)
    frame:SetMovable(true)
    frame:SetResizable(true)
    frame:SetMinResize(MIN_W, MIN_H)
    frame:SetMaxResize(MAX_W, MAX_H)
    frame:EnableMouse(true)
    frame:EnableMouseWheel(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", function() self:StartDrag() end)
    frame:SetScript("OnDragStop", function() self:StopDrag() end)
    frame:SetScript("OnMouseWheel", function(_, delta) self:Scroll(delta) end)
    frame:SetScript("OnMouseUp", function(_, mouse)
        if mouse == "RightButton" and not self:JustMoved() then
            M.MenuOpen(self.modeButton, self:ModeMenu())
        end
    end)
    M.Backdrop(frame, { S.BACK[1], S.BACK[2], S.BACK[3], 0.8 }, S.EDGE)

    local titleBar = CreateFrame("Button", name .. "Title", frame)
    self.titleBar = titleBar
    titleBar:SetHeight(S.TITLE_H)
    titleBar:SetPoint("TOPLEFT", 1, -1)
    titleBar:SetPoint("TOPRIGHT", -1, -1)
    titleBar:RegisterForClicks("LeftButtonUp", "RightButtonUp")
    titleBar:RegisterForDrag("LeftButton")
    titleBar:SetScript("OnDragStart", function() self:StartDrag() end)
    titleBar:SetScript("OnDragStop", function() self:StopDrag() end)
    titleBar:SetScript("OnClick", function(_, mouse)
        if self:JustMoved() then
            return
        elseif mouse == "RightButton" then
            M.MenuOpen(self.modeButton, self:ModeMenu())
        else
            M.MenuOpen(self.segmentButton, self:SegmentMenu())
        end
    end)
    M.Flat(titleBar, "BACKGROUND", S.TITLE_BACK):SetAllPoints()
    local accent = M.Flat(titleBar, "BORDER", S.TITLE_LINE)
    accent:SetHeight(1)
    accent:SetPoint("BOTTOMLEFT")
    accent:SetPoint("BOTTOMRIGHT")
    self.title = M.Text(titleBar, 12, S.GOLD, S.TITLE_FONT)
    self.title:SetPoint("LEFT", 6, 0)
    self.title:SetJustifyH("LEFT")
    self.clock = M.Text(titleBar, 11, S.MUTED)
    self.clock:SetJustifyH("RIGHT")

    -- Right to left.
    local function Add(key, art, tipText, onClick)
        local button = M.GlyphButton(titleBar, art, tipText, onClick)
        button.key = key
        self.buttons[#self.buttons + 1] = button
        return button
    end
    Add("close", "Close", "Hide this window (/meters show brings it back)", function() M.SetShown(self, false) end)
    Add("reset", "Reset", "Clear all fights", function() M.ClearAll() end)
    Add("settings", "Settings", "Settings", function() M.OpenSettings() end)
    self.reportButton = Add("report", "Report", nil)
    self.segmentButton = Add("segment", "Segment", nil)
    self.modeButton = Add("mode", "Mode", nil)
    M.HoverMenu(self.reportButton, function() return self:ReportMenu() end)
    M.HoverMenu(self.segmentButton, function() return self:SegmentMenu() end)
    M.HoverMenu(self.modeButton, function() return self:ModeMenu() end)

    self.empty = M.Text(frame, 12, S.MUTED)
    self.empty:SetPoint("TOP", 0, -S.TITLE_H - 16)
    self.empty:SetText("No fights yet.")

    local grip = CreateFrame("Button", name .. "Grip", frame)
    self.grip = grip
    grip:SetWidth(14)
    grip:SetHeight(14)
    grip:SetPoint("BOTTOMRIGHT", -1, 1)
    grip:SetFrameLevel(frame:GetFrameLevel() + 10)
    grip.glyph = grip:CreateTexture(nil, "OVERLAY")
    grip.glyph:SetAllPoints()
    grip.glyph:SetTexture(S.ART .. "Grip")
    grip.glyph:SetVertexColor(unpack(S.GLYPH))
    grip:SetScript("OnMouseDown", function()
        if not Locked() then
            frame:StartSizing("BOTTOMRIGHT")
        end
    end)
    grip:SetScript("OnMouseUp", function()
        frame:StopMovingOrSizing()
        frame:SetUserPlaced(false)
        self:SavePlace()
    end)
    grip:SetScript("OnEnter", function(g) g.glyph:SetVertexColor(unpack(S.GLYPH_HOVER)) end)
    grip:SetScript("OnLeave", function(g) g.glyph:SetVertexColor(unpack(S.GLYPH)) end)
    grip:Hide()

    local lock = M.GlyphButton(frame, "Unlock", "Lock or unlock the windows", function() M.SetLocked(not Locked()) end)
    self.lock = lock
    lock:SetPoint("BOTTOMRIGHT", -18, 1)
    lock:SetFrameLevel(frame:GetFrameLevel() + 10)
    lock:Hide()

    frame:SetScript("OnSizeChanged", function()
        self:Layout()
        self:Refresh()
    end)
    local wait = 0
    frame:SetScript("OnUpdate", function(_, elapsed)
        self:UpdateHover()
        wait = wait + elapsed
        if wait < M.db.general.interval then
            return
        end
        wait = 0
        if self.serial ~= M.serial or (M.Live() and self.segment <= 0) then
            self:Refresh()
        end
    end)
    return self
end

-- Puts saved window `conf` in this frame: mode, fight, size, place, shown.
function W:Bind(conf, index)
    self.conf, self.index = conf, index
    self.segment, self.offset = conf.segment == -1 and -1 or 0, 0
    local frame = self.frame
    frame:SetWidth(math.min(MAX_W, math.max(MIN_W, conf.width or 300)))
    frame:SetHeight(math.min(MAX_H, math.max(MIN_H, conf.height or FirstHeight())))
    frame:ClearAllPoints()
    if conf.x and conf.y then
        self:PlaceAt(conf.x, conf.y)
    else
        if conf.oldPoint then
            local p = conf.oldPoint
            frame:SetPoint(p[1], UIParent, p[2], p[3], p[4])
            conf.oldPoint = nil
        else
            frame:SetPoint("BOTTOMRIGHT", UIParent, "BOTTOMRIGHT", -40 - (index - 1) * ((conf.width or 300) + 2),
                180)
        end
        local left, bottom = frame:GetLeft(), frame:GetBottom()
        if left and bottom then
            self:PlaceAt(left, bottom)
        end
    end
    self:ApplyLook()
    if conf.hidden then
        frame:Hide()
    else
        frame:Show()
    end
    self:Refresh()
end

-- Every saved window in a frame (made as needed), the frames left over hidden.
function M.BindWindows()
    local confs = M.db.windows
    M.TidyGroups(confs)
    for index, conf in ipairs(confs) do
        local window = M.windows[index] or NewWindow(index)
        M.windows[index] = window
        window:Bind(conf, index)
    end
    for index = #confs + 1, #M.windows do
        local window = M.windows[index]
        window.conf = nil
        window.frame:Hide()
    end
end

-- Windows: new, delete, reset place, show, lock ---------------------------------------------------------------------

local function Say(text)
    DEFAULT_CHAT_FRAME:AddMessage("|cffff8000Emberforge Meter|r: " .. text)
end

function M.WindowCount()
    return #M.db.windows
end

-- A new window, left of the last one, showing what the last one does not (Healing Done beside Damage Done).
function M.NewWindow(mode)
    local confs = M.db.windows
    if #confs >= MAX_WINDOWS then
        Say("at most " .. MAX_WINDOWS .. " windows.")
        return nil
    end
    local last = confs[#confs]
    local conf = M.NewWindowConf(mode or (last and last.mode == "damage" and "healing") or "damage")
    if last and last.x then
        conf.width, conf.height = last.width, last.height
        conf.x, conf.y = last.x - (conf.width or 300) - 24, last.y
    end
    confs[#confs + 1] = conf
    M.BindWindows()
    if M.RefreshOptions then
        M.RefreshOptions()
    end
    return M.windows[#confs]
end

function M.DeleteWindow(index)
    local confs = M.db.windows
    if #confs <= 1 or not confs[index] then
        Say("the last window cannot be deleted (hide it instead).")
        return
    end
    if M.BreakdownShows and M.BreakdownShows(M.windows[index]) then
        M.breakdown:Hide()
    end
    table.remove(confs, index)
    M.BindWindows()
    if M.RefreshOptions then
        M.RefreshOptions()
    end
end

function M.ResetPosition(index)
    local conf = M.db.windows[index]
    if not conf then
        return
    end
    M.Ungroup(M.db.windows, index)
    conf.x, conf.y, conf.oldPoint = nil, nil, nil
    conf.width, conf.height = 300, nil
    M.BindWindows()
end

-- shown for one window, or every window when `window` is nil.
function M.SetShown(window, shown)
    local list = window and { window } or M.windows
    for _, w in ipairs(list) do
        if w.conf then
            w.conf.hidden = not shown
            if shown then
                w.frame:Show()
                w:Refresh()
            else
                w.frame:Hide()
                if M.BreakdownShows and M.BreakdownShows(w) then
                    M.breakdown:Hide()
                end
            end
        end
    end
    if M.RefreshOptions then
        M.RefreshOptions()
    end
end

function M.SetLocked(locked)
    M.db.window.locked = locked and true or false
    for _, window in ipairs(M.windows) do
        if window.conf then
            window:UpdateHover()
        end
    end
    if M.RefreshOptions then
        M.RefreshOptions()
    end
end

-- Clears every fight at once, no question asked.
function M.ClearAll()
    M.Reset()
    M.RefreshAll()
end

function M.RefreshAll()
    for _, window in ipairs(M.windows) do
        if window.conf then
            window:Refresh()
        end
    end
end

function M.ApplyAll()
    for _, window in ipairs(M.windows) do
        if window.conf then
            window:ApplyLook()
            window:Refresh()
        end
    end
    if M.ApplyBreakdownLook then
        M.ApplyBreakdownLook()
    end
end

-- Click-through in combat (the Window page).
function M.OnCombat(inCombat)
    for _, window in ipairs(M.windows) do
        window.inCombat = inCombat
        if window.conf then
            window:SetClickable(not (M.db.window.clickThrough and inCombat))
        end
    end
end

-- Erase data (the General page): on entering a new instance, clear, or ask.
StaticPopupDialogs["EMBERFORGE_METER_ERASE"] = {
    text = "Emberforge Meter: you entered an instance. Clear every fight?",
    button1 = YES or "Yes",
    button2 = NO or "No",
    OnAccept = function() M.ClearAll() end,
    timeout = 0,
    whileDead = true,
    hideOnEscape = true,
}

local lastInstance
function M.OnZone()
    local inside, kind = IsInInstance()
    if not inside or kind == "none" then
        lastInstance = nil
        return
    end
    local name = GetInstanceInfo and GetInstanceInfo() or kind
    if name == lastInstance then
        return
    end
    lastInstance = name
    local erase = M.db.general.erase
    if erase == "instance" then
        M.ClearAll()
    elseif erase == "ask" then
        StaticPopup_Show("EMBERFORGE_METER_ERASE")
    end
end

-- Login and slash -----------------------------------------------------------------------------------------------------

local loader = CreateFrame("Frame")
loader:RegisterEvent("PLAYER_LOGIN")
loader:SetScript("OnEvent", function()
    M.LoadSettings()
    M.BindWindows()
end)

local HELP = "|cffff8000Emberforge Meter|r: /meters (settings), /meters new, reset, show, hide, toggle, lock, unlock."
SLASH_EMBERFORGEMETER1 = "/meters"
SlashCmdList.EMBERFORGEMETER = function(text)
    text = strlower(strtrim(text or ""))
    if text == "" or text == "settings" or text == "options" then
        M.OpenSettings()
    elseif text == "new" then
        M.NewWindow()
    elseif text == "reset" then
        M.ClearAll()
    elseif text == "show" then
        M.SetShown(nil, true)
    elseif text == "hide" then
        M.SetShown(nil, false)
    elseif text == "toggle" then
        local anyShown = false
        for _, window in ipairs(M.windows) do
            anyShown = anyShown or (window.conf ~= nil and window.frame:IsShown())
        end
        M.SetShown(nil, not anyShown)
    elseif text == "lock" then
        M.SetLocked(true)
    elseif text == "unlock" then
        M.SetLocked(false)
    else
        DEFAULT_CHAT_FRAME:AddMessage(HELP)
    end
end
