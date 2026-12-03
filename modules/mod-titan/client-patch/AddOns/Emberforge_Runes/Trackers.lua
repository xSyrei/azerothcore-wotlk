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
local selected                                     -- the tracker being edited
local widgets = {}                                 -- each with :Update() from the selected tracker's settings
local uid = 0

local function S()
    return selected and T.Settings(selected)
end

local function Changed()
    T.Refresh()
    for _, bar in pairs(bars) do
        bar.layout = nil
    end
end

local function Name()
    uid = uid + 1
    return "EmberforgeTrackerWidget" .. uid
end

local function Label(parent, text, x, y, template)
    local label = parent:CreateFontString(nil, "OVERLAY", template or "GameFontNormalSmall")
    label:SetPoint("TOPLEFT", x, y)
    label:SetText(text)
    return label
end

local function Section(parent, text, y)
    local label = Label(parent, text, 14, y, "GameFontHighlight")
    label:SetTextColor(1, 0.72, 0.3)
    local line = parent:CreateTexture(nil, "ARTWORK")
    line:SetTexture(WHITE)
    line:SetVertexColor(BRONZE[1], BRONZE[2], BRONZE[3], 0.6)
    line:SetHeight(1)
    line:SetPoint("TOPLEFT", 14, y - 16)
    line:SetPoint("TOPRIGHT", -14, y - 16)
    return y - 24
end

local function Check(parent, text, x, y, get, set)
    local box = CreateFrame("CheckButton", Name(), parent, "UICheckButtonTemplate")
    box:SetWidth(24)
    box:SetHeight(24)
    box:SetPoint("TOPLEFT", x, y + 4)
    _G[box:GetName() .. "Text"]:SetText(text)
    box:SetScript("OnClick", function(self)
        if S() then
            set(S(), self:GetChecked() and true or false)
            Changed()
        end
    end)
    box.Update = function()
        box:SetChecked(S() and get(S()) and true or false)
    end
    widgets[#widgets + 1] = box
    return box
end

local function Slider(parent, text, x, y, low, high, step, get, set)
    local slider = CreateFrame("Slider", Name(), parent, "OptionsSliderTemplate")
    slider:SetWidth(150)
    slider:SetPoint("TOPLEFT", x, y - 12)
    slider:SetMinMaxValues(low, high)
    slider:SetValueStep(step)
    _G[slider:GetName() .. "Low"]:SetText("")
    _G[slider:GetName() .. "High"]:SetText("")
    local label = _G[slider:GetName() .. "Text"]
    slider:SetScript("OnValueChanged", function(self, value)
        value = math.floor(value / step + 0.5) * step
        label:SetText(text .. ": " .. T.Number(value))
        if S() and not self.updating then
            set(S(), value)
            Changed()
        end
    end)
    slider.Update = function()
        if S() then
            slider.updating = true
            slider:SetValue(tonumber(get(S())) or low)
            label:SetText(text .. ": " .. T.Number(tonumber(get(S())) or low))
            slider.updating = false
        end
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

local function Swatch(parent, text, x, y, get, hasAlpha)
    local swatch = CreateFrame("Button", nil, parent)
    swatch:SetWidth(18)
    swatch:SetHeight(18)
    swatch:SetPoint("TOPLEFT", x, y)
    local edge = swatch:CreateTexture(nil, "BACKGROUND")
    edge:SetTexture(WHITE)
    edge:SetVertexColor(0.85, 0.75, 0.5)
    edge:SetAllPoints()
    local fill = swatch:CreateTexture(nil, "ARTWORK")
    fill:SetTexture(WHITE)
    fill:SetPoint("TOPLEFT", 2, -2)
    fill:SetPoint("BOTTOMRIGHT", -2, 2)
    if text then
        local label = swatch:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        label:SetPoint("LEFT", swatch, "RIGHT", 6, 0)
        label:SetText(text)
    end
    swatch.Update = function()
        local c = S() and get(S())
        if c then
            fill:SetVertexColor(c[1] or 1, c[2] or 1, c[3] or 1, c[4] or 1)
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
    widgets[#widgets + 1] = swatch
    return swatch
end

local function Edit(parent, x, y, width, get, set, numeric)
    local box = CreateFrame("EditBox", Name(), parent, "InputBoxTemplate")
    box:SetWidth(width)
    box:SetHeight(20)
    box:SetPoint("TOPLEFT", x + 6, y)
    box:SetAutoFocus(false)
    box:SetMaxLetters(80)
    local function commit(self)
        if S() then
            local text = self:GetText()
            set(S(), numeric and (tonumber(text) or 0) or text)
            Changed()
        end
    end
    box:SetScript("OnEnterPressed", function(self)
        commit(self)
        self:ClearFocus()
    end)
    box:SetScript("OnEditFocusLost", commit)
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

-- Buttons side by side, one of them lit (Left / Right / Off...).
local function Choice(parent, x, y, options, get, set, width)
    local buttons = {}
    for i, option in ipairs(options) do
        local button = CreateFrame("Button", Name(), parent, "UIPanelButtonTemplate")
        button:SetWidth(width or 70)
        button:SetHeight(20)
        button:SetPoint("TOPLEFT", x + (i - 1) * ((width or 70) + 2), y)
        button:SetText(option[2])
        button:SetScript("OnClick", function()
            if option.global then
                set(nil, option[1])
            elseif S() then
                set(S(), option[1])
            end
            Changed()
            for _, widget in ipairs(widgets) do
                widget.Update()
            end
        end)
        buttons[i] = button
    end
    local holder = { Update = function()
        local value = get(S())
        for i, option in ipairs(options) do
            if option[1] == value then
                buttons[i]:LockHighlight()
            else
                buttons[i]:UnlockHighlight()
            end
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
        picker:SetWidth(240)
        picker:SetHeight(300)
        picker:SetFrameStrata("FULLSCREEN_DIALOG")
        picker:SetBackdrop({ bgFile = WHITE, edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 14,
            insets = { left = 3, right = 3, top = 3, bottom = 3 } })
        picker:SetBackdropColor(0.06, 0.05, 0.04, 0.97)
        picker:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3])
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
            row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
            row:SetScript("OnClick", function(self)
                picker.set(S(), self.name)
                picker:Hide()
                Changed()
                for _, widget in ipairs(widgets) do
                    widget.Update()
                end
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
                        SetFont(row.text, STANDARD_TEXT_FONT, 11, "OUTLINE")
                    else
                        row.tex:SetTexture(0.12, 0.1, 0.08, 0.9)
                        SetFont(row.text, entry[2] ~= "" and entry[2] or SkinFont(), 13, "")
                    end
                    local current = get(S()) == entry[1]
                    row.text:SetText((current and "|cffffd200> |r" or "") .. label)
                end
            end
        end
        picker.scroll:SetScript("OnVerticalScroll", function(self, offset)
            FauxScrollFrame_OnVerticalScroll(self, offset, 24, picker.Draw)
        end)
        tinsert(UISpecialFrames, "EmberforgeTrackerPicker")
    end
    picker.kind, picker.set = kind, set
    picker.list = { { "", "" } }
    for _, entry in ipairs(T.Media(kind)) do
        picker.list[#picker.list + 1] = entry
    end
    picker:ClearAllPoints()
    picker:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -2)
    picker:Show()
    picker.Draw()
end

local function PickButton(parent, x, y, kind, get, set)
    local button = CreateFrame("Button", Name(), parent, "UIPanelButtonTemplate")
    button:SetWidth(200)
    button:SetHeight(22)
    button:SetPoint("TOPLEFT", x, y)
    button:SetScript("OnClick", function(self)
        if picker and picker:IsShown() then
            picker:Hide()
        else
            Picker(self, kind, get, set)
        end
    end)
    button.Update = function()
        local name = S() and get(S()) or ""
        button:SetText((name == "" and "Skin default" or name) .. "  v")
    end
    widgets[#widgets + 1] = button
    return button
end

-- A share string: shown to copy, or pasted in to take.
local share
local function Share(mode)
    if not share then
        share = CreateFrame("Frame", "EmberforgeTrackerShare", UIParent)
        share:SetWidth(420)
        share:SetHeight(150)
        share:SetPoint("CENTER", 0, 120)
        share:SetFrameStrata("FULLSCREEN_DIALOG")
        share:SetBackdrop({ bgFile = WHITE, edgeFile = "Interface\\Tooltips\\UI-Tooltip-Border", edgeSize = 14,
            insets = { left = 3, right = 3, top = 3, bottom = 3 } })
        share:SetBackdropColor(0.06, 0.05, 0.04, 0.97)
        share:SetBackdropBorderColor(BRONZE[1], BRONZE[2], BRONZE[3])
        share:EnableMouse(true)
        share.title = Label(share, "", 14, -12, "GameFontNormal")
        share.box = CreateFrame("EditBox", "EmberforgeTrackerShareBox", share, "InputBoxTemplate")
        share.box:SetPoint("TOPLEFT", 20, -40)
        share.box:SetPoint("TOPRIGHT", -16, -40)
        share.box:SetHeight(24)
        share.box:SetAutoFocus(true)
        share.box:SetMaxLetters(4000)
        share.box:SetScript("OnEscapePressed", function()
            share:Hide()
        end)
        share.note = Label(share, "", 16, -74, "GameFontHighlightSmall")
        share.note:SetWidth(390)
        share.note:SetJustifyH("LEFT")
        share.ok = CreateFrame("Button", nil, share, "UIPanelButtonTemplate")
        share.ok:SetWidth(100)
        share.ok:SetHeight(22)
        share.ok:SetPoint("BOTTOMRIGHT", -14, 12)
        share.close = CreateFrame("Button", nil, share, "UIPanelButtonTemplate")
        share.close:SetWidth(100)
        share.close:SetHeight(22)
        share.close:SetPoint("RIGHT", share.ok, "LEFT", -6, 0)
        share.close:SetText("Close")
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
        share.ok:SetText("Import")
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

local function BuildEditor()
    editor = CreateFrame("Frame", "EmberforgeTrackerEditor", UIParent)
    editor:SetWidth(400)
    editor:SetHeight(560)
    editor:SetPoint("RIGHT", UIParent, "RIGHT", -60, 20)
    editor:SetFrameStrata("DIALOG")
    editor:SetToplevel(true)
    editor:SetMovable(true)
    editor:SetClampedToScreen(true)
    editor:EnableMouse(true)
    editor:RegisterForDrag("LeftButton")
    editor:SetScript("OnDragStart", editor.StartMoving)
    editor:SetScript("OnDragStop", editor.StopMovingOrSizing)
    editor:SetBackdrop({ bgFile = WHITE, edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border", edgeSize = 24,
        insets = { left = 6, right = 6, top = 6, bottom = 6 } })
    editor:SetBackdropColor(0.07, 0.055, 0.045, 0.97)
    tinsert(UISpecialFrames, "EmberforgeTrackerEditor")

    local title = Label(editor, "Rune Trackers", 18, -16, "GameFontNormalLarge")
    title:SetTextColor(1, 0.78, 0.35)
    local close = CreateFrame("Button", nil, editor, "UIPanelCloseButton")
    close:SetPoint("TOPRIGHT", -4, -4)
    editor.sub = Label(editor, "", 18, -36, "GameFontHighlightSmall")
    editor.sub:SetWidth(360)
    editor.sub:SetJustifyH("LEFT")

    -- The whole group: skin, unlock, test.
    local skinLabel = Label(editor, "Skin", 18, -58)
    Choice(editor, 50, -54, { { "auto", "Auto", global = true }, { "default", "Default UI", global = true },
        { "elvui", "ElvUI", global = true } },
        function() return T.DB().skin end, function(_, value) T.DB().skin = value end, 78)
    local unlock = CreateFrame("CheckButton", Name(), editor, "UICheckButtonTemplate")
    unlock:SetWidth(24)
    unlock:SetHeight(24)
    unlock:SetPoint("TOPLEFT", 18, -80)
    _G[unlock:GetName() .. "Text"]:SetText("Unlock (drag the bars and the buff icons)")
    unlock:SetScript("OnClick", function(self)
        T.DB().locked = not self:GetChecked()
        T.Refresh()
    end)
    local test = CreateFrame("CheckButton", Name(), editor, "UICheckButtonTemplate")
    test:SetWidth(24)
    test:SetHeight(24)
    test:SetPoint("TOPLEFT", 18, -102)
    _G[test:GetName() .. "Text"]:SetText("Test values (fill and drain every tracker)")
    test:SetScript("OnClick", function(self)
        testing = self:GetChecked() and true or false
        if not testing then
            T.SendState()
        end
        T.Refresh()
    end)
    widgets[#widgets + 1] = { Update = function()
        unlock:SetChecked(not T.DB().locked)
        test:SetChecked(testing)
    end }

    -- One tab per tracker the bound runes have.
    editor.tabs = {}
    editor.empty = Label(editor, "", 22, -140, "GameFontHighlight")
    editor.empty:SetWidth(356)
    editor.empty:SetJustifyH("LEFT")
    editor.Tabs = function()
        for _, tab in ipairs(editor.tabs) do
            tab:Hide()
        end
        local x, y = 18, -130
        for i, id in ipairs(order) do
            local tab = editor.tabs[i]
            if not tab then
                tab = CreateFrame("Button", Name(), editor, "UIPanelButtonTemplate")
                tab:SetHeight(22)
                editor.tabs[i] = tab
            end
            tab.id = id
            tab:SetText(T.Info(id).name)
            tab:SetWidth(math.max(70, tab:GetFontString():GetStringWidth() + 24))
            if x + tab:GetWidth() > 382 then
                x, y = 18, y - 24
            end
            tab:ClearAllPoints()
            tab:SetPoint("TOPLEFT", x, y)
            x = x + tab:GetWidth() + 3
            tab:SetScript("OnClick", function(self)
                editor.Select(self.id)
            end)
            if id == selected then
                tab:LockHighlight()
            else
                tab:UnlockHighlight()
            end
            tab:Show()
        end
        editor.scroll:ClearAllPoints()
        editor.scroll:SetPoint("TOPLEFT", 10, y - 28)
        editor.scroll:SetPoint("BOTTOMRIGHT", -30, 44)
        if #order == 0 then
            editor.empty:SetText("Bind a Legendary Rune that builds something up (/runes), and its trackers show "
                .. "here. They come in at the next moment the server sends your rune's values.")
            editor.empty:Show()
            editor.scroll:Hide()
            selected = nil
        else
            editor.empty:Hide()
            editor.scroll:Show()
            if not selected or not active[selected] then
                editor.Select(order[1])
            end
        end
    end

    -- The selected tracker's settings, in a scrolling column.
    editor.scroll = CreateFrame("ScrollFrame", "EmberforgeTrackerEditorScroll", editor, "UIPanelScrollFrameTemplate")
    local c = CreateFrame("Frame", nil, editor.scroll)
    c:SetWidth(360)
    c:SetHeight(1060)
    editor.scroll:SetScrollChild(c)

    local y = -6
    editor.heading = Label(c, "", 14, y, "GameFontNormal")
    y = y - 22
    Check(c, "Display as buff (an icon with its count, instead of a bar)", 12, y,
        function(s) return s.asBuff end, function(s, v) s.asBuff = v end)
    y = y - 26
    Label(c, "Show", 16, y - 4)
    Choice(c, 60, y, { { "always", "Always" }, { "combat", "In combat" }, { "active", "Not empty" } },
        function(s) return s and s.show end, function(s, v) s.show = v end, 90)
    y = y - 30

    y = Section(c, "Bar", y)
    Label(c, "Texture", 16, y - 4)
    PickButton(c, 120, y, "statusbar", function(s) return s.texture end, function(s, v) s.texture = v end)
    y = y - 28
    Swatch(c, "Fill", 16, y, function(s) return s.color end)
    Swatch(c, "Background", 110, y, function(s) return s.bg end, true)
    y = y - 28
    Slider(c, "Width", 16, y, 60, 500, 2, function(s) return s.width end, function(s, v) s.width = v end)
    Slider(c, "Height", 190, y, 8, 60, 1, function(s) return s.height end, function(s, v) s.height = v end)
    y = y - 44
    Label(c, "Icon", 16, y - 4)
    Choice(c, 60, y, { { "LEFT", "Left" }, { "RIGHT", "Right" }, { "OFF", "Off" } },
        function(s) return s and s.icon end, function(s, v) s.icon = v end, 70)
    y = y - 28
    Check(c, "Spark", 12, y, function(s) return s.spark end, function(s, v) s.spark = v end)
    Check(c, "Smooth fill", 120, y, function(s) return s.smooth end, function(s, v) s.smooth = v end)
    Check(c, "Glow when full", 240, y, function(s) return s.glowFull end, function(s, v) s.glowFull = v end)
    y = y - 32

    y = Section(c, "Break points and markers", y)
    Slider(c, "Break every (0 none, -1 auto)", 16, y, -1, 20, 1, function(s) return s.breaks end,
        function(s, v) s.breaks = v end)
    y = y - 46
    editor.markRows = {}
    for i = 1, 5 do
        local row = { }
        row.value = Edit(c, 12, y, 46, function(s) local m = s.marks[i] return m and m.value or "" end,
            function(s, v)
                if s.marks[i] then
                    s.marks[i].value = v
                end
            end, true)
        row.label = Edit(c, 74, y, 150, function(s) local m = s.marks[i] return m and m.label or "" end,
            function(s, v)
                if s.marks[i] then
                    s.marks[i].label = v
                end
            end)
        row.color = Swatch(c, nil, 238, y - 1, function(s) return s.marks[i] and s.marks[i].color end)
        row.remove = CreateFrame("Button", Name(), c, "UIPanelButtonTemplate")
        row.remove:SetWidth(70)
        row.remove:SetHeight(20)
        row.remove:SetPoint("TOPLEFT", 266, y)
        row.remove:SetText("Remove")
        row.remove:SetScript("OnClick", function()
            if S() then
                table.remove(S().marks, i)
                Changed()
                editor.Select(selected)
            end
        end)
        widgets[#widgets + 1] = { Update = function()
            local shown = S() and S().marks[i] ~= nil
            for _, part in pairs(row) do
                Shown(part, shown)
            end
        end }
        editor.markRows[i] = row
        y = y - 24
    end
    local add = CreateFrame("Button", Name(), c, "UIPanelButtonTemplate")
    add:SetWidth(120)
    add:SetHeight(20)
    add:SetPoint("TOPLEFT", 16, y)
    add:SetText("Add marker")
    add:SetScript("OnClick", function()
        local s = S()
        if s and #s.marks < 5 then
            local most = active[selected] and active[selected].most or 5
            s.marks[#s.marks + 1] = { value = math.max(1, math.floor(most / 2)), label = "", color = { 1, 0.86, 0.45 } }
            Changed()
            editor.Select(selected)
        end
    end)
    y = y - 32

    y = Section(c, "Text", y)
    local tokens = Label(c, "Tokens: " .. table.concat(T.TOKENS, " "), 16, y, "GameFontDisableSmall")
    tokens:SetWidth(330)
    tokens:SetJustifyH("LEFT")
    y = y - 18
    for _, part in ipairs({ { "Left", "left" }, { "Center", "center" }, { "Right", "right" } }) do
        Label(c, part[1], 16, y - 4)
        Edit(c, 74, y, 250, function(s) return s[part[2]] end, function(s, v) s[part[2]] = v end)
        y = y - 24
    end
    Label(c, "Font", 16, y - 6)
    PickButton(c, 120, y - 2, "font", function(s) return s.font end, function(s, v) s.font = v end)
    y = y - 30
    Slider(c, "Size", 16, y, 7, 24, 1, function(s) return s.size end, function(s, v) s.size = v end)
    Check(c, "Outline", 190, y - 8, function(s) return s.outline end, function(s, v) s.outline = v end)
    y = y - 50

    y = Section(c, "Colour change", y)
    Slider(c, "Recolour from (0 off)", 16, y, 0, 20, 1, function(s) return s.recolorAt end,
        function(s, v) s.recolorAt = v end)
    Swatch(c, "Colour", 190, y - 12, function(s) return s.recolor end)
    y = y - 50

    y = Section(c, "As a buff", y)
    Label(c, "Text under it", 16, y - 4)
    Edit(c, 110, y, 214, function(s) return s.buffText end, function(s, v) s.buffText = v end)
    y = y - 34
    c:SetHeight(-y + 20)

    -- Reset and share, for the selected tracker.
    local reset = CreateFrame("Button", Name(), editor, "UIPanelButtonTemplate")
    reset:SetWidth(90)
    reset:SetHeight(22)
    reset:SetPoint("BOTTOMLEFT", 16, 14)
    reset:SetText("Reset")
    reset:SetScript("OnClick", function()
        if selected then
            T.Reset(selected)
            Changed()
            editor.Select(selected)
        end
    end)
    local export = CreateFrame("Button", Name(), editor, "UIPanelButtonTemplate")
    export:SetWidth(90)
    export:SetHeight(22)
    export:SetPoint("LEFT", reset, "RIGHT", 6, 0)
    export:SetText("Share")
    export:SetScript("OnClick", function()
        Share("export")
    end)
    local import = CreateFrame("Button", Name(), editor, "UIPanelButtonTemplate")
    import:SetWidth(90)
    import:SetHeight(22)
    import:SetPoint("LEFT", export, "RIGHT", 6, 0)
    import:SetText("Import")
    import:SetScript("OnClick", function()
        Share("import")
    end)

    editor.Select = function(id)
        selected = id
        if id then
            local _, rune = T.Info(id)
            editor.heading:SetText(T.Info(id).name .. "  |cff9a9a9a" .. T.RuneName(rune) .. "|r")
        end
        for _, widget in ipairs(widgets) do
            widget.Update()
        end
        for _, tab in ipairs(editor.tabs) do
            if tab.id == id then
                tab:LockHighlight()
            else
                tab:UnlockHighlight()
            end
        end
    end
    editor:SetScript("OnShow", function()
        local shared = T.LSM() and " Textures and fonts other add-ons share are listed too." or ""
        editor.sub:SetText("Your rune's trackers, your way. Click a tracker below to style it." .. shared)
        editor.Tabs()
        editor.Select(selected)
        T.Refresh()
    end)
    editor:SetScript("OnHide", function()
        if picker then
            picker:Hide()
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
