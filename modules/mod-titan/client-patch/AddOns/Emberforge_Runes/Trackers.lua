-- Emberforge Runes: the rune trackers. What a bound Legendary Rune builds up (Rot, Whispers, Charges, the
-- Wellspring...) as bars of the player's own making, or as buff icons: texture, colours, size, icon, spark, break
-- points, markers, text with tokens, font, recolour, glow when full, when to show; any texture or font another add-on
-- shares through LibSharedMedia; the default UI's look or, with ElvUI, ElvUI's. The server sends the values (EFRN
-- T,...: src/runes.cpp Track) whenever they change; a time is counted down here. /runes bars (or /runebars): the
-- editor. Settings: TrackerData.lua.

local T = EmberforgeTrackers
local PREFIX = "EFRN"
local SPARK = "Interface\\CastingBar\\UI-CastingBar-Spark"
local WHITE = "Interface\\Buttons\\WHITE8X8"
local BRONZE = { 0.72, 0.55, 0.26 }

local active = {}           -- id -> { rune, key, value, most, left, at, shown value }
local order = {}            -- the ids as the server sent them
local bars, buffs = {}, {}  -- id -> frame
local editor                -- the editor (built when first opened)
local testing = false
T.active, T.order = active, order

-- The 3.3.5 client has no SetShown.
local function Shown(frame, shown)
    if shown then
        frame:Show()
    else
        frame:Hide()
    end
end

-- ---- The skin ---------------------------------------------------------------------------------------------------
local function ElvUIEngine()
    if IsAddOnLoaded and IsAddOnLoaded("ElvUI") and ElvUI then
        return unpack(ElvUI)
    end
end

function T.Skin()
    local skin = T.DB().skin
    if skin == "auto" then
        return ElvUIEngine() and "elvui" or "default"
    end
    if skin == "elvui" and not ElvUIEngine() then
        return "default"
    end
    return skin
end

local function SkinTexture()
    local E = T.Skin() == "elvui" and ElvUIEngine()
    return E and E.media and E.media.normTex or T.ART .. "TrackerGlaze"
end

local function SkinFont()
    local E = T.Skin() == "elvui" and ElvUIEngine()
    return E and E.media and E.media.normFont or STANDARD_TEXT_FONT or "Fonts\\FRIZQT__.TTF"
end

-- ---- Holders: where the bars and the buff icons sit (dragged while unlocked) ---------------------------------------
local function Holder(name, label, point)
    local holder = CreateFrame("Frame", name, UIParent)
    holder:SetWidth(220)
    holder:SetHeight(20)
    holder:SetMovable(true)
    holder:SetClampedToScreen(true)
    holder:SetFrameStrata("MEDIUM")
    holder.point = point
    holder.mover = CreateFrame("Frame", nil, holder)
    holder.mover:SetAllPoints()
    holder.mover:SetFrameLevel(holder:GetFrameLevel() + 20)
    holder.mover:EnableMouse(true)
    holder.mover:RegisterForDrag("LeftButton")
    local shade = holder.mover:CreateTexture(nil, "BACKGROUND")
    shade:SetAllPoints()
    shade:SetTexture(0.95, 0.55, 0.15, 0.25)
    local title = holder.mover:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    title:SetPoint("BOTTOM", holder.mover, "TOP", 0, 2)
    title:SetText(label .. " (drag)")
    holder.mover:SetScript("OnDragStart", function()
        holder:StartMoving()
    end)
    holder.mover:SetScript("OnDragStop", function()
        holder:StopMovingOrSizing()
        local a, _, b, x, y = holder:GetPoint()
        T.DB()[point] = { a, b, math.floor(x + 0.5), math.floor(y + 0.5) }
    end)
    holder.mover:Hide()
    return holder
end

local group = Holder("EmberforgeTrackerBars", "Rune Trackers", "point")
local buffRow = Holder("EmberforgeTrackerBuffs", "Rune Tracker Buffs", "buffPoint")
local DEFAULT_POINTS = { point = { "BOTTOM", "BOTTOM", 0, 210 }, buffPoint = { "TOPRIGHT", "TOPRIGHT", -210, -112 } }

local function Place(holder)
    local p = T.DB()[holder.point]
    if type(p) ~= "table" or not p[1] then
        p = DEFAULT_POINTS[holder.point]
    end
    holder:ClearAllPoints()
    holder:SetPoint(p[1], UIParent, p[2], tonumber(p[3]) or 0, tonumber(p[4]) or 0)
    holder:SetScale(T.DB().scale)
end

-- ---- Drawing pieces ------------------------------------------------------------------------------------------------
local function Lines(frame, layer, inset)
    local lines = {}
    for i = 1, 4 do
        lines[i] = frame:CreateTexture(nil, layer)
        lines[i]:SetTexture(WHITE)
    end
    lines.set = function(size, r, g, b, a, pad)
        pad = pad or inset or 0
        lines[1]:ClearAllPoints()
        lines[1]:SetPoint("TOPLEFT", -pad, pad)
        lines[1]:SetPoint("TOPRIGHT", pad, pad)
        lines[1]:SetHeight(size)
        lines[2]:ClearAllPoints()
        lines[2]:SetPoint("BOTTOMLEFT", -pad, -pad)
        lines[2]:SetPoint("BOTTOMRIGHT", pad, -pad)
        lines[2]:SetHeight(size)
        lines[3]:ClearAllPoints()
        lines[3]:SetPoint("TOPLEFT", -pad, pad)
        lines[3]:SetPoint("BOTTOMLEFT", -pad, -pad)
        lines[3]:SetWidth(size)
        lines[4]:ClearAllPoints()
        lines[4]:SetPoint("TOPRIGHT", pad, pad)
        lines[4]:SetPoint("BOTTOMRIGHT", pad, -pad)
        lines[4]:SetWidth(size)
        for i = 1, 4 do
            lines[i]:SetVertexColor(r, g, b, a or 1)
            lines[i]:Show()
        end
    end
    lines.hide = function()
        for i = 1, 4 do
            lines[i]:Hide()
        end
    end
    return lines
end

-- A box's frame in the skin: the default UI's bronze trim (with a dark inner line) or ElvUI's 1 px black border.
local function Frame(box)
    if T.Skin() == "elvui" then
        box.outer.set(1, 0, 0, 0, 1, 1)
        box.inner.hide()
    else
        box.outer.set(2, BRONZE[1], BRONZE[2], BRONZE[3], 1, 2)
        box.inner.set(1, 0, 0, 0, 0.9, 0)
    end
end

-- A font that will not load (a shared one whose add-on is gone) falls back to the skin's.
local function SetFont(fontString, path, size, flags)
    fontString:SetFont(path, size, flags)
    local now = fontString:GetFont()
    if not now or now:lower() ~= path:lower() then
        fontString:SetFont(SkinFont(), size, flags)
        if not fontString:GetFont() then
            fontString:SetFont("Fonts\\FRIZQT__.TTF", size, flags)
        end
    end
end

local function Font(fontString, settings, size)
    local path = T.Resolve("font", settings.font, SkinFont())
    SetFont(fontString, path, tonumber(size or settings.size) or 11, settings.outline and "OUTLINE" or "")
    fontString:SetShadowOffset(settings.outline and 0 or 1, settings.outline and 0 or -1)
end

local function Pool(list, make)
    return function(i)
        if not list[i] then
            list[i] = make()
        end
        return list[i]
    end
end

-- ---- A tracker as a bar -----------------------------------------------------------------------------------------
local function NewBar(id)
    local bar = CreateFrame("Frame", nil, group)
    bar.id = id
    bar.box = CreateFrame("Frame", nil, bar)
    bar.back = bar.box:CreateTexture(nil, "BACKGROUND")
    bar.back:SetAllPoints()
    bar.back:SetTexture(WHITE)
    bar.status = CreateFrame("StatusBar", nil, bar.box)
    bar.status:SetAllPoints()
    bar.box.outer = Lines(bar.box, "BORDER")
    bar.box.inner = Lines(bar.box, "BORDER")
    bar.spark = bar.status:CreateTexture(nil, "OVERLAY")
    bar.spark:SetTexture(SPARK)
    bar.spark:SetBlendMode("ADD")
    bar.overlay = CreateFrame("Frame", nil, bar.box)
    bar.overlay:SetAllPoints()
    bar.overlay:SetFrameLevel(bar.status:GetFrameLevel() + 3)
    bar.breaks, bar.markers = {}, {}
    bar.Break = Pool(bar.breaks, function()
        local line = bar.overlay:CreateTexture(nil, "ARTWORK")
        line:SetTexture(WHITE)
        return line
    end)
    bar.Marker = Pool(bar.markers, function()
        local marker = { line = bar.overlay:CreateTexture(nil, "OVERLAY"),
            gem = bar.overlay:CreateTexture(nil, "OVERLAY"), label = bar.overlay:CreateFontString(nil, "OVERLAY") }
        marker.line:SetTexture(WHITE)
        marker.gem:SetTexture(T.ART .. "TrackerMarker")
        marker.gem:SetWidth(9)
        marker.gem:SetHeight(9)
        return marker
    end)
    bar.texts = {}
    for _, side in ipairs({ "LEFT", "CENTER", "RIGHT" }) do
        local text = bar.overlay:CreateFontString(nil, "OVERLAY")
        text:SetPoint(side, bar.overlay, side, side == "LEFT" and 5 or side == "RIGHT" and -5 or 0, 0)
        text:SetJustifyH(side)
        bar.texts[side] = text
    end
    bar.iconBox = CreateFrame("Frame", nil, bar)
    bar.iconBox.outer = Lines(bar.iconBox, "BORDER")
    bar.iconBox.inner = Lines(bar.iconBox, "BORDER")
    bar.icon = bar.iconBox:CreateTexture(nil, "ARTWORK")
    bar.icon:SetAllPoints()
    bar.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    bar.glow = bar:CreateTexture(nil, "BACKGROUND")
    bar.glow:SetTexture(T.ART .. "TrackerGlow")
    bar.glow:SetBlendMode("ADD")
    bar.glow:SetPoint("TOPLEFT", bar.box, "TOPLEFT", -14, 12)
    bar.glow:SetPoint("BOTTOMRIGHT", bar.box, "BOTTOMRIGHT", 14, -12)
    bar:EnableMouse(false)
    return bar
end

-- The bar's look from its settings (the values are drawn by Paint).
local function Style(bar)
    local s = T.Settings(bar.id)
    local info, rune = T.Info(bar.id)
    local width, height = math.max(40, tonumber(s.width) or 220), math.max(6, tonumber(s.height) or 18)
    local gap = T.Skin() == "elvui" and 2 or 4
    local iconShown = s.icon == "LEFT" or s.icon == "RIGHT"
    bar:SetWidth(width + (iconShown and height + gap or 0))
    bar:SetHeight(height)
    bar.box:ClearAllPoints()
    bar.iconBox:ClearAllPoints()
    if s.icon == "RIGHT" then
        bar.box:SetPoint("TOPLEFT")
        bar.box:SetPoint("BOTTOMLEFT")
        bar.iconBox:SetPoint("TOPRIGHT")
    else
        bar.box:SetPoint("TOPRIGHT")
        bar.box:SetPoint("BOTTOMRIGHT")
        bar.iconBox:SetPoint("TOPLEFT")
    end
    -- The layers in order whatever the bar was parented to (the editor's preview is moved into the editor): the
    -- box, its fill and spark, then the texts and markers above them.
    local level = bar:GetFrameLevel()
    bar.box:SetFrameLevel(level + 1)
    bar.status:SetFrameLevel(level + 2)
    bar.overlay:SetFrameLevel(level + 5)
    bar.iconBox:SetFrameLevel(level + 1)
    bar.box:SetWidth(width)
    bar.iconBox:SetWidth(height)
    bar.iconBox:SetHeight(height)
    Shown(bar.iconBox, iconShown)
    bar.icon:SetTexture(T.Icon(rune))
    Frame(bar.box)
    Frame(bar.iconBox)
    bar.back:SetVertexColor(s.bg[1] or 0, s.bg[2] or 0, s.bg[3] or 0, s.bg[4] or 0.8)
    local texture = T.Resolve("statusbar", s.texture, SkinTexture())
    bar.status:SetStatusBarTexture(texture)
    if not bar.status:GetStatusBarTexture() then
        bar.status:SetStatusBarTexture(SkinTexture())
    end
    local fill = bar.status:GetStatusBarTexture()
    if fill and fill.SetHorizTile then
        fill:SetHorizTile(false)
    end
    bar.spark:SetWidth(math.max(10, height * 0.9))
    bar.spark:SetHeight(height * 2.3)
    for side, text in pairs(bar.texts) do
        Font(text, s)
        text:SetTextColor(1, 1, 1)
    end
    bar.texts.LEFT:SetWidth(width * 0.62)
    bar.name = info.name
    bar.settings = s
    bar.width, bar.height = width, height
    bar.layout = nil                                -- the break lines and markers drawn again
end

-- The break lines and markers along the bar, for its maximum.
local function Layout(bar, most)
    local s = bar.settings
    if bar.layout == most then
        return
    end
    bar.layout = most
    local step = tonumber(s.breaks) or -1
    if step < 0 then
        step = (most > 1 and most <= 12 and T.Info(bar.id).kind ~= "pct" and T.Info(bar.id).kind ~= "time"
            and T.Info(bar.id).kind ~= "ready") and 1 or 0
    end
    local used = 0
    if step > 0 and most > step then
        local at = step
        while at < most - 0.001 and used < 40 do
            used = used + 1
            local line = bar.Break(used)
            line:ClearAllPoints()
            line:SetPoint("TOP", bar.overlay, "TOPLEFT", bar.width * at / most, 0)
            line:SetPoint("BOTTOM", bar.overlay, "BOTTOMLEFT", bar.width * at / most, 0)
            line:SetWidth(1)
            line:SetVertexColor(0, 0, 0, 0.75)
            line:Show()
            at = at + step
        end
    end
    for i = used + 1, #bar.breaks do
        bar.breaks[i]:Hide()
    end
    used = 0
    for _, mark in ipairs(type(s.marks) == "table" and s.marks or {}) do
        local value = tonumber(type(mark) == "table" and mark.value)
        if value and most > 0 and value > 0 and value <= most then
            used = used + 1
            local m = bar.Marker(used)
            local x = math.min(bar.width - 1, bar.width * value / most)
            local c = type(mark.color) == "table" and mark.color or { 1, 0.86, 0.45 }
            m.line:ClearAllPoints()
            m.line:SetPoint("TOP", bar.overlay, "TOPLEFT", x, 0)
            m.line:SetPoint("BOTTOM", bar.overlay, "BOTTOMLEFT", x, 0)
            m.line:SetWidth(2)
            m.line:SetVertexColor(c[1] or 1, c[2] or 1, c[3] or 1, 0.95)
            m.gem:ClearAllPoints()
            m.gem:SetPoint("CENTER", bar.overlay, "TOPLEFT", x, 0)
            m.gem:SetVertexColor(c[1] or 1, c[2] or 1, c[3] or 1)
            Font(m.label, s, math.max(8, (tonumber(s.size) or 11) - 2))
            m.label:ClearAllPoints()
            m.label:SetPoint("BOTTOM", bar.overlay, "TOPLEFT", x, 4)
            m.label:SetText(tostring(mark.label or ""))
            m.label:SetTextColor(c[1] or 1, c[2] or 1, c[3] or 1)
            m.line:Show()
            m.gem:Show()
            m.label:Show()
        end
    end
    for i = used + 1, #bar.markers do
        bar.markers[i].line:Hide()
        bar.markers[i].gem:Hide()
        bar.markers[i].label:Hide()
    end
end

-- The values on a bar: the fill (eased when Smooth fill is on), the spark, the texts, the colour, the glow.
local function Paint(bar, data, shown, elapsed)
    local s = bar.settings
    local most = math.max(0.0001, data.most)
    Layout(bar, data.most)
    bar.status:SetMinMaxValues(0, most)
    local value = math.min(most, math.max(0, shown))
    if s.smooth and bar.drawn and elapsed then
        local step = math.min(1, elapsed * 12)
        bar.drawn = bar.drawn + (value - bar.drawn) * step
        if math.abs(bar.drawn - value) < most * 0.002 then
            bar.drawn = value
        end
    else
        bar.drawn = value
    end
    bar.status:SetValue(bar.drawn)
    local full = value >= most - 0.001
    local recolor = (tonumber(s.recolorAt) or 0) > 0 and value >= tonumber(s.recolorAt)
    local c = recolor and s.recolor or s.color
    bar.status:SetStatusBarColor(c[1] or 1, c[2] or 1, c[3] or 1)
    local fill = bar.drawn / most
    bar.spark:ClearAllPoints()
    bar.spark:SetPoint("CENTER", bar.status, "LEFT", bar.width * fill, 0)
    Shown(bar.spark, s.spark and fill > 0.01 and fill < 0.995)
    local left = data.left > 0 and math.max(0, data.left - (GetTime() - data.at)) or 0
    for side, key in pairs({ LEFT = "left", CENTER = "center", RIGHT = "right" }) do
        bar.texts[side]:SetText(T.Format(s[key], bar.name, value, data.most, left))
    end
    if s.glowFull and full and data.most > 0 then
        bar.glow:SetVertexColor(c[1] or 1, c[2] or 1, c[3] or 1)
        bar.glow:SetAlpha(0.45 + 0.4 * math.sin(GetTime() * 5))
        bar.glow:Show()
    else
        bar.glow:Hide()
    end
end

-- ---- A tracker as a buff icon -------------------------------------------------------------------------------------
local function NewBuff(id)
    local buff = CreateFrame("Frame", nil, buffRow)
    buff.id = id
    buff:SetWidth(30)
    buff:SetHeight(30)
    buff.outer = Lines(buff, "BORDER")
    buff.inner = Lines(buff, "BORDER")
    buff.icon = buff:CreateTexture(nil, "ARTWORK")
    buff.icon:SetAllPoints()
    buff.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    buff.count = buff:CreateFontString(nil, "OVERLAY")
    buff.count:SetPoint("BOTTOMRIGHT", buff, "BOTTOMRIGHT", 2, 1)
    buff.text = buff:CreateFontString(nil, "OVERLAY")
    buff.text:SetPoint("TOP", buff, "BOTTOM", 0, -3)
    buff.glow = buff:CreateTexture(nil, "BACKGROUND")
    buff.glow:SetTexture(T.ART .. "TrackerGlow")
    buff.glow:SetBlendMode("ADD")
    buff.glow:SetPoint("TOPLEFT", -16, 12)
    buff.glow:SetPoint("BOTTOMRIGHT", 16, -12)
    buff:EnableMouse(true)
    buff:SetScript("OnEnter", function(self)
        local data = active[self.id]
        if not data then
            return
        end
        GameTooltip:SetOwner(self, "ANCHOR_BOTTOMLEFT")
        GameTooltip:AddLine(T.Info(self.id).name, 1, 0.82, 0)
        GameTooltip:AddLine(T.RuneName(data.rune), 0.8, 0.8, 0.8)
        GameTooltip:AddLine(T.Number(data.shown or data.value) .. " / " .. T.Number(data.most), 1, 1, 1)
        GameTooltip:Show()
    end)
    buff:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
    return buff
end

local function StyleBuff(buff)
    local s = T.Settings(buff.id)
    local _, rune = T.Info(buff.id)
    buff.settings = s
    buff.icon:SetTexture(T.Icon(rune))
    Frame(buff)
    Font(buff.count, s, 13)
    Font(buff.text, s, 10)
    buff.count:SetTextColor(1, 1, 1)
    buff.text:SetTextColor(1, 0.86, 0.45)
end

local function PaintBuff(buff, data, shown)
    local s = buff.settings
    local left = data.left > 0 and math.max(0, data.left - (GetTime() - data.at)) or 0
    local kind = T.Info(buff.id).kind
    buff.count:SetText((kind == "count" or not kind) and shown > 0 and T.Number(shown) or "")
    buff.text:SetText(T.Format(s.buffText, T.Info(buff.id).name, shown, data.most, left))
    buff.icon:SetDesaturated(shown <= 0)
    buff:SetAlpha(shown > 0 and 1 or 0.45)
    local recolor = (tonumber(s.recolorAt) or 0) > 0 and shown >= tonumber(s.recolorAt)
    local c = recolor and s.recolor or s.color
    if s.glowFull and data.most > 0 and shown >= data.most - 0.001 then
        buff.glow:SetVertexColor(c[1] or 1, c[2] or 1, c[3] or 1)
        buff.glow:SetAlpha(0.45 + 0.4 * math.sin(GetTime() * 5))
        buff.glow:Show()
    else
        buff.glow:Hide()
    end
end

-- ---- Showing them -------------------------------------------------------------------------------------------------
local function InCombat()
    return (InCombatLockdown and InCombatLockdown()) or (UnitAffectingCombat and UnitAffectingCombat("player"))
end

-- The value as shown now: a time counted down since the server sent it.
local function Current(data)
    local kind = T.Info(data.id).kind
    if kind == "time" then
        return math.max(0, data.value - (GetTime() - data.at))
    elseif kind == "ready" then
        return math.min(data.most, data.value + (GetTime() - data.at))
    end
    return data.value
end

local function Wanted(id, value)
    local s = T.Settings(id)
    if not T.DB().locked or (editor and editor:IsShown()) or testing then
        return true
    end
    if s.show == "combat" then
        return InCombat()
    elseif s.show == "active" then
        return value > 0
    end
    return true
end

-- Every tracker placed again: the bars in a column (in the server's order), the buff icons in a row.
function T.Refresh()
    Place(group)
    Place(buffRow)
    local y, x, barWidth = 0, 0, 220
    local db = T.DB()
    for _, id in ipairs(order) do
        local data = active[id]
        local s = T.Settings(id)
        if data then
            local value = Current(data)
            local wanted = Wanted(id, value)
            local bar, buff = bars[id], buffs[id]
            if s.asBuff then
                if bar then
                    bar:Hide()
                end
                buff = buff or NewBuff(id)
                buffs[id] = buff
                StyleBuff(buff)
                buff:ClearAllPoints()
                buff:SetPoint("TOPRIGHT", buffRow, "TOPRIGHT", -x, 0)
                Shown(buff, wanted)
                if wanted then
                    x = x + 36
                end
            else
                if buff then
                    buff:Hide()
                end
                bar = bar or NewBar(id)
                bars[id] = bar
                Style(bar)
                bar:ClearAllPoints()
                bar:SetPoint("TOP", group, "TOP", 0, -y)
                Shown(bar, wanted)
                if wanted then
                    y = y + bar.height + db.spacing + (#(s.marks or {}) > 0 and 12 or 0)
                    barWidth = math.max(barWidth, bar:GetWidth())
                end
            end
        end
    end
    for id, bar in pairs(bars) do
        if not active[id] then
            bar:Hide()
        end
    end
    for id, buff in pairs(buffs) do
        if not active[id] then
            buff:Hide()
        end
    end
    group:SetWidth(barWidth)
    group:SetHeight(math.max(20, y))
    buffRow:SetWidth(math.max(36, x))
    buffRow:SetHeight(46)
    Shown(group.mover, not db.locked)
    Shown(buffRow.mover, not db.locked)
end

-- Each frame: the values eased and counted down, and the show rules (combat, empty) kept.
local ticker = CreateFrame("Frame")
local since = 0
ticker:SetScript("OnUpdate", function(_, elapsed)
    since = since + elapsed
    local relayout = false
    for _, id in ipairs(order) do
        local data = active[id]
        if data then
            if testing then
                data.value = (math.sin(GetTime() * 0.9 + data.key * 1.7) * 0.5 + 0.5) * data.most
                data.at = GetTime()
            end
            local value = Current(data)
            data.shown = value
            local bar, buff = bars[id], buffs[id]
            local wanted = Wanted(id, value) and true or false
            local frame = T.Settings(id).asBuff and buff or bar
            if frame and (frame:IsShown() and true or false) ~= wanted then
                relayout = true
            end
            if bar and bar:IsShown() then
                Paint(bar, data, value, elapsed)
            end
            if buff and buff:IsShown() then
                PaintBuff(buff, data, value)
            end
        end
    end
    if relayout and since > 0.1 then
        since = 0
        T.Refresh()
    end
    if editor and editor.Live and editor:IsShown() then
        editor.Live(elapsed)
    end
end)

-- The server's values: T,<rune>:<key>:<value>:<most>:<sec left>;...
function T.OnMessage(message)
    local list = T.Parse(message)
    local now = GetTime()
    local seen = {}
    wipe(order)
    for _, entry in ipairs(list) do
        local data = active[entry.id] or {}
        data.id, data.rune, data.key = entry.id, entry.rune, entry.key
        data.value, data.most, data.left, data.at = entry.value, entry.most, entry.left, now
        active[entry.id] = data
        order[#order + 1] = entry.id
        seen[entry.id] = true
    end
    for id in pairs(active) do
        if not seen[id] then
            active[id] = nil
        end
    end
    T.Refresh()
    if editor and editor:IsShown() then
        editor.Tabs()
    end
end

-- ---- The editor -----------------------------------------------------------------------------------------------------
-- Laid out like WeakAuras, in a modern dark look (the player's mockup): every tracker in a list on the left (grouped
-- by rune, groups folding, a search on top, each row with its live value), the selected one on the right with a live
-- preview and its options in tabs: Display, Text, Markers, Conditions, Load. Rounded boxes, a purple accent, pill
-- switches and filled sliders, drawn from white shapes (Art/UI*.tga, build_tracker_art.py) tinted here.
local selected                                     -- the tracker being edited
local widgets = {}                                 -- each with .Update() from the selected tracker's settings
local uid = 0
local WIDTH, HEIGHT, LIST = 820, 650, 250          -- the window, and the list's width
local PANE = WIDTH - LIST - 56                     -- the right pane's width (its anchors: LIST + 40 and -16)
local COLUMN = 130                                 -- where a page's controls start, right of their labels
local lastText                                     -- the text box a token goes into
local FONT = "Interface\\AddOns\\Emberforge_Runes\\Fonts\\AlegreyaSans-Medium.ttf"
local BOLD = "Interface\\AddOns\\Emberforge_Runes\\Fonts\\AlegreyaSans-Bold.ttf"

-- The palette: charcoal boxes, grey edges, a purple accent.
local C = {
    window = { 0.075, 0.075, 0.085, 0.97 }, windowEdge = { 0.22, 0.22, 0.25, 1 },
    panel = { 0.1, 0.1, 0.115, 0.95 }, panelEdge = { 0.2, 0.2, 0.23, 1 },
    control = { 0.15, 0.15, 0.17, 1 }, controlEdge = { 0.3, 0.3, 0.34, 1 },
    accent = { 0.52, 0.38, 0.92, 1 }, accentFill = { 0.3, 0.2, 0.58, 1 },
    text = { 0.95, 0.95, 0.97 }, muted = { 0.62, 0.62, 0.68 }, line = { 0.24, 0.24, 0.28, 1 },
    track = { 0.3, 0.3, 0.34, 1 },
}

local function S()
    return selected and T.Settings(selected)
end

local function UpdateAll()
    for _, widget in ipairs(widgets) do
        widget.Update()
    end
end

local function Changed()
    T.Refresh()
    for _, bar in pairs(bars) do
        bar.layout = nil
    end
    if editor and editor.Restyle then
        editor.Restyle()
    end
end

local function Name()
    uid = uid + 1
    return "EmberforgeTrackerWidget" .. uid
end

-- The settings a widget works on: the selected tracker's, or (global) the whole group's.
local function Target(global)
    if global then
        return T.DB()
    end
    return S()
end

local function Tint(region, color)
    region:SetVertexColor(color[1], color[2], color[3], color[4] or 1)
end

-- Words in the editor's font (Alegreya Sans), at a size, bold or not, in a colour.
local function Text(parent, size, bold, color, layer)
    local text = parent:CreateFontString(nil, layer or "OVERLAY")
    SetFont(text, bold and BOLD or FONT, size or 13, "")
    local c = color or C.text
    text:SetTextColor(c[1], c[2], c[3])
    text:SetJustifyH("LEFT")
    return text
end

local function Label(parent, words, x, y, size, bold, color)
    local text = Text(parent, size or 13, bold, color)
    text:SetPoint("TOPLEFT", x, y)
    text:SetText(words)
    return text
end

-- A rounded box in nine pieces (8 px corners) of a white shape; returns its tint.
local K = 0.25
local function Box(frame, layer, file)
    local parts = {}
    local function piece(l, r, t, b)
        local texture = frame:CreateTexture(nil, layer)
        texture:SetTexture(T.ART .. file)
        texture:SetTexCoord(l, r, t, b)
        parts[#parts + 1] = texture
        return texture
    end
    local corners = {}
    for i, spec in ipairs({ { "TOPLEFT", 0, K, 0, K }, { "TOPRIGHT", 1 - K, 1, 0, K },
        { "BOTTOMLEFT", 0, K, 1 - K, 1 }, { "BOTTOMRIGHT", 1 - K, 1, 1 - K, 1 } }) do
        local corner = piece(spec[2], spec[3], spec[4], spec[5])
        corner:SetWidth(8)
        corner:SetHeight(8)
        corner:SetPoint(spec[1])
        corners[i] = corner
    end
    local tl, tr, bl, br = corners[1], corners[2], corners[3], corners[4]
    local top = piece(K, 1 - K, 0, K)
    top:SetPoint("TOPLEFT", tl, "TOPRIGHT")
    top:SetPoint("BOTTOMRIGHT", tr, "BOTTOMLEFT")
    local bottom = piece(K, 1 - K, 1 - K, 1)
    bottom:SetPoint("TOPLEFT", bl, "TOPRIGHT")
    bottom:SetPoint("BOTTOMRIGHT", br, "BOTTOMLEFT")
    local left = piece(0, K, K, 1 - K)
    left:SetPoint("TOPLEFT", tl, "BOTTOMLEFT")
    left:SetPoint("BOTTOMRIGHT", bl, "TOPRIGHT")
    local right = piece(1 - K, 1, K, 1 - K)
    right:SetPoint("TOPLEFT", tr, "BOTTOMLEFT")
    right:SetPoint("BOTTOMRIGHT", br, "TOPRIGHT")
    local middle = piece(K, 1 - K, K, 1 - K)
    middle:SetPoint("TOPLEFT", tl, "BOTTOMRIGHT")
    middle:SetPoint("BOTTOMRIGHT", br, "TOPLEFT")
    return function(color, alpha)
        for _, part in ipairs(parts) do
            part:SetVertexColor(color[1], color[2], color[3], alpha or color[4] or 1)
        end
    end
end

-- A frame dressed as a rounded box: .Fill(colour) and .Edge(colour) change it.
local function Dress(frame, fill, edge)
    frame.Fill = Box(frame, "BACKGROUND", "UIFill")
    frame.Edge = Box(frame, "BORDER", "UIEdge")
    frame.Fill(fill)
    frame.Edge(edge)
    return frame
end

local function Panel(parent)
    return Dress(CreateFrame("Frame", nil, parent), C.panel, C.panelEdge)
end

local function Rule(parent, y, x, right)
    local line = parent:CreateTexture(nil, "ARTWORK")
    line:SetTexture(WHITE)
    Tint(line, C.line)
    line:SetHeight(1)
    line:SetPoint("TOPLEFT", x or 0, y)
    line:SetPoint("TOPRIGHT", right or 0, y)
    return line
end

local function Tip(frame, words)
    frame:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:AddLine(words, 1, 1, 1, true)
        GameTooltip:Show()
    end)
    frame:SetScript("OnLeave", function()
        GameTooltip:Hide()
    end)
end

-- A button: a rounded box, lighter under the mouse; lit, the accent's.
local function Button(parent, words, width, height)
    local button = CreateFrame("Button", Name(), parent)
    button:SetWidth(width or 90)
    button:SetHeight(height or 24)
    Dress(button, C.control, C.controlEdge)
    Box(button, "HIGHLIGHT", "UIFill")({ 1, 1, 1 }, 0.07)
    button.label = Text(button, 13)
    button.label:SetPoint("LEFT", 8, 0)
    button.label:SetPoint("RIGHT", -8, 0)
    button.label:SetJustifyH("CENTER")
    button:SetFontString(button.label)
    button:SetText(words or "")
    button.Lit = function(on)
        button.Fill(on and C.accentFill or C.control)
        button.Edge(on and C.accent or C.controlEdge)
        local c = on and C.text or { 0.85, 0.85, 0.9 }
        button.label:SetTextColor(c[1], c[2], c[3])
    end
    button.Lit(false)
    return button
end

-- A text box: a dark rounded box, the words inset.
local function Input(parent, width, height)
    local box = CreateFrame("EditBox", Name(), parent)
    box:SetWidth(width)
    box:SetHeight(height or 24)
    Dress(box, { 0.06, 0.06, 0.07, 1 }, C.controlEdge)
    box:SetFont(FONT, 13, "")
    box:SetTextColor(C.text[1], C.text[2], C.text[3])
    box:SetTextInsets(8, 8, 0, 0)
    box:SetAutoFocus(false)
    box:SetMaxLetters(80)
    box:SetScript("OnEditFocusGained", function(self)
        self.Edge(C.accent)
    end)
    box:SetScript("OnEditFocusLost", function(self)
        self.Edge(C.controlEdge)
    end)
    return box
end

-- A check box (a square, the accent's tick when on) or a switch (a pill whose knob slides; the accent when on).
local function Toggle(parent, words, switch)
    local toggle = CreateFrame("Button", Name(), parent)
    toggle:SetHeight(20)
    local mark
    if switch then
        local track = toggle:CreateTexture(nil, "ARTWORK")
        track:SetTexture(T.ART .. "UIPill")
        track:SetWidth(36)
        track:SetHeight(20)
        track:SetPoint("LEFT")
        local knob = toggle:CreateTexture(nil, "OVERLAY")
        knob:SetTexture(T.ART .. "UIDot")
        knob:SetWidth(16)
        knob:SetHeight(16)
        mark = { Show = function()
            Tint(track, C.accent)
            knob:ClearAllPoints()
            knob:SetPoint("RIGHT", track, "RIGHT", -2, 0)
        end, Hide = function()
            Tint(track, C.track)
            knob:ClearAllPoints()
            knob:SetPoint("LEFT", track, "LEFT", 2, 0)
        end }
    else
        local square = CreateFrame("Frame", nil, toggle)
        square:SetWidth(18)
        square:SetHeight(18)
        square:SetPoint("LEFT")
        Dress(square, { 0.06, 0.06, 0.07, 1 }, C.controlEdge)
        local tick = square:CreateTexture(nil, "OVERLAY")
        tick:SetTexture(T.ART .. "UICheck")
        tick:SetAllPoints()
        Tint(tick, C.accent)
        mark = { Show = function()
            tick:Show()
            square.Edge(C.accent)
        end, Hide = function()
            tick:Hide()
            square.Edge(C.controlEdge)
        end }
    end
    local label = Text(toggle, 14)
    label:SetPoint("LEFT", switch and 46 or 26, 0)
    label:SetText(words)
    toggle:SetWidth((switch and 50 or 30) + label:GetStringWidth())
    toggle.checked = false
    toggle.On = function(on)
        toggle.checked = on and true or false
        Shown(mark, toggle.checked)
    end
    toggle.On(false)
    return toggle
end

local function Check(parent, words, x, y, get, set, tip, global, switch)
    local box = Toggle(parent, words, switch)
    box:SetPoint("TOPLEFT", x, y)
    box:SetScript("OnClick", function(self)
        local target = Target(global)
        if target then
            set(target, not self.checked)
            Changed()
            UpdateAll()
        end
    end)
    if tip then
        Tip(box, tip)
    end
    box.Update = function()
        local target = Target(global)
        box.On(target and get(target))
    end
    widgets[#widgets + 1] = box
    return box
end

-- A slider: a thin track filled with the accent up to its round knob, and its value in a box beside it (typed in,
-- Enter takes it). opts: width, box (its value box's width), gap, global, range(), tip.
local function Slider(parent, x, y, low, high, step, get, set, opts)
    opts = opts or {}
    local width = opts.width or 150
    local slider = CreateFrame("Slider", Name(), parent)
    slider:SetOrientation("HORIZONTAL")
    slider:SetWidth(width)
    slider:SetHeight(18)
    slider:SetPoint("TOPLEFT", x, y - 3)
    slider:EnableMouse(true)
    slider:SetThumbTexture(T.ART .. "UIDot")
    local thumb = slider:GetThumbTexture()
    thumb:SetWidth(16)
    thumb:SetHeight(16)
    local track = slider:CreateTexture(nil, "BACKGROUND")
    track:SetTexture(T.ART .. "UIPill")
    Tint(track, C.track)
    track:SetHeight(5)
    track:SetPoint("LEFT", 0, 0)
    track:SetPoint("RIGHT", 0, 0)
    local fill = slider:CreateTexture(nil, "ARTWORK")
    fill:SetTexture(T.ART .. "UIPill")
    Tint(fill, C.accent)
    fill:SetHeight(5)
    fill:SetPoint("LEFT", track, "LEFT")
    fill:SetPoint("RIGHT", thumb, "CENTER")
    slider.lo, slider.hi = low, high
    slider:SetMinMaxValues(low, high)
    slider:SetValueStep(step)
    local box = Input(parent, opts.box or 52, 24)
    box:SetPoint("LEFT", slider, "RIGHT", opts.gap or 14, 0)
    box:SetMaxLetters(6)
    box:SetJustifyH("CENTER")
    slider:SetScript("OnValueChanged", function(self, value)
        value = math.floor(value / step + 0.5) * step
        if not box:HasFocus() then
            box:SetText(T.Number(value))
        end
        local target = Target(opts.global)
        if target and not self.updating then
            set(target, value)
            Changed()
        end
    end)
    box:SetScript("OnEnterPressed", function(self)
        local value = tonumber(self:GetText())
        self:ClearFocus()
        if value then
            slider:SetValue(math.max(slider.lo, math.min(slider.hi, value)))
        end
        slider.Update()
    end)
    box:SetScript("OnEscapePressed", function(self)
        self:ClearFocus()
        slider.Update()
    end)
    if opts.tip then
        Tip(slider, opts.tip)
    end
    slider.Update = function()
        local target = Target(opts.global)
        if not target then
            return
        end
        slider.updating = true                      -- a new range or value is not the player's change
        if opts.range then
            slider.lo, slider.hi = opts.range()
            slider:SetMinMaxValues(slider.lo, slider.hi)
        end
        local value = tonumber(get(target)) or slider.lo
        slider:SetValue(value)
        slider.updating = false
        box:SetText(T.Number(value))
    end
    widgets[#widgets + 1] = slider
    return slider
end

-- A colour: the game's colour picker, with the old colour back on Cancel.
local function OpenColor(color, hasAlpha, done)
    local r, g, b, a = color[1] or 1, color[2] or 1, color[3] or 1, color[4] or 1
    ColorPickerFrame:Hide()
    ColorPickerFrame.hasOpacity = hasAlpha
    ColorPickerFrame.opacity = 1 - a
    ColorPickerFrame.previousValues = { r, g, b, a }
    local function apply()
        local nr, ng, nb = ColorPickerFrame:GetColorRGB()
        color[1], color[2], color[3] = nr, ng, nb
        if hasAlpha then
            color[4] = 1 - OpacitySliderFrame:GetValue()
        end
        done()
    end
    ColorPickerFrame.func = apply
    ColorPickerFrame.opacityFunc = apply
    ColorPickerFrame.cancelFunc = function(previous)
        color[1], color[2], color[3], color[4] = previous[1], previous[2], previous[3], previous[4]
        done()
    end
    ColorPickerFrame:SetColorRGB(r, g, b)
    ShowUIPanel(ColorPickerFrame)
end

-- A colour swatch: a rounded square of the colour, its name beside it.
local function Swatch(parent, words, x, y, get, hasAlpha)
    local swatch = CreateFrame("Button", nil, parent)
    swatch:SetWidth(26)
    swatch:SetHeight(26)
    swatch:SetPoint("TOPLEFT", x, y)
    Dress(swatch, { 1, 1, 1, 1 }, { 0.85, 0.85, 0.9, 1 })
    Box(swatch, "HIGHLIGHT", "UIFill")({ 1, 1, 1 }, 0.15)
    if words then
        local label = Text(swatch, 14)
        label:SetPoint("LEFT", swatch, "RIGHT", 10, 0)
        label:SetText(words)
    end
    swatch.Update = function()
        local c = S() and get(S())
        Shown(swatch, c ~= nil)
        if c then
            swatch.Fill({ c[1] or 1, c[2] or 1, c[3] or 1, c[4] or 1 })
        end
    end
    swatch:SetScript("OnClick", function()
        local c = S() and get(S())
        if c then
            OpenColor(c, hasAlpha, function()
                swatch.Update()
                Changed()
            end)
        end
    end)
    Tip(swatch, "Click to pick a colour" .. (hasAlpha and " (with its opacity)." or "."))
    widgets[#widgets + 1] = swatch
    return swatch
end

-- A text box of the selected tracker's; with tokens, the one a token button adds to once clicked into.
local function Edit(parent, x, y, width, get, set, numeric, tokens)
    local box = Input(parent, width)
    box:SetPoint("TOPLEFT", x, y)
    local function commit(self)
        if S() then
            local words = self:GetText()
            set(S(), numeric and (tonumber(words) or 0) or words)
            Changed()
        end
    end
    box.Commit = commit
    box:SetScript("OnEnterPressed", function(self)
        commit(self)
        self:ClearFocus()
    end)
    box:SetScript("OnEditFocusLost", function(self)
        self.Edge(C.controlEdge)
        commit(self)
    end)
    box:SetScript("OnEditFocusGained", function(self)
        self.Edge(C.accent)
        if tokens then
            lastText = self
        end
    end)
    box:SetScript("OnEscapePressed", function(self)
        self:ClearFocus()
    end)
    box.Update = function()
        if S() and not box:HasFocus() then
            box:SetText(tostring(get(S()) or ""))
        end
    end
    widgets[#widgets + 1] = box
    return box
end

-- Buttons joined in a row, the chosen one lit (Bar / Buff icon, Left / Right / None...).
local function Choice(parent, x, y, options, get, set, width)
    local buttons = {}
    for i, option in ipairs(options) do
        local button = Button(parent, option[2], width or 80, 26)
        button:SetPoint("TOPLEFT", x + (i - 1) * ((width or 80) - 1), y)
        button:SetScript("OnClick", function()
            if option.global then
                set(nil, option[1])
            elseif S() then
                set(S(), option[1])
            end
            Changed()
            UpdateAll()
        end)
        buttons[i] = button
    end
    local holder = { Update = function()
        local value = get(S())
        for i, option in ipairs(options) do
            buttons[i].Lit(option[1] == value)
        end
    end }
    widgets[#widgets + 1] = holder
    return holder
end

-- The texture and font picker: every choice, ours first, then other add-ons' (LibSharedMedia), each drawn in its
-- own texture or font.
local picker
local function Picker(anchor, kind, get, set)
    if not picker then
        picker = CreateFrame("Frame", "EmberforgeTrackerPicker", UIParent)
        picker:SetWidth(280)
        picker:SetHeight(304)
        picker:SetFrameStrata("FULLSCREEN_DIALOG")
        Dress(picker, C.window, C.windowEdge)
        picker:EnableMouse(true)
        picker.scroll = CreateFrame("ScrollFrame", "EmberforgeTrackerPickerScroll", picker, "FauxScrollFrameTemplate")
        picker.scroll:SetPoint("TOPLEFT", 6, -8)
        picker.scroll:SetPoint("BOTTOMRIGHT", -28, 8)
        picker.rows = {}
        for i = 1, 12 do
            local row = CreateFrame("Button", nil, picker)
            row:SetHeight(23)
            row:SetPoint("TOPLEFT", 8, -8 - (i - 1) * 24)
            row:SetPoint("RIGHT", picker, "RIGHT", -30, 0)
            row.tex = row:CreateTexture(nil, "BACKGROUND")
            row.tex:SetAllPoints()
            row.text = row:CreateFontString(nil, "OVERLAY")
            row.text:SetPoint("LEFT", 6, 0)
            row.text:SetPoint("RIGHT", -4, 0)
            row.text:SetJustifyH("LEFT")
            local hover = row:CreateTexture(nil, "HIGHLIGHT")
            hover:SetAllPoints()
            hover:SetTexture(WHITE)
            hover:SetVertexColor(1, 1, 1, 0.1)
            row:SetScript("OnClick", function(self)
                if not S() then
                    return
                end
                picker.set(S(), self.name)
                picker:Hide()
                Changed()
                UpdateAll()
            end)
            picker.rows[i] = row
        end
        picker.Draw = function()
            local list = picker.list
            FauxScrollFrame_Update(picker.scroll, #list, 12, 24)
            local offset = FauxScrollFrame_GetOffset(picker.scroll)
            for i, row in ipairs(picker.rows) do
                local entry = list[i + offset]
                Shown(row, entry ~= nil)
                if entry then
                    row.name = entry[1]
                    local label = entry[1] .. (entry[3] and "  |cff8a8a8a(shared)|r" or "")
                    if entry[1] == "" then
                        label = "Skin default"
                    end
                    if picker.kind == "statusbar" then
                        row.tex:SetTexture(entry[2] ~= "" and entry[2] or SkinTexture())
                        local c = S() and S().color or { 0.5, 0.5, 0.5 }
                        row.tex:SetVertexColor(c[1], c[2], c[3], 0.9)
                        SetFont(row.text, FONT, 13, "OUTLINE")
                    else
                        row.tex:SetTexture(0.12, 0.12, 0.14, 0.9)
                        SetFont(row.text, entry[2] ~= "" and entry[2] or SkinFont(), 13, "")
                    end
                    local current = S() and picker.get(S()) == entry[1]
                    row.text:SetText((current and "|cffb08cff> |r" or "") .. label)
                end
            end
        end
        picker.scroll:SetScript("OnVerticalScroll", function(self, offset)
            FauxScrollFrame_OnVerticalScroll(self, offset, 24, picker.Draw)
        end)
        tinsert(UISpecialFrames, "EmberforgeTrackerPicker")
    end
    picker.kind, picker.get, picker.set = kind, get, set
    picker.list = { { "", "" } }
    for _, entry in ipairs(T.Media(kind)) do
        picker.list[#picker.list + 1] = entry
    end
    picker:ClearAllPoints()
    picker:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -2)
    picker:Show()
    picker.Draw()
end

-- A dropdown: the choice's name on the left, a chevron on the right; the picker opens under it.
local function PickButton(parent, x, y, kind, get, set, width)
    local button = Button(parent, "", width or 280, 28)
    button:SetPoint("TOPLEFT", x, y)
    button.label:ClearAllPoints()
    button.label:SetPoint("LEFT", 12, 0)
    button.label:SetPoint("RIGHT", -30, 0)
    button.label:SetJustifyH("LEFT")
    local chevron = button:CreateTexture(nil, "OVERLAY")
    chevron:SetTexture(T.ART .. "UIChevron")
    chevron:SetWidth(16)
    chevron:SetHeight(16)
    chevron:SetPoint("RIGHT", -10, 0)
    Tint(chevron, C.text)
    button:SetScript("OnClick", function(self)
        if picker and picker:IsShown() then
            picker:Hide()
        else
            Picker(self, kind, get, set)
        end
    end)
    button.Update = function()
        local name = S() and get(S()) or ""
        button:SetText(name == "" and "Skin default" or name)
    end
    widgets[#widgets + 1] = button
    return button
end

-- A share string: shown to copy, or pasted in to take.
local share
local function Share(mode)
    if not share then
        share = CreateFrame("Frame", "EmberforgeTrackerShare", UIParent)
        share:SetWidth(440)
        share:SetHeight(160)
        share:SetPoint("CENTER", 0, 120)
        share:SetFrameStrata("FULLSCREEN_DIALOG")
        Dress(share, C.window, C.windowEdge)
        share:EnableMouse(true)
        share.title = Label(share, "", 16, -14, 17, true)
        share.box = Input(share, 408, 28)
        share.box:SetPoint("TOPLEFT", 16, -44)
        share.box:SetAutoFocus(true)
        share.box:SetMaxLetters(4000)
        share.box:SetScript("OnEscapePressed", function()
            share:Hide()
        end)
        share.note = Label(share, "", 16, -82, 13, false, C.muted)
        share.note:SetWidth(408)
        share.ok = Button(share, "Import", 100, 26)
        share.ok:SetPoint("BOTTOMRIGHT", -16, 14)
        share.ok.Lit(true)
        share.close = Button(share, "Close", 100, 26)
        share.close:SetPoint("RIGHT", share.ok, "LEFT", -8, 0)
        share.close:SetScript("OnClick", function()
            share:Hide()
        end)
        tinsert(UISpecialFrames, "EmberforgeTrackerShare")
    end
    if not selected then
        return
    end
    share.mode = mode
    if mode == "export" then
        share.title:SetText("Share " .. T.Info(selected).name)
        share.box:SetText(T.Export(S()))
        share.box:HighlightText()
        share.note:SetText("Copy it (Ctrl+C) and send it to a friend; Import on their side takes it.")
        share.ok:Hide()
    else
        share.title:SetText("Import into " .. T.Info(selected).name)
        share.box:SetText("")
        share.note:SetText("Paste a tracker's share string (it starts with EFT1:) and press Import.")
        share.ok:Show()
        share.ok:SetScript("OnClick", function()
            local settings = T.Import(share.box:GetText(), selected)
            if not settings then
                share.note:SetText("|cffff5040That is not a tracker's share string.|r")
                return
            end
            T.DB().trackers[selected] = settings
            share:Hide()
            Changed()
            editor.Select(selected)
        end)
    end
    share:Show()
end

-- What a tracker counts, in words, for the header.
local function Kind(id)
    local data = active[id]
    local most = data and T.Number(data.most) or "?"
    local kind = T.Info(id).kind
    if kind == "pct" then
        return "a percentage"
    elseif kind == "time" then
        return "a window of " .. most .. " sec that runs down"
    elseif kind == "ready" then
        return "back in " .. most .. " sec, then ready"
    end
    return "counts up to " .. most
end

-- The highest value a tracker reaches (for the sliders that pick a value on it).
local function Most()
    local data = selected and active[selected]
    return math.max(20, math.ceil(data and data.most or 0))
end

-- A page's row label ("Texture:"), in the label column.
local function RowLabel(p, words, y)
    local label = Label(p, words, 0, y - 6, 14, true)
    return label
end

-- ---- The editor's pages -------------------------------------------------------------------------------------------
local function DisplayPage(p)
    local y = 0
    RowLabel(p, "Show as:", y)
    Choice(p, COLUMN, y, { { false, "Bar" }, { true, "Buff icon" } },
        function(s) return s and s.asBuff and true or false end, function(s, v) s.asBuff = v end, 130)
    y = y - 40
    Rule(p, y + 8)
    RowLabel(p, "Texture:", y)
    PickButton(p, COLUMN, y + 1, "statusbar", function(s) return s.texture end, function(s, v) s.texture = v end, 220)
    p.shared = Label(p, "", COLUMN + 232, y - 7, 13, false, C.muted)
    y = y - 42
    RowLabel(p, "Colours:", y)
    Swatch(p, "Fill", COLUMN, y + 1, function(s) return s.color end)
    Swatch(p, "Background", COLUMN + 130, y + 1, function(s) return s.bg end, true)
    y = y - 44
    RowLabel(p, "Width:", y)
    Slider(p, COLUMN - 40, y, 60, 500, 2, function(s) return s.width end, function(s, v) s.width = v end,
        { width = 110, box = 46, gap = 10 })
    Label(p, "Height:", 270, y - 6, 14, true)
    Slider(p, 326, y, 6, 60, 1, function(s) return s.height end, function(s, v) s.height = v end,
        { width = 80, box = 46, gap = 10 })
    y = y - 44
    RowLabel(p, "Rune icon:", y)
    Choice(p, COLUMN, y, { { "LEFT", "Left" }, { "RIGHT", "Right" }, { "OFF", "None" } },
        function(s) return s and s.icon end, function(s, v) s.icon = v end, 90)
    y = y - 44
    Check(p, "Spark", 0, y, function(s) return s.spark end, function(s, v) s.spark = v end,
        "A bright spark rides the edge of the fill.", false, true)
    Check(p, "Smooth fill", 150, y, function(s) return s.smooth end, function(s, v) s.smooth = v end,
        "The fill glides to a new value instead of jumping.", false, true)
end

local function TextPage(p)
    local y = 0
    Label(p, "Click a token to add it to the text box you clicked last.", 0, y, 13, false, C.muted)
    y = y - 22
    local boxes = {}
    for i, token in ipairs(T.TOKENS) do
        local button = Button(p, token, 64, 22)
        button:SetPoint("TOPLEFT", (i - 1) * 67, y)
        button:SetScript("OnClick", function()
            local box = lastText or boxes.center
            if box and S() then
                box:SetText((box:GetText() or "") .. token)
                box.Commit(box)
            end
        end)
    end
    y = y - 36
    for _, part in ipairs({ { "Left:", "left" }, { "Center:", "center" }, { "Right:", "right" } }) do
        RowLabel(p, part[1], y)
        boxes[part[2]] = Edit(p, COLUMN, y, 330, function(s) return s[part[2]] end,
            function(s, v) s[part[2]] = v end, false, true)
        y = y - 32
    end
    RowLabel(p, "Under the icon:", y)
    Edit(p, COLUMN, y, 330, function(s) return s.buffText end, function(s, v) s.buffText = v end, false, true)
    y = y - 40
    Rule(p, y + 10)
    RowLabel(p, "Font:", y)
    PickButton(p, COLUMN, y + 1, "font", function(s) return s.font end, function(s, v) s.font = v end, 210)
    Check(p, "Outline", COLUMN + 226, y - 3, function(s) return s.outline end, function(s, v) s.outline = v end,
        nil, false, true)
    y = y - 42
    RowLabel(p, "Size:", y)
    Slider(p, COLUMN, y, 7, 24, 1, function(s) return s.size end, function(s, v) s.size = v end, { width = 150 })
end

local function MarkersPage(p)
    local y = 0
    RowLabel(p, "Break lines:", y)
    Slider(p, COLUMN, y, -1, 20, 1, function(s) return s.breaks end, function(s, v) s.breaks = v end,
        { width = 150, range = function() return -1, Most() end,
            tip = "A thin line across the bar at every step. -1: one per step when it counts to 12 or less." })
    Label(p, "-1 auto, 0 none", COLUMN + 226, y - 7, 13, false, C.muted)
    y = y - 42
    Rule(p, y + 10)
    Label(p, "At", 0, y - 2, 13, true, C.muted)
    Label(p, "Label", 70, y - 2, 13, true, C.muted)
    Label(p, "Colour", 290, y - 2, 13, true, C.muted)
    y = y - 22
    p.rows = {}
    for i = 1, 5 do
        local row = {}
        row.value = Edit(p, 0, y, 56, function(s) local m = s.marks[i] return m and m.value or "" end,
            function(s, v)
                if s.marks[i] then
                    s.marks[i].value = v
                end
            end, true)
        row.label = Edit(p, 70, y, 206, function(s) local m = s.marks[i] return m and m.label or "" end,
            function(s, v)
                if s.marks[i] then
                    s.marks[i].label = v
                end
            end)
        row.color = Swatch(p, nil, 292, y - 1, function(s) return s.marks[i] and s.marks[i].color end)
        row.remove = Button(p, "Delete", 80, 24)
        row.remove:SetPoint("TOPLEFT", 332, y)
        row.remove:SetScript("OnClick", function()
            if S() and S().marks[i] then
                table.remove(S().marks, i)
                Changed()
                UpdateAll()
            end
        end)
        widgets[#widgets + 1] = { Update = function()
            local shown = S() and S().marks[i] ~= nil
            for _, part in pairs(row) do
                Shown(part, shown)
            end
        end }
        p.rows[i] = row
        y = y - 30
    end
    local top = y + 5 * 30                          -- the first marker's row
    local add = Button(p, "+  Add marker", 140, 26)
    add.Lit(true)
    widgets[#widgets + 1] = { Update = function()
        local count = S() and #S().marks or 0
        add:ClearAllPoints()
        add:SetPoint("TOPLEFT", 0, top - count * 30 - 4)
        Shown(add, count < 5)
    end }
    add:SetScript("OnClick", function()
        local s = S()
        if s and #s.marks < 5 then
            local most = active[selected] and active[selected].most or 5
            s.marks[#s.marks + 1] = { value = math.max(1, math.floor(most / 2)), label = "", color = { 1, 0.86, 0.45 } }
            Changed()
            UpdateAll()
        end
    end)
    Tip(add, "A gem and a line on the bar at a value, with a label above it. Up to five.")
end

local function ConditionsPage(p)
    local y = 0
    Label(p, "Conditions change the look while the tracker runs.", 0, y, 13, false, C.muted)
    y = y - 24
    local card = Panel(p)
    card:SetPoint("TOPLEFT", 0, y)
    card:SetPoint("TOPRIGHT", 0, y)
    card:SetHeight(92)
    Label(card, "1.  When the value is at least", 14, -12, 14, true)
    Slider(card, 16, -38, 0, 20, 1, function(s) return s.recolorAt end, function(s, v) s.recolorAt = v end,
        { width = 150, range = function() return 0, Most() end, tip = "0 turns this condition off." })
    Label(card, "then colour it", 250, -44, 14)
    Swatch(card, nil, 346, -37, function(s) return s.recolor end)
    Label(card, "0 turns it off", 16, -68, 12, false, C.muted)
    y = y - 102
    card = Panel(p)
    card:SetPoint("TOPLEFT", 0, y)
    card:SetPoint("TOPRIGHT", 0, y)
    card:SetHeight(48)
    Label(card, "2.", 14, -15, 14, true)
    Check(card, "When it is full, glow", 36, -14, function(s) return s.glowFull end,
        function(s, v) s.glowFull = v end, "A pulsing glow around the bar or the icon while it is full.", false, true)
end

local function LoadPage(p)
    local y = 0
    Label(p, "When to show it", 0, y, 15, true)
    y = y - 30
    for _, option in ipairs({ { "always", "Always" },
        { "combat", "Only in combat" }, { "active", "Only when it is not empty" } }) do
        Check(p, option[2], 0, y, function(s) return s.show == option[1] end,
            function(s) s.show = option[1] end)
        y = y - 32
    end
    local note = Label(p, "While this window is open, or the frames are unlocked, every tracker shows so you "
        .. "can style and place it.", 0, y - 8, 13, false, C.muted)
    note:SetWidth(PANE - 40)
end

local PAGES = { { "Display", DisplayPage }, { "Text", TextPage }, { "Markers", MarkersPage },
    { "Conditions", ConditionsPage }, { "Load", LoadPage } }

local function BuildEditor()
    editor = CreateFrame("Frame", "EmberforgeTrackerEditor", UIParent)
    editor:SetWidth(WIDTH)
    editor:SetHeight(HEIGHT)
    editor:SetPoint("CENTER", 0, 40)
    editor:SetFrameStrata("DIALOG")
    editor:SetToplevel(true)
    editor:SetMovable(true)
    editor:SetClampedToScreen(true)
    editor:EnableMouse(true)
    editor:RegisterForDrag("LeftButton")
    editor:SetScript("OnDragStart", editor.StartMoving)
    editor:SetScript("OnDragStop", editor.StopMovingOrSizing)
    Dress(editor, C.window, C.windowEdge)
    tinsert(UISpecialFrames, "EmberforgeTrackerEditor")

    -- The title.
    local title = Label(editor, "Rune Trackers", 20, -14, 22, true)
    local hint = Text(editor, 14, false, C.muted)
    hint:SetPoint("BOTTOMLEFT", title, "BOTTOMRIGHT", 14, 2)
    hint:SetText("/ runebars  -  drag here to move")
    local close = CreateFrame("Button", nil, editor)
    close:SetWidth(24)
    close:SetHeight(24)
    close:SetPoint("TOPRIGHT", -14, -14)
    local cross = close:CreateTexture(nil, "ARTWORK")
    cross:SetTexture(T.ART .. "UIClose")
    cross:SetAllPoints()
    Tint(cross, C.text)
    Box(close, "HIGHLIGHT", "UIFill")({ 1, 1, 1 }, 0.1)
    close:SetScript("OnClick", function()
        editor:Hide()
    end)
    Rule(editor, -50, 1, -1)

    -- The toolbar: the whole group's skin, unlock, test, scale and spacing.
    Label(editor, "Skin:", 20, -70, 14, true)
    Choice(editor, 62, -62, { { "auto", "Auto", global = true }, { "default", "Default UI", global = true },
        { "elvui", "ElvUI", global = true } },
        function() return T.DB().skin end, function(_, value) T.DB().skin = value end, 84)
    local function Divider(x)
        local line = editor:CreateTexture(nil, "ARTWORK")
        line:SetTexture(WHITE)
        Tint(line, C.line)
        line:SetWidth(1)
        line:SetHeight(30)
        line:SetPoint("TOPLEFT", x, -60)
    end
    Divider(326)
    Check(editor, "Unlock", 342, -65, function(db) return not db.locked end,
        function(db, v) db.locked = not v end, "Drag the bars and the buff icons where you want them.", true)
    local test = Toggle(editor, "Test values")
    test:SetPoint("TOPLEFT", 434, -65)
    test:SetScript("OnClick", function(self)
        testing = not self.checked
        self.On(testing)
        if not testing then
            T.SendState()
        end
        T.Refresh()
    end)
    Tip(test, "Fill and drain every tracker, to see how it looks as it moves.")
    widgets[#widgets + 1] = { Update = function()
        test.On(testing)
    end }
    Divider(560)
    Label(editor, "Scale", 574, -56, 13, true)
    Slider(editor, 574, -70, 0.5, 2, 0.05, function(db) return db.scale end,
        function(db, v) db.scale = v end, { width = 64, box = 44, gap = 8, global = true })
    Label(editor, "Spacing", 702, -56, 13, true)
    Slider(editor, 702, -70, 0, 20, 1, function(db) return db.spacing end,
        function(db, v) db.spacing = v end,
        { width = 50, box = 44, gap = 8, global = true, tip = "The gap between the bars." })
    Rule(editor, -100, 1, -1)

    -- The list: a search, a heading per rune (click to fold it), a row per tracker with its look and live value.
    local list = CreateFrame("Frame", nil, editor)
    list:SetPoint("TOPLEFT", 14, -112)
    list:SetPoint("BOTTOMLEFT", 14, 60)
    list:SetWidth(LIST)
    local split = editor:CreateTexture(nil, "ARTWORK")
    split:SetTexture(WHITE)
    Tint(split, C.line)
    split:SetWidth(1)
    split:SetPoint("TOPLEFT", LIST + 24, -100)
    split:SetPoint("BOTTOMLEFT", LIST + 24, 1)
    editor.filter, editor.folded = "", {}
    local search = Input(list, LIST, 30)
    search:SetPoint("TOPLEFT")
    search:SetTextInsets(30, 8, 0, 0)
    local glass = search:CreateTexture(nil, "OVERLAY")
    glass:SetTexture(T.ART .. "UISearch")
    glass:SetWidth(16)
    glass:SetHeight(16)
    glass:SetPoint("LEFT", 9, 0)
    Tint(glass, C.muted)
    local placeholder = Text(search, 14, false, C.muted)
    placeholder:SetPoint("LEFT", 30, 0)
    placeholder:SetText("Search trackers...")
    search:SetScript("OnTextChanged", function(self)
        editor.filter = (self:GetText() or ""):lower()
        Shown(placeholder, editor.filter == "")
        editor.List()
    end)
    search:SetScript("OnEscapePressed", function(self)
        self:SetText("")
        self:ClearFocus()
    end)
    search:SetScript("OnEnterPressed", function(self)
        self:ClearFocus()
    end)
    editor.search = search
    local scroll = CreateFrame("ScrollFrame", "EmberforgeTrackerEditorList", list)
    scroll:SetPoint("TOPLEFT", 0, -40)
    scroll:SetPoint("BOTTOMRIGHT", 0, 0)
    local child = CreateFrame("Frame", nil, scroll)
    child:SetWidth(LIST)
    child:SetHeight(10)
    scroll:SetScrollChild(child)
    scroll:EnableMouseWheel(true)                   -- no bar: the wheel scrolls a long list
    scroll:SetScript("OnMouseWheel", function(self, delta)
        local most = math.max(0, child:GetHeight() - self:GetHeight())
        self:SetVerticalScroll(math.max(0, math.min(most, (self:GetVerticalScroll() or 0) - delta * 44)))
    end)
    editor.rows, editor.headers = {}, {}
    local Header = Pool(editor.headers, function()
        local header = CreateFrame("Button", nil, child)
        header:SetWidth(LIST)
        header:SetHeight(28)
        header.chevron = header:CreateTexture(nil, "ARTWORK")
        header.chevron:SetTexture(T.ART .. "UIChevron")
        header.chevron:SetWidth(16)
        header.chevron:SetHeight(16)
        header.chevron:SetPoint("LEFT", 4, 0)
        Tint(header.chevron, C.text)
        header.icon = header:CreateTexture(nil, "ARTWORK")
        header.icon:SetWidth(22)
        header.icon:SetHeight(22)
        header.icon:SetPoint("LEFT", 26, 0)
        header.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        header.text = Text(header, 16, true)
        header.text:SetPoint("LEFT", 56, 0)
        header.text:SetPoint("RIGHT", -4, 0)
        header:SetScript("OnClick", function(self)
            editor.folded[self.rune] = not editor.folded[self.rune] or nil
            editor.List()
        end)
        return header
    end)
    local Row = Pool(editor.rows, function()
        local row = CreateFrame("Button", nil, child)
        row:SetWidth(LIST - 30)
        row:SetHeight(44)
        -- Selected: the accent's box, drawn on the row itself (a child frame would cover its icon and words).
        local selFill, selEdge = Box(row, "BACKGROUND", "UIFill"), Box(row, "BORDER", "UIEdge")
        row.Selected = function(on)
            row.selected = on
            selFill(C.accentFill, on and 0.85 or 0)
            selEdge(C.accent, on and 1 or 0)
        end
        row.Selected(false)
        Box(row, "HIGHLIGHT", "UIFill")({ 1, 1, 1 }, 0.05)
        row.accent = row:CreateTexture(nil, "ARTWORK")
        row.accent:SetTexture(WHITE)
        row.accent:SetPoint("TOPLEFT", 0, -3)
        row.accent:SetPoint("BOTTOMLEFT", 0, 3)
        row.accent:SetWidth(2)
        row.icon = row:CreateTexture(nil, "ARTWORK")
        row.icon:SetWidth(32)
        row.icon:SetHeight(32)
        row.icon:SetPoint("LEFT", 8, 0)
        row.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        row.name = Text(row, 16, true)
        row.name:SetPoint("TOPLEFT", 50, -5)
        row.name:SetPoint("RIGHT", -60, 0)
        row.sub = Text(row, 13, false, C.muted)
        row.sub:SetPoint("TOPLEFT", 50, -23)
        row.value = Text(row, 15, true)
        row.value:SetPoint("RIGHT", -10, 0)
        row.value:SetJustifyH("RIGHT")
        row.mini = CreateFrame("StatusBar", nil, row)
        row.mini:SetPoint("BOTTOMLEFT", 50, 2)
        row.mini:SetPoint("BOTTOMRIGHT", -6, 2)
        row.mini:SetHeight(3)
        row.mini:SetStatusBarTexture(WHITE)
        row.mini:SetMinMaxValues(0, 1)
        local back = row.mini:CreateTexture(nil, "BACKGROUND")
        back:SetAllPoints()
        back:SetTexture(WHITE)
        back:SetVertexColor(1, 1, 1, 0.08)
        row:SetScript("OnClick", function(self)
            if self.id then
                editor.Select(self.id)
            end
        end)
        return row
    end)
    editor.PaintRows = function()
        for _, row in ipairs(editor.rows) do
            if row:IsShown() and row.id then
                local s = T.Settings(row.id)
                local info, rune = T.Info(row.id)
                row.name:SetText(info.name)
                local show = T.SHOW_TEXT[s.show] or "Always"
                row.sub:SetText((s.asBuff and "Buff icon" or "Bar") .. "  -  " .. show)
                row.icon:SetTexture(T.Icon(rune))
                row.accent:SetVertexColor(s.color[1] or 1, s.color[2] or 1, s.color[3] or 1)
                row.mini:SetStatusBarColor(s.color[1] or 1, s.color[2] or 1, s.color[3] or 1)
                row.Selected(row.id == selected)
                Shown(row.accent, row.id ~= selected)
            end
        end
    end
    editor.List = function()
        local y, h, r, last = 0, 0, 0, nil
        local filter = editor.filter or ""
        for _, id in ipairs(order) do
            local info, rune = T.Info(id)
            local runeName = T.RuneName(rune)
            if filter == "" or info.name:lower():find(filter, 1, true) or runeName:lower():find(filter, 1, true) then
                if rune ~= last then
                    last = rune
                    h = h + 1
                    local header = Header(h)
                    header.rune = rune
                    header:ClearAllPoints()
                    header:SetPoint("TOPLEFT", child, "TOPLEFT", 0, -y - (h > 1 and 6 or 0))
                    header.icon:SetTexture(T.Icon(rune))
                    header.text:SetText(runeName)
                    if editor.folded[rune] then             -- folded: the chevron points right
                        header.chevron:SetTexCoord(1, 0, 0, 0, 1, 1, 0, 1)
                    else
                        header.chevron:SetTexCoord(0, 1, 0, 1)
                    end
                    header:Show()
                    y = y + (h > 1 and 36 or 30)
                end
                if not editor.folded[rune] then
                    r = r + 1
                    local row = Row(r)
                    row.id = id
                    row:ClearAllPoints()
                    row:SetPoint("TOPLEFT", child, "TOPLEFT", 26, -y)
                    row:Show()
                    y = y + 48
                end
            end
        end
        for i = h + 1, #editor.headers do
            editor.headers[i]:Hide()
        end
        for i = r + 1, #editor.rows do
            editor.rows[i]:Hide()
            editor.rows[i].id = nil
        end
        child:SetHeight(math.max(10, y))
        if #order == 0 then
            editor.Select(nil)
        elseif not selected or not active[selected] then
            editor.Select(order[1])
        else
            editor.PaintRows()
        end
    end
    editor.Tabs = editor.List                       -- the name the messages call it by
    local import = Button(editor, "Import", LIST / 2 - 4, 30)
    import:SetPoint("BOTTOMLEFT", 14, 16)
    import:SetScript("OnClick", function()
        Share("import")
    end)
    Tip(import, "Paste a share string into the selected tracker.")
    local export = Button(editor, "Share", LIST / 2 - 4, 30)
    export:SetPoint("LEFT", import, "RIGHT", 8, 0)
    export:SetScript("OnClick", function()
        Share("export")
    end)
    Tip(export, "A string of the selected tracker's look, to send to a friend.")

    editor.empty = Label(editor, "", LIST + 48, -140, 15)
    editor.empty:SetWidth(PANE - 40)
    editor.empty:SetText("No trackers yet.\n\nBind a Legendary Rune that builds something up (/runes), and its "
        .. "trackers show in the list. They come in the next moment the server sends your rune's values.")

    -- The selected tracker: its name, a live preview, its options in tabs.
    local pane = CreateFrame("Frame", nil, editor)
    pane:SetPoint("TOPLEFT", LIST + 40, -112)
    pane:SetPoint("BOTTOMRIGHT", -16, 16)
    editor.pane = pane
    local iconFrame = Dress(CreateFrame("Frame", nil, pane), C.control, C.controlEdge)
    iconFrame:SetWidth(52)
    iconFrame:SetHeight(52)
    iconFrame:SetPoint("TOPLEFT", 0, 0)
    local icon = iconFrame:CreateTexture(nil, "ARTWORK")
    icon:SetPoint("TOPLEFT", 3, -3)
    icon:SetPoint("BOTTOMRIGHT", -3, 3)
    icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    local name = Label(pane, "", 66, -2, 24, true)
    local about = Label(pane, "", 66, -30, 15, false, C.muted)
    about:SetWidth(PANE - 190)
    local reset = Button(pane, "Reset", 100, 30)
    reset:SetPoint("TOPRIGHT", 0, -6)
    reset:SetScript("OnClick", function()
        if selected then
            T.Reset(selected)
            Changed()
            editor.Select(selected)
        end
    end)
    Tip(reset, "This tracker's look back to its defaults.")

    local preview = Panel(pane)
    preview:SetPoint("TOPLEFT", 0, -64)
    preview:SetPoint("TOPRIGHT", 0, -64)
    preview:SetHeight(90)
    Label(preview, "Preview", 16, -10, 14, true)
    local previewBar, previewBuff = NewBar(nil), NewBuff(nil)
    for _, frame in ipairs({ previewBar, previewBuff }) do
        frame:SetParent(preview)
        frame:SetFrameStrata("DIALOG")             -- the editor's, not the bars' holder's
        frame:SetFrameLevel(preview:GetFrameLevel() + 2)
        frame:Hide()
    end
    editor.previewBar, editor.previewBuff = previewBar, previewBuff

    -- The tabs and their pages.
    local body = Panel(pane)
    body:SetPoint("TOPLEFT", 0, -166)
    body:SetPoint("BOTTOMRIGHT", 0, 0)
    Rule(body, -40, 1, -1)
    editor.tabs, editor.pages = {}, {}
    local tabWidth = math.floor((PANE - 2) / #PAGES)
    for i, page in ipairs(PAGES) do
        local tab = CreateFrame("Button", Name(), body)
        tab:SetWidth(tabWidth)
        tab:SetHeight(39)
        tab:SetPoint("TOPLEFT", 1 + (i - 1) * tabWidth, -1)
        tab.bg = tab:CreateTexture(nil, "BACKGROUND")
        tab.bg:SetAllPoints()
        tab.bg:SetTexture(WHITE)
        Tint(tab.bg, C.accentFill)
        tab.line = tab:CreateTexture(nil, "ARTWORK")
        tab.line:SetTexture(WHITE)
        Tint(tab.line, C.accent)
        tab.line:SetPoint("BOTTOMLEFT")
        tab.line:SetPoint("BOTTOMRIGHT")
        tab.line:SetHeight(3)
        tab.label = Text(tab, 16, true)
        tab.label:SetPoint("CENTER", 0, 1)
        tab.label:SetText(page[1])
        local hover = tab:CreateTexture(nil, "HIGHLIGHT")
        hover:SetAllPoints()
        hover:SetTexture(WHITE)
        hover:SetVertexColor(1, 1, 1, 0.05)
        tab:SetScript("OnClick", function()
            editor.Page(i)
        end)
        editor.tabs[i] = tab
        local frame = CreateFrame("Frame", nil, body)
        frame:SetPoint("TOPLEFT", 20, -58)
        frame:SetPoint("BOTTOMRIGHT", -20, 12)
        frame:SetWidth(PANE - 40)
        page[2](frame)
        frame:Hide()
        editor.pages[i] = frame
    end
    editor.Page = function(i)
        editor.page = i
        for n, tab in ipairs(editor.tabs) do
            local on = n == i
            Shown(editor.pages[n], on)
            Shown(tab.line, on)
            Shown(tab.bg, on)
            local c = on and C.text or { 0.8, 0.8, 0.85 }
            tab.label:SetTextColor(c[1], c[2], c[3])
        end
    end

    -- The preview drawn again after a change, and each frame its values.
    editor.Restyle = function()
        if not selected then
            return
        end
        local s = S()
        previewBar.id, previewBuff.id = selected, selected
        if s.asBuff then
            previewBar:Hide()
            StyleBuff(previewBuff)
            previewBuff:SetScale(1.6)
            previewBuff:ClearAllPoints()
            previewBuff:SetPoint("CENTER", preview, "CENTER", 0, 0)
            previewBuff:Show()
        else
            previewBuff:Hide()
            Style(previewBar)
            local scale = math.min(1.6, (PANE - 60) / previewBar:GetWidth(), 36 / previewBar.height)
            previewBar:SetScale(scale)
            previewBar:ClearAllPoints()
            previewBar:SetPoint("CENTER", preview, "CENTER", 0, -10 / scale)
            previewBar:Show()
        end
        editor.PaintRows()
    end
    editor.demo = {}
    editor.Live = function(elapsed)
        for _, row in ipairs(editor.rows) do
            local data = row.id and active[row.id]
            if data and row:IsShown() then
                local value = Current(data)
                row.mini:SetMinMaxValues(0, math.max(0.0001, data.most))
                row.mini:SetValue(math.min(value, data.most))
                row.value:SetText(T.Number(value) .. " / " .. T.Number(data.most))
            end
        end
        -- The preview always moves (like WeakAuras'): the tracker filling and draining, up to its real maximum.
        if selected then
            local data = active[selected]
            local now = GetTime()
            local demo = editor.demo
            demo.id, demo.at, demo.left = selected, now, 0
            demo.most = data and data.most > 0 and data.most or 5
            demo.value = (math.sin(now * 1.1) * 0.5 + 0.5) * demo.most
            local kind = T.Info(selected).kind
            if kind ~= "pct" and kind ~= "time" and kind ~= "ready" then
                demo.value = math.floor(demo.value + 0.5)
            end
            if previewBuff:IsShown() and previewBuff.settings then
                PaintBuff(previewBuff, demo, demo.value)
            elseif previewBar:IsShown() and previewBar.settings then
                Paint(previewBar, demo, demo.value, elapsed)
            end
        end
    end

    editor.Select = function(id)
        selected = id
        Shown(pane, id ~= nil)
        Shown(editor.empty, id == nil)
        if id then
            local info, rune = T.Info(id)
            icon:SetTexture(T.Icon(rune))
            name:SetText(info.name)
            about:SetText(T.RuneName(rune) .. "  -  " .. Kind(id))
            editor.Restyle()
        end
        UpdateAll()
        editor.PaintRows()
    end
    editor:SetScript("OnShow", function()
        editor.pages[1].shared:SetText(T.LSM() and "+ add-on textures" or "")
        editor.Page(editor.page or 1)
        editor.List()
        editor.Select(selected)
        T.Refresh()
    end)
    editor:SetScript("OnHide", function()
        if picker then
            picker:Hide()
        end
        if share then
            share:Hide()
        end
        if testing then
            testing = false
            T.SendState()
        end
        T.Refresh()
    end)
    editor:Hide()                                       -- a new frame starts shown; OpenEditor shows it
end

function T.OpenEditor()
    if not editor then
        BuildEditor()
    end
    if editor:IsShown() then
        editor:Hide()
    else
        editor:Show()
    end
end

function T.SendState()
    if SendAddonMessage and UnitName then
        SendAddonMessage(PREFIX, "STATE", "WHISPER", UnitName("player"))
    end
end

-- ---- Events and slash commands -----------------------------------------------------------------------------------
local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_LOGIN")
events:RegisterEvent("PLAYER_REGEN_DISABLED")
events:RegisterEvent("PLAYER_REGEN_ENABLED")
events:SetScript("OnEvent", function(_, event, prefix, message, channel, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and channel == "WHISPER" and sender == UnitName("player") and message:sub(1, 1) == "T"
            and (#message == 1 or message:sub(2, 2) == ",") then
            T.OnMessage(message)
        end
    elseif event == "PLAYER_LOGIN" then
        T.ShareOwn()
        T.Refresh()
    else
        T.Refresh()
    end
end)

-- /runes bars (or trackers) opens the editor; /runes alone stays the rune panel.
local runes = SlashCmdList["EMBERFORGERUNES"]
SlashCmdList["EMBERFORGERUNES"] = function(message)
    local word = (message or ""):lower():match("^%s*(%S*)")
    if word == "bars" or word == "bar" or word == "trackers" or word == "tracker" then
        T.OpenEditor()
    elseif runes then
        runes(message)
    end
end
SLASH_EMBERFORGERUNEBARS1 = "/runebars"
SlashCmdList["EMBERFORGERUNEBARS"] = T.OpenEditor

-- Minimap button: a rune on the minimap's ring (drag it round; kept for the account). Click opens the trackers'
-- editor (/runebars).
do
    local button = CreateFrame("Button", "EmberforgeTrackersMinimapButton", Minimap)
    button:SetWidth(31)
    button:SetHeight(31)
    button:SetFrameStrata("MEDIUM")
    button:SetFrameLevel(8)
    button:RegisterForDrag("LeftButton")
    button:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
    local back = button:CreateTexture(nil, "BACKGROUND")
    back:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
    back:SetWidth(20)
    back:SetHeight(20)
    back:SetPoint("TOPLEFT", 7, -5)
    local icon = button:CreateTexture(nil, "ARTWORK")
    icon:SetTexture("Interface\\Icons\\INV_Misc_Rune_01")
    icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    icon:SetWidth(18)
    icon:SetHeight(18)
    icon:SetPoint("TOPLEFT", 7, -6)
    local border = button:CreateTexture(nil, "OVERLAY")
    border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
    border:SetWidth(53)
    border:SetHeight(53)
    border:SetPoint("TOPLEFT")

    local function Angle()
        local db = type(EmberforgeTrackersDB) == "table" and EmberforgeTrackersDB or nil
        return db and db.minimapAngle or math.rad(255)
    end
    local function Place()
        local angle = Angle()
        button:ClearAllPoints()
        button:SetPoint("CENTER", Minimap, "CENTER", 80 * math.cos(angle), 80 * math.sin(angle))
    end
    local function Drag()
        local x, y = GetCursorPosition()
        local scale = Minimap:GetEffectiveScale()
        local cx, cy = Minimap:GetCenter()
        if type(EmberforgeTrackersDB) ~= "table" then
            EmberforgeTrackersDB = {}
        end
        EmberforgeTrackersDB.minimapAngle = math.atan2(y / scale - cy, x / scale - cx)
        Place()
    end
    button:SetScript("OnDragStart", function(self) self:SetScript("OnUpdate", Drag) end)
    button:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
    button:SetScript("OnClick", function() T.OpenEditor() end)
    button:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
        GameTooltip:AddLine("Rune Trackers")
        GameTooltip:AddLine("The bars that track your rune's build-up.", 1, 1, 1)
        GameTooltip:AddLine("Click: open the trackers' editor (/runebars)", 0.7, 0.7, 0.7)
        GameTooltip:AddLine("Drag: move this button", 0.7, 0.7, 0.7)
        GameTooltip:Show()
    end)
    button:SetScript("OnLeave", function() GameTooltip:Hide() end)
    button:SetScript("OnEvent", Place)
    button:RegisterEvent("PLAYER_LOGIN")
    Place()
end
