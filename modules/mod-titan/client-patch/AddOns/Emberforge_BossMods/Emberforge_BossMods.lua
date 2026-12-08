-- Emberforge Boss Mods: timer bars for what a boss of ours does next, and a warning on screen as it comes. The
-- server runs the mechanics and says when (mod-titan src/firepit_raid.cpp: the Firepit's test raid, Lord Marrowgar
-- supercharged; src/firepit.cpp: Onyxia, wave 105); this only shows it.
--
-- Addon messages from the server, prefix EFBM, fields split by "~":
--   B~<id>~<ms>~<label>~<icon>   a bar: <label> in <ms>, <icon> from Interface\Icons (a bar of that id replaced)
--   X~<id>                       that bar gone
--   W~<text>~<colour>            a warning on screen (raid warning style, <colour> as rrggbb) and its sound
--   S~<id>~<text>                a status line (above the bars, in <id> order): its text, a line of that id replaced
--   Z~<id>                       that status line gone
--   A~<ms>~<label>~<icon>        a big button in the middle of the screen for <ms> (Lord Marrowgar's Break Free, on
--                                an Impaled Hero): clicked (or /efbm free, for a macro or a key), it tells the server
--                                (prefix EFFP, "FREE")
--   H                            that button gone
--   E                            every bar, status line and the button gone (the fight over or begun)
--
-- /efbm move unlocks the bars to drag them (again to lock), /efbm reset puts them back, /efbm test shows a few,
-- /efbm free presses the button while it is up.
local PREFIX = "EFBM"
local BAR_WIDTH, BAR_HEIGHT, BAR_GAP = 220, 20, 3
local MOST_BARS = 12
local SOON = 5                                  -- seconds: the bar turns red
local NORMAL = { 0.95, 0.55, 0.12 }
local URGENT = { 0.9, 0.12, 0.1 }
local DEFAULT_POINT = { "CENTER", "UIParent", "CENTER", 300, 120 }
local ICONS = "Interface\\Icons\\"

EmberforgeBossModsDB = EmberforgeBossModsDB or {}

local bars = {}                                 -- id -> { label, icon, ends, total }
local unlocked = false

local anchor = CreateFrame("Frame", "EmberforgeBossModsAnchor", UIParent)
anchor:SetWidth(BAR_WIDTH + BAR_HEIGHT)
anchor:SetHeight(BAR_HEIGHT)
anchor:SetMovable(true)
anchor:SetClampedToScreen(true)
anchor:RegisterForDrag("LeftButton")
anchor.back = anchor:CreateTexture(nil, "BACKGROUND")
anchor.back:SetAllPoints(anchor)
anchor.back:SetTexture(0.1, 0.5, 0.1, 0.6)
anchor.label = anchor:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
anchor.label:SetPoint("CENTER", anchor, "CENTER", 0, 0)
anchor.label:SetText("Emberforge Boss Mods: drag me, /efbm move to lock")
anchor.back:Hide()
anchor.label:Hide()

local function Place()
    local point = EmberforgeBossModsDB.point or DEFAULT_POINT
    anchor:ClearAllPoints()
    anchor:SetPoint(point[1], UIParent, point[3], point[4], point[5])
end

anchor:SetScript("OnDragStart", function(self)
    if unlocked then
        self:StartMoving()
    end
end)
anchor:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing()
    local point, _, relative, x, y = self:GetPoint()
    EmberforgeBossModsDB.point = { point, "UIParent", relative, x, y }
end)

-- The bars' frames, made as needed and reused.
local frames = {}

local function BarFrame(index)
    if frames[index] then
        return frames[index]
    end
    local frame = CreateFrame("StatusBar", "EmberforgeBossModsBar" .. index, UIParent)
    frame:SetWidth(BAR_WIDTH)
    frame:SetHeight(BAR_HEIGHT)
    frame:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
    frame.back = frame:CreateTexture(nil, "BACKGROUND")
    frame.back:SetAllPoints(frame)
    frame.back:SetTexture(0, 0, 0, 0.55)
    frame.icon = frame:CreateTexture(nil, "ARTWORK")
    frame.icon:SetWidth(BAR_HEIGHT)
    frame.icon:SetHeight(BAR_HEIGHT)
    frame.icon:SetPoint("RIGHT", frame, "LEFT", 0, 0)
    frame.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    frame.label = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    frame.label:SetPoint("LEFT", frame, "LEFT", 4, 0)
    frame.time = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    frame.time:SetPoint("RIGHT", frame, "RIGHT", -4, 0)
    frame:Hide()
    frames[index] = frame
    return frame
end

local function Clock(seconds)
    if seconds >= 60 then
        return string.format("%d:%02d", math.floor(seconds / 60), math.floor(seconds) % 60)
    end
    if seconds < SOON then
        return string.format("%.1f", seconds)
    end
    return string.format("%d", math.floor(seconds))
end

-- The bars in order (soonest at the top), each filled with what is left.
local function Draw()
    local now = GetTime()
    local order = {}
    for id, bar in pairs(bars) do
        if bar.ends <= now then
            bars[id] = nil
        else
            order[#order + 1] = bar
        end
    end
    table.sort(order, function(a, b)
        if a.ends == b.ends then
            return a.id < b.id
        end
        return a.ends < b.ends
    end)
    for index = 1, math.max(#order, #frames) do
        local bar = order[index]
        if bar and index <= MOST_BARS then
            local frame = BarFrame(index)
            local left = bar.ends - now
            frame:ClearAllPoints()
            frame:SetPoint("TOPRIGHT", anchor, "BOTTOMRIGHT", 0, -(index - 1) * (BAR_HEIGHT + BAR_GAP) - BAR_GAP)
            frame:SetMinMaxValues(0, bar.total)
            frame:SetValue(left)
            frame:SetStatusBarColor(unpack(left < SOON and URGENT or NORMAL))
            frame.icon:SetTexture(ICONS .. bar.icon)
            frame.label:SetText(bar.label)
            frame.time:SetText(Clock(left))
            frame:Show()
        elseif frames[index] then
            frames[index]:Hide()
        end
    end
end

-- The status lines (Onyxia's tracker: her health and clock, the mark, the nests, the guards' casts): above the bars.
local lines = {}                                -- id -> text
local status = CreateFrame("Frame", "EmberforgeBossModsStatus", UIParent)
status:SetWidth(BAR_WIDTH + BAR_HEIGHT)
status:SetHeight(BAR_HEIGHT)
status:SetPoint("BOTTOMRIGHT", anchor, "TOPRIGHT", 0, BAR_GAP)
status.back = status:CreateTexture(nil, "BACKGROUND")
status.back:SetAllPoints(status)
status.back:SetTexture(0, 0, 0, 0.55)
status.text = status:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
status.text:SetPoint("TOPLEFT", status, "TOPLEFT", 4, -4)
status.text:SetWidth(BAR_WIDTH + BAR_HEIGHT - 8)
status.text:SetJustifyH("LEFT")
status:Hide()

local function DrawStatus()
    local ids = {}
    for id in pairs(lines) do
        ids[#ids + 1] = id
    end
    if #ids == 0 then
        status:Hide()
        return
    end
    table.sort(ids)
    local shown = {}
    for _, id in ipairs(ids) do
        shown[#shown + 1] = lines[id]
    end
    status.text:SetText(table.concat(shown, "\n"))
    status:SetHeight(status.text:GetStringHeight() + 8)
    status:Show()
end

local function StartBar(id, ms, label, icon)
    local seconds = (tonumber(ms) or 0) / 1000
    if seconds <= 0 then
        bars[id] = nil
        return
    end
    bars[id] = { id = id, label = label or id, icon = icon ~= "" and icon or "INV_Misc_QuestionMark",
        ends = GetTime() + seconds, total = seconds }
end

local function Colour(hex)
    hex = hex or ""
    if not hex:match("^%x%x%x%x%x%x$") then
        return { r = 1, g = 0.3, b = 0.1 }
    end
    return { r = tonumber(hex:sub(1, 2), 16) / 255, g = tonumber(hex:sub(3, 4), 16) / 255,
        b = tonumber(hex:sub(5, 6), 16) / 255 }
end

local function Warn(text, colour)
    if RaidNotice_AddMessage and RaidWarningFrame then
        RaidNotice_AddMessage(RaidWarningFrame, text, Colour(colour))
    else
        DEFAULT_CHAT_FRAME:AddMessage(text)
    end
    PlaySound("RaidWarning")
end

-- The action button (A): one at a time, its time left counting down on it.
local free = CreateFrame("Button", "EmberforgeBossModsAction", UIParent)
free:SetWidth(64)
free:SetHeight(64)
free:SetPoint("CENTER", UIParent, "CENTER", 0, -120)
free:SetFrameStrata("HIGH")
free:RegisterForClicks("AnyUp")
free.icon = free:CreateTexture(nil, "ARTWORK")
free.icon:SetAllPoints(free)
free.glow = free:CreateTexture(nil, "OVERLAY")
free.glow:SetTexture("Interface\\Buttons\\CheckButtonHilight")
free.glow:SetBlendMode("ADD")
free.glow:SetAllPoints(free)
free.label = free:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
free.label:SetPoint("TOP", free, "BOTTOM", 0, -4)
free.left = free:CreateFontString(nil, "OVERLAY", "NumberFontNormalLarge")
free.left:SetPoint("CENTER", free, "CENTER", 0, 0)
free:Hide()

local function HideAction()
    free.ends = nil
    free:Hide()
end

local function PressAction()
    if not free.ends then
        return false
    end
    SendAddonMessage("EFFP", "FREE", "WHISPER", UnitName("player"))
    HideAction()
    return true
end
free:SetScript("OnClick", PressAction)

local function ShowAction(ms, label, icon)
    ms = tonumber(ms) or 0
    if ms <= 0 then
        HideAction()
        return
    end
    free.ends = GetTime() + ms / 1000
    free.icon:SetTexture(ICONS .. ((icon and icon ~= "") and icon or "INV_Misc_QuestionMark"))
    free.label:SetText(label or "")
    free:Show()
    PlaySound("RaidWarning")
end

local function DrawAction()
    if not free.ends then
        return
    end
    local left = free.ends - GetTime()
    if left <= 0 then
        HideAction()
    else
        free.left:SetText(string.format("%.1f", left))
    end
end

local function Split(message)
    local fields = {}
    for field in (message .. "~"):gmatch("(.-)~") do
        fields[#fields + 1] = field
    end
    return fields
end

local function Handle(message)
    local fields = Split(message)
    local kind = fields[1]
    if kind == "B" and fields[2] then
        StartBar(fields[2], fields[3], fields[4], fields[5])
    elseif kind == "X" and fields[2] then
        bars[fields[2]] = nil
    elseif kind == "W" and fields[2] then
        Warn(fields[2], fields[3])
    elseif kind == "S" and fields[2] then
        lines[fields[2]] = fields[3] ~= "" and fields[3] or nil
        DrawStatus()
    elseif kind == "Z" and fields[2] then
        lines[fields[2]] = nil
        DrawStatus()
    elseif kind == "A" and fields[2] then
        ShowAction(fields[2], fields[3], fields[4])
    elseif kind == "H" then
        HideAction()
    elseif kind == "E" then
        bars = {}
        lines = {}
        HideAction()
        DrawStatus()
    end
    Draw()
    DrawAction()
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_LOGIN")
events:SetScript("OnEvent", function(_, event, prefix, message)
    if event == "PLAYER_LOGIN" then
        Place()
    elseif prefix == PREFIX and message then
        Handle(message)
    end
end)

local elapsed = 0
events:SetScript("OnUpdate", function(_, delta)
    elapsed = elapsed + delta
    if elapsed < 0.05 or not next(bars) and not frames[1] and not free.ends then
        return
    end
    elapsed = 0
    Draw()
    DrawAction()
end)

local function Unlock(on)
    unlocked = on
    anchor:EnableMouse(on)
    if on then
        anchor.back:Show()
        anchor.label:Show()
    else
        anchor.back:Hide()
        anchor.label:Hide()
    end
end

SLASH_EMBERFORGEBOSSMODS1 = "/efbm"
SlashCmdList.EMBERFORGEBOSSMODS = function(text)
    local command = strlower(strtrim(text or ""))
    if command == "move" then
        Unlock(not unlocked)
    elseif command == "reset" then
        EmberforgeBossModsDB.point = nil
        Place()
        Unlock(false)
    elseif command == "test" then
        StartBar("test1", 4000, "Bone Prison", "Spell_Frost_Glacier")
        StartBar("test2", 12000, "Marrow Shackles", "Spell_Frost_FrostNova")
        StartBar("test3", 30000, "Grip of the Ossuary", "Spell_DeathKnight_Strangulate")
        Warn("Emberforge Boss Mods: test warning", "ff9020")
        Draw()
    elseif command == "free" then
        PressAction()
    else
        DEFAULT_CHAT_FRAME:AddMessage("|cffff7f27Emberforge Boss Mods:|r /efbm move (unlock or lock the bars), "
            .. "/efbm reset (put them back), /efbm test, /efbm free (press Break Free)")
    end
end

-- For the offline test.
EmberforgeBossMods = { bars = function() return bars end, lines = function() return lines end, frames = frames,
    Handle = Handle, Draw = Draw, action = free }
