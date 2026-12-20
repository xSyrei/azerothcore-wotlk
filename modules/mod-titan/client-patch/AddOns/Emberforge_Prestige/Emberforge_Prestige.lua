-- Emberforge Prestige: the Prestige window and the Keeper's shop, opened from the Keeper of the Ember's menu. The
-- window: your rank, name and level across the top (with this run, the fastest and the role lock), then what a
-- prestige takes, keeps and gives, the reward at level 60, and the prestige itself (confirmed first). The shop: the
-- Keeper's goods for Emberspark. The look is the Classless window's (its Art folder).
--
-- The server (mod-titan, src/prestige.cpp) talks in addon whispers to the player, prefix EFPR:
--   from server   S,<rank>,<level>,<max level>,<Emberspark>,<on a run 0|1>,<this run, sec>,<fastest run, sec>,
--                   <can prestige 0|1>,<Emberspark now>,<Emberspark at max level>,<souls>,<experience %>,<why not>
--                 O   open the window      C   close it (the prestige is done)
--                 G,<Emberspark>   I,<item>,<group>,<price>,<name> (each good)   V   open the shop
--   to server     PRESTIGE, BUY,<item>

local PREFIX = "EFPR"
local ART = "Interface\\AddOns\\Emberforge_Classless\\Art\\"
local SPARK_ICON = "Interface\\Icons\\INV_Emberforge_Emberspark"
local SOUL_ITEM = 910001
local WIDTH, HEIGHT = 760, 492
local GOLD = { 1, 0.82, 0 }
local SUBTEXT = { 0.86, 0.64, 0.32 }
local WINDOW_FILL, WINDOW_EDGE = { 0.045, 0.032, 0.026, 0.97 }, { 0.86, 0.64, 0.32, 1 }
local PANEL_FILL, PANEL_EDGE = { 0.02, 0.014, 0.011, 0.85 }, { 0.55, 0.41, 0.2, 1 }
local BANNER_FILL, BANNER_EDGE = { 0.16, 0.06, 0.015, 0.95 }, { 1, 0.62, 0.22, 1 }
local BUTTON_FILL, BUTTON_EDGE = { 0.3, 0.13, 0.03, 0.96 }, { 1, 0.72, 0.32, 1 }
local OFF_FILL, OFF_EDGE = { 0.08, 0.07, 0.06, 0.96 }, { 0.4, 0.37, 0.33, 1 }
local LOSE_COLOR, KEEP_COLOR = { 1, 0.61, 0.54 }, { 0.61, 0.94, 0.56 }
local CROSS = "Interface\\RaidFrame\\ReadyCheck-NotReady"
local TICK = "Interface\\RaidFrame\\ReadyCheck-Ready"

local state = { rank = 0, level = 1, maxLevel = 60, spark = 0, onRun = false, run = 0, fastest = 0, ready = false,
    sparkNow = 500, sparkMax = 5000, souls = 2, xp = 10, why = "" }

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

-- 1234567 -> "1,234,567"
local function Thousands(value)
    local text = tostring(value)
    while true do
        local done
        text, done = text:gsub("^(%d+)(%d%d%d)", "%1,%2")
        if done == 0 then
            return text
        end
    end
end

-- 11520 -> "3h 12m"; 0 -> "--"
local function Duration(seconds)
    if not seconds or seconds <= 0 then
        return "--"
    end
    local hours, minutes = math.floor(seconds / 3600), math.floor(seconds / 60) % 60
    return hours > 0 and string.format("%dh %dm", hours, minutes) or string.format("%dm", minutes)
end

-- Rounded boxes, as the Classless window draws them (Art\FillCorner, LineCorner, LineEdge).
local FLIPS = { { 0, 1, 0, 1 }, { 1, 0, 0, 1 }, { 0, 1, 1, 0 }, { 1, 0, 1, 0 } }
local CORNERS = { "TOPLEFT", "TOPRIGHT", "BOTTOMLEFT", "BOTTOMRIGHT" }

local function BoxColor(target, fill, edge)
    for _, piece in ipairs(target.boxFill) do
        if piece.solid then
            piece:SetTexture(unpack(fill))
        else
            piece:SetVertexColor(unpack(fill))
        end
    end
    for _, piece in ipairs(target.boxEdge) do
        piece:SetVertexColor(unpack(edge))
    end
end

local function Box(target, fill, edge, small)
    local size, suffix = small and 8 or 16, small and "Small" or ""
    target.boxFill, target.boxEdge = {}, {}
    local function Piece(list, layer, file, flip)
        local texture = target:CreateTexture(nil, layer)
        if file then
            texture:SetTexture(ART .. file .. suffix)
            texture:SetTexCoord(unpack(flip or FLIPS[1]))
        else
            texture.solid = true
        end
        list[#list + 1] = texture
        return texture
    end
    for index, corner in ipairs(CORNERS) do
        for _, piece in ipairs({ Piece(target.boxFill, "BACKGROUND", "FillCorner", FLIPS[index]),
            Piece(target.boxEdge, "BORDER", "LineCorner", FLIPS[index]) }) do
            piece:SetWidth(size)
            piece:SetHeight(size)
            piece:SetPoint(corner)
        end
    end
    local middle = Piece(target.boxFill, "BACKGROUND")
    middle:SetPoint("TOPLEFT", size, -0.5)
    middle:SetPoint("BOTTOMRIGHT", -size, 0.5)
    local left = Piece(target.boxFill, "BACKGROUND")
    left:SetPoint("TOPLEFT", 0.5, -size)
    left:SetPoint("BOTTOMRIGHT", target, "BOTTOMLEFT", size, size)
    local right = Piece(target.boxFill, "BACKGROUND")
    right:SetPoint("TOPLEFT", target, "TOPRIGHT", -size, -size)
    right:SetPoint("BOTTOMRIGHT", -0.5, size)
    local top = Piece(target.boxEdge, "BORDER", "LineEdge")
    top:SetPoint("TOPLEFT", size, 0)
    top:SetPoint("BOTTOMRIGHT", target, "TOPRIGHT", -size, -size)
    local bottom = Piece(target.boxEdge, "BORDER", "LineEdge", FLIPS[3])
    bottom:SetPoint("TOPLEFT", target, "BOTTOMLEFT", size, size)
    bottom:SetPoint("BOTTOMRIGHT", -size, 0)
    local leftEdge = Piece(target.boxEdge, "BORDER", "LineEdgeV")
    leftEdge:SetPoint("TOPLEFT", 0, -size)
    leftEdge:SetPoint("BOTTOMRIGHT", target, "BOTTOMLEFT", size, size)
    local rightEdge = Piece(target.boxEdge, "BORDER", "LineEdgeV", FLIPS[2])
    rightEdge:SetPoint("TOPLEFT", target, "TOPRIGHT", -size, -size)
    rightEdge:SetPoint("BOTTOMRIGHT", 0, size)
    BoxColor(target, fill, edge)
end

local function Text(parent, size, color, font)
    local text = parent:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    text:SetFont(font or "Fonts\\FRIZQT__.TTF", size)
    text:SetShadowOffset(1, -1)
    text:SetTextColor(unpack(color or { 1, 1, 1 }))
    return text
end

-- The Darkmoon window's chrome (Emberforge_Darkmoon, loaded first: EmberforgeChrome), when it is there: its gold
-- border and background on the windows, and its nine-sliced boxes in place of the plain ones above, picked by the
-- colors asked for (a gold edge: PanelGold; the button's fill: ButtonHot; the off fill: ButtonOff, or Button on a
-- small one, as the shop's group and page buttons are).
local CHROME = EmberforgeChrome
if CHROME then
    local function Look(target, fill, edge)
        if target.look then
            return target.look
        elseif target.small then
            return fill == BANNER_FILL and "ButtonRed" or fill == OFF_FILL and "Button"
                or fill == BUTTON_FILL and "ButtonHot" or "Panel"
        end
        return fill == BUTTON_FILL and "ButtonHot" or fill == OFF_FILL and "ButtonOff"
            or edge == BANNER_EDGE and "PanelGold" or "Panel"
    end
    Box = function(target, fill, edge, small, look)
        target.small, target.look = small, look
        CHROME.Slice9(target, Look(target, fill, edge), small and 9 or 14)
    end
    BoxColor = function(target, fill, edge)
        CHROME.Slice9(target, Look(target, fill, edge), target.small and 9 or 14)
    end
end

-- A window's dress (the chrome's, else a plain box), its title under the crest, the close button and the
-- Emberspark balance at the top corners; returns the balance's text.
local function Dress(window, label, fill, edge)
    if CHROME then
        CHROME.Dress(window)
    else
        Box(window, fill, edge)
    end
    local title = Text(window, 22, GOLD, "Fonts\\MORPHEUS.TTF")
    title:SetPoint("TOP", 0, -40)
    title:SetText(label)
    local close = CreateFrame("Button", nil, window)
    close:SetWidth(28)
    close:SetHeight(28)
    close:SetPoint("TOPRIGHT", -42, -18)
    close:SetFrameLevel(window:GetFrameLevel() + 32)       -- over the border (+30)
    close:SetNormalTexture(ART .. "Close")
    close:SetHighlightTexture(ART .. "RingHover", "ADD")
    close:SetScript("OnClick", function() window:Hide() end)
    local balance = CreateFrame("Frame", nil, window)
    balance:SetWidth(150)
    balance:SetHeight(30)
    balance:SetPoint("TOPLEFT", 42, -18)
    balance:SetFrameLevel(window:GetFrameLevel() + 32)
    Box(balance, PANEL_FILL, PANEL_EDGE, true, "Pill")
    local icon = balance:CreateTexture(nil, "ARTWORK")
    icon:SetTexture(SPARK_ICON)
    icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    icon:SetWidth(20)
    icon:SetHeight(20)
    icon:SetPoint("LEFT", 6, 0)
    local text = Text(balance, 13, { 1, 1, 1 })
    text:SetPoint("LEFT", icon, "RIGHT", 6, 0)
    balance:EnableMouse(true)
    balance:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_BOTTOMRIGHT")
        GameTooltip:AddLine("Emberspark", 1, 0.55, 0.12)
        GameTooltip:AddLine("Your account's server currency.", 1, 1, 1, true)
        GameTooltip:Show()
    end)
    balance:SetScript("OnLeave", function() GameTooltip:Hide() end)
    return text
end

local function Panel(parent, x, y, width, height, fill, edge)
    local panel = CreateFrame("Frame", nil, parent)
    panel:SetWidth(width)
    panel:SetHeight(height)
    panel:SetPoint("TOPLEFT", x, y)
    Box(panel, fill or PANEL_FILL, edge or PANEL_EDGE)
    return panel
end

-- Window -----------------------------------------------------------------------------------------------------------

local frame = CreateFrame("Frame", "EmberforgePrestige", UIParent)
frame:SetWidth(WIDTH)
frame:SetHeight(HEIGHT)
frame:SetPoint("CENTER")
frame:SetFrameStrata("HIGH")
frame:SetToplevel(true)
frame:EnableMouse(true)
frame:SetMovable(true)
frame:SetClampedToScreen(true)
frame:RegisterForDrag("LeftButton")
frame:SetScript("OnDragStart", frame.StartMoving)
frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
frame:Hide()
tinsert(UISpecialFrames, "EmberforgePrestige")     -- Escape closes it
local balanceText = Dress(frame, "Prestige", WINDOW_FILL, WINDOW_EDGE)

-- The hero band: your rank, name and level across the top, with this run, the fastest and the role lock.
local HERO_FILL = { 0.1, 0.04, 0.012, 0.96 }
local hero = Panel(frame, 22, -74, WIDTH - 44, 116, HERO_FILL, BANNER_EDGE)
local heroGlow = hero:CreateTexture(nil, "BORDER")
heroGlow:SetTexture(ART .. "HeaderGlow")
heroGlow:SetBlendMode("ADD")
heroGlow:SetAlpha(0.5)
heroGlow:SetAllPoints()

-- The medallion: the rank in a gold ring, the rays breathing behind it.
local medal = CreateFrame("Frame", nil, hero)
medal:SetWidth(100)
medal:SetHeight(100)
medal:SetPoint("LEFT", 16, 0)
local rays = medal:CreateTexture(nil, "BACKGROUND")
rays:SetTexture(ART .. "Rays")
rays:SetBlendMode("ADD")
rays:SetVertexColor(1, 0.55, 0.15)
rays:SetWidth(170)
rays:SetHeight(170)
rays:SetPoint("CENTER")
local medalRing = medal:CreateTexture(nil, "ARTWORK")
medalRing:SetTexture(ART .. "Ring")
medalRing:SetVertexColor(1, 0.7, 0.28)
medalRing:SetAllPoints()
local medalLabel = Text(medal, 9, SUBTEXT)
medalLabel:SetPoint("CENTER", 0, 24)
medalLabel:SetText("P R E S T I G E")
local rankText = Text(medal, 40, GOLD, "Fonts\\MORPHEUS.TTF")
rankText:SetPoint("CENTER", 0, -6)

local BAR_X, BAR_WIDTH = 136, WIDTH - 44 - 136 - 20
local nameText = Text(hero, 20, GOLD, "Fonts\\MORPHEUS.TTF")
nameText:SetPoint("TOPLEFT", BAR_X, -14)
local levelValue = Text(hero, 12, SUBTEXT)
levelValue:SetPoint("TOPRIGHT", -20, -18)

local bar = CreateFrame("StatusBar", nil, hero)
bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
bar:SetStatusBarColor(1, 0.5, 0.1)
bar:SetWidth(BAR_WIDTH)
bar:SetHeight(12)
bar:SetPoint("TOPLEFT", BAR_X, -44)
bar:SetMinMaxValues(0, 1)
local barBack = bar:CreateTexture(nil, "BACKGROUND")
barBack:SetTexture(0, 0, 0, 0.75)
barBack:SetAllPoints()
local barHead = bar:CreateTexture(nil, "OVERLAY")
barHead:SetTexture(ART .. "Spark")
barHead:SetBlendMode("ADD")
barHead:SetVertexColor(1, 0.85, 0.5)
barHead:SetWidth(26)
barHead:SetHeight(26)
-- Under the bar: 1, 10, 20 ... and the level cap.
local ticks = {}
for index = 1, 7 do
    ticks[index] = Text(hero, 9, { 0.62, 0.55, 0.46 })
end

local function Pill(x, width)
    local pill = CreateFrame("Frame", nil, hero)
    pill:SetWidth(width)
    pill:SetHeight(24)
    pill:SetPoint("TOPLEFT", BAR_X + x, -78)
    Box(pill, PANEL_FILL, PANEL_EDGE, true)
    return pill
end
local function PillStat(x, width, name)
    local pill = Pill(x, width)
    local left = Text(pill, 11, SUBTEXT)
    left:SetPoint("LEFT", 10, 0)
    left:SetText(name)
    local right = Text(pill, 11, { 1, 1, 1 })
    right:SetPoint("RIGHT", -10, 0)
    return right
end
local runValue = PillStat(0, 128, "This run")
local fastestValue = PillStat(136, 128, "Fastest")
local lockPill = Pill(272, BAR_WIDTH - 272)
local lock = lockPill:CreateTexture(nil, "ARTWORK")
lock:SetTexture("Interface\\Buttons\\LockButton-Locked-Up")
lock:SetWidth(20)
lock:SetHeight(20)
lock:SetPoint("LEFT", 4, 0)
local lockText = Text(lockPill, 11, SUBTEXT)
lockText:SetPoint("LEFT", lock, "RIGHT", 2, 0)

-- How far the Hero is to the level cap, 0 to 1: their level, and their experience into the next one.
local function Progress()
    if state.level >= state.maxLevel then
        return 1
    end
    local into = 0
    local xpMax = UnitXPMax and UnitXPMax("player") or 0
    if xpMax and xpMax > 0 then
        into = (UnitXP("player") or 0) / xpMax
    end
    return math.max(0, math.min(1, (state.level - 1 + into) / math.max(1, state.maxLevel - 1)))
end

local function RefreshBar()
    local progress = Progress()
    bar:SetValue(progress)
    barHead:ClearAllPoints()
    barHead:SetPoint("CENTER", bar, "LEFT", BAR_WIDTH * progress, 0)
    for index, tick in ipairs(ticks) do
        local level = index == 1 and 1 or math.min(state.maxLevel, (index - 1) * 10)
        if index == #ticks then
            level = state.maxLevel
        end
        tick:ClearAllPoints()
        tick:SetPoint("TOP", bar, "BOTTOMLEFT", BAR_WIDTH * (level - 1) / math.max(1, state.maxLevel - 1), -3)
        tick:SetText(level)
        if index == #ticks then
            tick:SetTextColor(unpack(GOLD))
        end
    end
end

-- The trade: what a prestige takes, what it keeps, and what it gives.
local TRADE_TOP, TRADE_HEIGHT, TRADE_GAP = -200, 220, 9
local narrow = math.floor((WIDTH - 44 - 2 * TRADE_GAP) / 3.6)

local function List(panel, heading, color, entries)
    local head = Text(panel, 14, color, "Fonts\\MORPHEUS.TTF")
    head:SetPoint("TOPLEFT", 14, -12)
    head:SetText(heading)
    local rows = {}
    local y = -40
    for index, entry in ipairs(entries) do
        local icon = panel:CreateTexture(nil, "ARTWORK")
        icon:SetWidth(14)
        icon:SetHeight(14)
        icon:SetPoint("TOPLEFT", 14, y)
        icon:SetTexture(entry)
        local text = Text(panel, 12, { 0.95, 0.92, 0.86 })
        text:SetPoint("TOPLEFT", icon, "TOPRIGHT", 6, 0)
        text:SetWidth(panel:GetWidth() - 48)
        text:SetJustifyH("LEFT")
        rows[index] = { icon = icon, text = text }
        y = y - 36
    end
    return rows
end

local losePanel = Panel(frame, 22, TRADE_TOP, narrow, TRADE_HEIGHT, PANEL_FILL, { 0.5, 0.26, 0.2, 1 })
local lose = List(losePanel, "You leave behind", LOSE_COLOR, { CROSS, CROSS, CROSS })
lose[1].text:SetText("Your level, back to 1.")
lose[2].text:SetText("Your abilities and talents, rerolled.")
lose[3].text:SetText("Your quests, to do and earn again.")

local keepPanel = Panel(frame, 22 + narrow + TRADE_GAP, TRADE_TOP, narrow, TRADE_HEIGHT, PANEL_FILL,
    { 0.26, 0.4, 0.2, 1 })
local keep = List(keepPanel, "You carry forward", KEEP_COLOR, { TICK, TICK, TICK })
keep[1].text:SetText("All your gear, back on at its level.")
keep[2].text:SetText("Gold and Emberspark.")
keep[3].text:SetText("Professions, mounts and reputation.")

local EARN_X = 22 + 2 * (narrow + TRADE_GAP)
local EARN_WIDTH = WIDTH - 22 - EARN_X
local earn = Panel(frame, EARN_X, TRADE_TOP, EARN_WIDTH, TRADE_HEIGHT, { 0.07, 0.03, 0.01, 0.9 }, PANEL_EDGE)
local earnHead = Text(earn, 14, GOLD, "Fonts\\MORPHEUS.TTF")
earnHead:SetPoint("TOPLEFT", 14, -12)
earnHead:SetText("You earn")

-- Three tiles: Emberspark at once, Titan Souls, and Prestigious.
local TILE_GAP = 7
local tileWidth = math.floor((EARN_WIDTH - 28 - 2 * TILE_GAP) / 3)
local function Tile(index, icon, color, edge)
    local tile = CreateFrame("Frame", nil, earn)
    tile:SetWidth(tileWidth)
    tile:SetHeight(62)
    tile:SetPoint("TOPLEFT", 14 + (index - 1) * (tileWidth + TILE_GAP), -38)
    Box(tile, PANEL_FILL, edge or PANEL_EDGE, true)
    local picture = tile:CreateTexture(nil, "ARTWORK")
    picture:SetTexture(icon)
    picture:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    picture:SetWidth(18)
    picture:SetHeight(18)
    picture:SetPoint("TOP", 0, -7)
    local value = Text(tile, 15, color)
    value:SetPoint("TOP", picture, "BOTTOM", 0, -3)
    local name = Text(tile, 10, SUBTEXT)
    name:SetPoint("TOP", value, "BOTTOM", 0, -2)
    return value, name
end
local sparkValue, sparkName = Tile(1, SPARK_ICON, { 1, 1, 1 })
sparkName:SetText("Emberspark now")
local soulValue, soulName = Tile(2, GetItemIcon(SOUL_ITEM) or "Interface\\Icons\\INV_Potion_93", { 0.12, 1, 0 },
    { 0.17, 0.42, 0.13, 1 })
soulName:SetText("Titan Souls")
local xpValue, xpName = Tile(3, "Interface\\Icons\\Spell_Holy_SurgeOfLight", GOLD)
xpName:SetText("Prestigious XP")

-- The level cap's reward.
local banner = Panel(earn, 14, -110, EARN_WIDTH - 28, 44, BANNER_FILL, BANNER_EDGE)
local bannerGlow = banner:CreateTexture(nil, "BORDER")
bannerGlow:SetTexture(ART .. "HeaderGlow")
bannerGlow:SetBlendMode("ADD")
bannerGlow:SetAllPoints()
local bannerHead = Text(banner, 9, SUBTEXT)
bannerHead:SetPoint("LEFT", 12, 0)
bannerHead:SetWidth(62)
bannerHead:SetJustifyH("LEFT")
local bannerIcon = banner:CreateTexture(nil, "ARTWORK")
bannerIcon:SetTexture(SPARK_ICON)
bannerIcon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
bannerIcon:SetWidth(24)
bannerIcon:SetHeight(24)
bannerIcon:SetPoint("LEFT", 80, 0)
local bannerText = Text(banner, 17, GOLD, "Fonts\\MORPHEUS.TTF")
bannerText:SetPoint("LEFT", bannerIcon, "RIGHT", 8, 0)
local earnNote = Text(earn, 11, { 0.9, 0.86, 0.78 })
earnNote:SetPoint("TOPLEFT", 16, -166)
earnNote:SetWidth(EARN_WIDTH - 32)
earnNote:SetJustifyH("LEFT")
earnNote:SetText("Spend Emberspark at the Keeper's shop: heirlooms, Titan Souls and more.")

-- The prestige button, and where you stand.
local button = CreateFrame("Button", "EmberforgePrestigeButton", frame)
button:SetWidth(180)
button:SetHeight(38)
button:SetPoint("BOTTOMRIGHT", -22, 22)
Box(button, BUTTON_FILL, BUTTON_EDGE)
button:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
local buttonText = Text(button, 17, GOLD, "Fonts\\MORPHEUS.TTF")
buttonText:SetPoint("CENTER", 0, 0)
local status = Text(frame, 12, SUBTEXT)
status:SetPoint("LEFT", frame, "BOTTOMLEFT", 24, 41)
status:SetWidth(WIDTH - 260)
status:SetJustifyH("LEFT")

StaticPopupDialogs["EMBERFORGE_PRESTIGE"] = {
    text = "Return to level 1 as Prestige %s?\n\nYour Wildcard abilities and talents are rerolled, and every quest "
        .. "can be done again. Your gear waits in your bags until you reach its level, and your role is locked "
        .. "until level %s.",
    button1 = ACCEPT,
    button2 = CANCEL,
    OnAccept = function() Send("PRESTIGE") end,
    timeout = 0,
    whileDead = false,
    hideOnEscape = true,
}
button:SetScript("OnClick", function()
    if state.ready then
        StaticPopup_Show("EMBERFORGE_PRESTIGE", tostring(state.rank + 1), tostring(state.maxLevel))
    end
end)

-- The rays breathe, and the bar's leading spark pulses.
local elapsed = 0
frame:SetScript("OnUpdate", function(_, delta)
    elapsed = elapsed + delta
    rays:SetAlpha(0.4 + 0.2 * math.sin(elapsed * 1.6))
    barHead:SetAlpha(0.7 + 0.3 * math.sin(elapsed * 3))
end)

local function Refresh()
    balanceText:SetText(Thousands(state.spark))
    rankText:SetText(tostring(state.rank))
    nameText:SetText(UnitName("player"))
    levelValue:SetText("Level |cffffffff" .. state.level .. "|r of " .. state.maxLevel)
    RefreshBar()
    runValue:SetText(state.onRun and Duration(state.run) or "--")
    fastestValue:SetText(Duration(state.fastest))
    lockText:SetText(state.onRun and ("Role locked until level " .. state.maxLevel)
        or ("Prestiging locks your role until " .. state.maxLevel))
    sparkValue:SetText(Thousands(state.sparkNow))
    soulValue:SetText(state.souls)
    xpValue:SetText("+" .. state.xp .. "%")
    bannerHead:SetText("REACH " .. state.maxLevel .. " AGAIN")
    bannerText:SetText(Thousands(state.sparkMax) .. " Emberspark")
    if state.ready then
        BoxColor(button, BUTTON_FILL, BUTTON_EDGE)
        buttonText:SetTextColor(unpack(GOLD))
        buttonText:SetText("Prestige")
        button:Enable()
        status:SetText("Ready: Prestige " .. (state.rank + 1) .. " awaits.")
    else
        BoxColor(button, OFF_FILL, OFF_EDGE)
        buttonText:SetTextColor(0.5, 0.5, 0.5)
        buttonText:SetText("Prestige at " .. state.maxLevel)
        button:Disable()
        local left = state.maxLevel - state.level
        status:SetText(state.why ~= "" and state.why or (left <= 0 and ("Available at level " .. state.maxLevel .. ".")
            or left == 1 and "1 level to go." or (left .. " levels to go.")))
    end
end

-- The Keeper's shop ------------------------------------------------------------------------------------------------
-- Its goods for Emberspark, a group at a time (Supplies, then the heirlooms), ten to a page; each bought with Buy,
-- confirmed first. The server sends the goods each time it opens (G, I..., V) and the balance after a purchase (G).

local GROUPS = { [0] = "Supplies", "Heirloom Weapons", "Heirloom Armor", "Trinkets & Rings" }
local PAGE = 10
local shopState = { spark = 0, goods = {}, group = 0, page = 1 }

local shop = CreateFrame("Frame", "EmberforgeKeeperShop", UIParent)
shop:SetWidth(WIDTH)
shop:SetHeight(HEIGHT)
shop:SetPoint("CENTER")
shop:SetFrameStrata("HIGH")
shop:SetToplevel(true)
shop:EnableMouse(true)
shop:SetMovable(true)
shop:SetClampedToScreen(true)
shop:RegisterForDrag("LeftButton")
shop:SetScript("OnDragStart", shop.StartMoving)
shop:SetScript("OnDragStop", shop.StopMovingOrSizing)
shop:Hide()
tinsert(UISpecialFrames, "EmberforgeKeeperShop")
local shopBalanceText = Dress(shop, "The Keeper's Goods", WINDOW_FILL, WINDOW_EDGE)

local RefreshShop

-- Left: the groups.
local groupPanel = Panel(shop, 22, -80, 170, 384)
local groupButtons = {}
for group = 0, #GROUPS do
    local button = CreateFrame("Button", nil, groupPanel)
    button:SetWidth(146)
    button:SetHeight(34)
    button:SetPoint("TOP", 0, -12 - group * 40)
    Box(button, OFF_FILL, OFF_EDGE, true)
    button:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
    button.text = Text(button, 13, GOLD, "Fonts\\MORPHEUS.TTF")
    button.text:SetPoint("CENTER", 0, 0)
    button.text:SetText(GROUPS[group])
    button:SetScript("OnClick", function()
        shopState.group, shopState.page = group, 1
        RefreshShop()
    end)
    groupButtons[group] = button
end
local groupNote = Text(groupPanel, 11, { 0.9, 0.86, 0.78 })
groupNote:SetPoint("BOTTOM", 0, 16)
groupNote:SetWidth(146)
groupNote:SetText("Heirlooms grow with you and are kept through every prestige.")

-- Right: the goods, two columns of five.
local goodsPanel = Panel(shop, 200, -80, WIDTH - 222, 384)
local goodsHeading = Text(goodsPanel, 15, GOLD, "Fonts\\MORPHEUS.TTF")
goodsHeading:SetPoint("TOPLEFT", 14, -10)
local CARD_W, CARD_H = math.floor((WIDTH - 222 - 36) / 2), 58
local cards = {}

StaticPopupDialogs["EMBERFORGE_KEEPER_BUY"] = {
    text = "Buy %s for %s Emberspark?",
    button1 = ACCEPT,
    button2 = CANCEL,
    OnAccept = function(_, entry) Send("BUY," .. entry) end,
    timeout = 0,
    whileDead = false,
    hideOnEscape = true,
}

for index = 1, PAGE do
    local column, row = (index - 1) % 2, math.floor((index - 1) / 2)
    local card = CreateFrame("Frame", nil, goodsPanel)
    card:SetWidth(CARD_W)
    card:SetHeight(CARD_H)
    card:SetPoint("TOPLEFT", 12 + column * (CARD_W + 12), -34 - row * (CARD_H + 6))
    Box(card, PANEL_FILL, PANEL_EDGE, true)
    card.icon = CreateFrame("Button", nil, card)
    card.icon:SetWidth(40)
    card.icon:SetHeight(40)
    card.icon:SetPoint("LEFT", 9, 0)
    card.icon.texture = card.icon:CreateTexture(nil, "ARTWORK")
    card.icon.texture:SetAllPoints()
    card.icon.texture:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    card.icon:SetScript("OnEnter", function(self)
        if card.good then
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:SetHyperlink("item:" .. card.good.entry)
            GameTooltip:Show()
        end
    end)
    card.icon:SetScript("OnLeave", function() GameTooltip:Hide() end)
    card.name = Text(card, 12, { 0.9, 0.8, 0.5 })
    card.name:SetPoint("TOPLEFT", card.icon, "TOPRIGHT", 8, -2)
    card.name:SetWidth(CARD_W - 140)
    card.name:SetJustifyH("LEFT")
    card.price = Text(card, 12, { 1, 1, 1 })
    card.price:SetPoint("BOTTOMLEFT", card.icon, "BOTTOMRIGHT", 8, 2)
    card.buy = CreateFrame("Button", nil, card)
    card.buy:SetWidth(70)
    card.buy:SetHeight(28)
    card.buy:SetPoint("RIGHT", -9, 0)
    Box(card.buy, BUTTON_FILL, BUTTON_EDGE, true)
    card.buy:SetHighlightTexture(ART .. "HeaderGlow", "ADD")
    card.buy.text = Text(card.buy, 14, GOLD, "Fonts\\MORPHEUS.TTF")
    card.buy.text:SetPoint("CENTER", 0, 0)
    card.buy.text:SetText("Buy")
    card.buy:SetScript("OnClick", function()
        local good = card.good
        if good and shopState.spark >= good.price then
            StaticPopup_Show("EMBERFORGE_KEEPER_BUY", good.name, Thousands(good.price), good.entry)
        end
    end)
    cards[index] = card
end

local pageText = Text(goodsPanel, 12, SUBTEXT)
pageText:SetPoint("BOTTOM", 0, 14)
local function PageButton(label, step, anchor, x)
    local button = CreateFrame("Button", nil, goodsPanel)
    button:SetWidth(64)
    button:SetHeight(24)
    button:SetPoint(anchor, x, 9)
    Box(button, OFF_FILL, OFF_EDGE, true)
    button.text = Text(button, 12, GOLD)
    button.text:SetPoint("CENTER", 0, 0)
    button.text:SetText(label)
    button:SetScript("OnClick", function()
        shopState.page = shopState.page + step
        RefreshShop()
    end)
    return button
end
local prevPage = PageButton("< Prev", -1, "BOTTOMLEFT", 14)
local nextPage = PageButton("Next >", 1, "BOTTOMRIGHT", -14)

RefreshShop = function()
    shopBalanceText:SetText(Thousands(shopState.spark))
    local list = {}
    for _, good in ipairs(shopState.goods) do
        if good.group == shopState.group then
            list[#list + 1] = good
        end
    end
    local pages = math.max(1, math.ceil(#list / PAGE))
    shopState.page = math.max(1, math.min(shopState.page, pages))
    for group, button in pairs(groupButtons) do
        if group == shopState.group then
            BoxColor(button, BANNER_FILL, BANNER_EDGE)
        else
            BoxColor(button, OFF_FILL, OFF_EDGE)
        end
    end
    goodsHeading:SetText(GROUPS[shopState.group] or "")
    for index, card in ipairs(cards) do
        local good = list[(shopState.page - 1) * PAGE + index]
        card.good = good
        if good then
            card.icon.texture:SetTexture(GetItemIcon(good.entry) or "Interface\\Icons\\INV_Misc_QuestionMark")
            card.name:SetText(good.name)
            card.name:SetTextColor(good.group == 0 and 0.12 or 0.9, good.group == 0 and 1 or 0.8,
                good.group == 0 and 0 or 0.5)
            card.price:SetText("|T" .. SPARK_ICON .. ":13|t " .. Thousands(good.price))
            local affordable = shopState.spark >= good.price
            card.price:SetTextColor(affordable and 1 or 1, affordable and 1 or 0.35, affordable and 1 or 0.3)
            if affordable then
                BoxColor(card.buy, BUTTON_FILL, BUTTON_EDGE)
                card.buy.text:SetTextColor(unpack(GOLD))
                card.buy:Enable()
            else
                BoxColor(card.buy, OFF_FILL, OFF_EDGE)
                card.buy.text:SetTextColor(0.5, 0.5, 0.5)
                card.buy:Disable()
            end
            card:Show()
        else
            card:Hide()
        end
    end
    pageText:SetText(pages > 1 and ("Page " .. shopState.page .. " of " .. pages) or "")
    if shopState.page > 1 then prevPage:Show() else prevPage:Hide() end
    if shopState.page < pages then nextPage:Show() else nextPage:Hide() end
end

EmberforgeKeeperShop_State = shopState     -- for tests

local function OnServerMessage(message)
    local kind = message:sub(1, 1)
    if kind == "S" then
        local fields = {}
        local rest = message:sub(3)
        for _ = 1, 13 do
            local value, after = rest:match("^([^,]*),?(.*)$")
            fields[#fields + 1] = value
            rest = after
        end
        state.rank, state.level, state.maxLevel = tonumber(fields[1]) or 0, tonumber(fields[2]) or 1,
            tonumber(fields[3]) or 60
        state.spark, state.onRun = tonumber(fields[4]) or 0, fields[5] == "1"
        state.run, state.fastest, state.ready = tonumber(fields[6]) or 0, tonumber(fields[7]) or 0, fields[8] == "1"
        state.sparkNow, state.sparkMax = tonumber(fields[9]) or 0, tonumber(fields[10]) or 0
        state.souls, state.xp = tonumber(fields[11]) or 0, tonumber(fields[12]) or 0
        state.why = rest ~= "" and (fields[13] .. "," .. rest) or (fields[13] or "")
        Refresh()
    elseif kind == "O" then
        Refresh()
        shop:Hide()
        frame:Show()
    elseif kind == "G" then
        shopState.spark = tonumber(message:sub(3)) or 0
        if shop:IsShown() then
            RefreshShop()
        end
    elseif kind == "I" then
        local entry, group, price, name = message:match("^I,(%d+),(%d+),(%d+),(.*)$")
        if entry then
            if shopState.collecting then
                shopState.goods, shopState.collecting = {}, false
            end
            table.insert(shopState.goods, { entry = tonumber(entry), group = tonumber(group), price = tonumber(price),
                name = name })
        end
    elseif kind == "V" then
        shopState.collecting = true                 -- the next list replaces this one
        frame:Hide()
        RefreshShop()
        shop:Show()
    elseif kind == "C" then
        StaticPopup_Hide("EMBERFORGE_PRESTIGE")
        frame:Hide()
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_XP_UPDATE")
events:RegisterEvent("PLAYER_LEVEL_UP")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and sender == UnitName("player") then
            OnServerMessage(message)
        end
    elseif frame:IsShown() then
        if event == "PLAYER_LEVEL_UP" then
            state.level = tonumber(prefix) or state.level
        end
        Refresh()
    end
end)

EmberforgePrestige_State = state     -- for tests
