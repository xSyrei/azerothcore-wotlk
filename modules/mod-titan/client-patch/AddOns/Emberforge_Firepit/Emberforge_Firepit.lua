-- Emberforge Firepit: the Firepit's queue (a tab of the group finder, beside Dungeons and Player vs. Player: see
-- Emberforge_Journal/MicroMenu.lua) with a page for each tier (Tier I, the Arena, waves 1 to 105; Tier II, the Depths,
-- 106 to 210) and the tier's leaderboards (runs, every Hero of each named), the wave tracker on the right during a run
-- (the tier, the wave, its time on a bar, the pips to the next boss, enemies alive, Heroes standing, the enemy forces,
-- your best, the run's news), and the recap when the run ends: the run in big numbers, who stood out, and a row for
-- each Hero, sortable by any column, with a button that shares the result in group chat. /firepit opens the last recap
-- again. Inside the Firepit, the minimap's dungeon finder eye shows, as in any dungeon: its menu takes you out; and the
-- Firepit's music plays (PressurePoint.mp3, over the zone's).
--
-- The server (mod-titan, src/firepit.cpp) talks in addon whispers to the player, prefix EFFP:
--   X,<affix name>,... the world affixes active now
--   F,<bosses>,<tanks>,<melee>,<ranged>,<casters>,<healers>,<queued>,<badges>: the Enemy Forces
--   H,<wave>,<sec left>,<enemies alive>,<boss wave 0|1>,<Heroes standing>,<Heroes in the run>,<countdown sec>,
--     <Pressure stacks (5% more enemy damage each)>,<the field's cap>,<reinforcements waiting>,
--     <Marked for Carnage: sec left, 0 none>
--   PB,<your best wave in the run's bracket>   as you come in: the tracker's "Best" line
--   RUN,<wave reached>,<sec survived>,<group size>,<kills>,<monster health %>,<start wave>
--   P,<name>,<level>,<peak wave>,<enemies at peak>,<most enemies>,<damage>,<healing>,<taken>,<kills>,<boss kills>,
--     <biggest hit>,<biggest hit taken>,<deaths>,<wave fallen on>,<times resurrected>,<spoils>,<killer>
--   END   the results are complete: show them
--   A,<text>,<urgent 0|1>   the run's news, on the wave tracker    INTRO   you arrived: the Firepit's title
--   OPEN  open the queue (the Firepit Keeper sent you)
--   S,<best solo>,<duo>,<trio>,<group>,<in a proposal 0|1>,<level it opens at>,<latest start wave>   (each best split
--     between the tiers here: up to 105 the Arena's, past it the Depths')
--   BS,<tier>,<bracket>   a leaderboard: B,<rank>,<wave>,<cleared 0|1>,<seconds>,<legacy 0|1>,<run date>,<group size>,
--     <names a:b:c> a run ... BM,<the same>: your best run (rank 0: unranked) ... BE
--   QP,<leader>,<Heroes>,<sec>,<start wave>[,<what>]   your group's leader queued: accept or decline (with <what>:
--     not the Firepit but that, e.g. .fpraid's test raid, on its own popup)
--   QA,<name>,<0 waiting|1 accepted|2 declined>    QC,<why>   the queue ended    QG   everyone accepted: going in
-- To the server: STATE, QUEUE[,<start wave>] (alone: straight in; a leader: the group is asked), ACCEPT, DECLINE,
-- LEAVE, EXIT (the eye's Teleport out: home, where you came in from), BOARD,<tier>,<bracket> (a leaderboard).

local PREFIX = "EFFP"
local GOLD = { 1, 0.82, 0 }
local EMBER = { 1, 0.5, 0.15 }
local HUD_TIMEOUT = 4          -- sec without news: the run is over, the bar goes
local GROUP_HEALTH, GROUP_COUNT = 0.4, 0.2     -- src/firepit.cpp: each Hero past the first
local MOST_HEROES = 10
local ICON = "Interface\\Icons\\Spell_Fire_Burnout"
local READY = "Interface\\RaidFrame\\ReadyCheck-Ready"
local WAITING = "Interface\\RaidFrame\\ReadyCheck-Waiting"
local NOT_READY = "Interface\\RaidFrame\\ReadyCheck-NotReady"

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

EmberforgeFirepitLast = EmberforgeFirepitLast or nil

local function Thousands(value)
    local text = tostring(math.floor(value or 0))
    while true do
        local done
        text, done = text:gsub("^(%d+)(%d%d%d)", "%1,%2")
        if done == 0 then
            return text
        end
    end
end

-- 1234567 -> "1.23M", 12345 -> "12.3K"
local function Short(value)
    value = tonumber(value) or 0
    if value >= 1000000 then
        return string.format("%.2fM", value / 1000000)
    elseif value >= 10000 then
        return string.format("%.1fK", value / 1000)
    end
    return Thousands(value)
end

local function Clock(seconds)
    seconds = math.max(0, tonumber(seconds) or 0)
    return string.format("%d:%02d", math.floor(seconds / 60), seconds % 60)
end

local function Split(text)
    local fields = {}
    for field in string.gmatch(text .. ",", "([^,]*),") do
        fields[#fields + 1] = field
    end
    return fields
end

-- The look the three windows share: the painting of the ring, a dark veil, thin bronze lines, cream capitals, ember.
local ART = "Interface\\AddOns\\Emberforge_Firepit\\Art\\"
-- The Enemy Forces tracker's icons, in the server's order (src/firepit.cpp LookOf): boss, tank, melee, ranged,
-- caster, healer.
local ROLE_ICONS = { "RoleBoss", "RoleTank", "RoleMelee", "RoleRanged", "RoleCaster", "RoleHealer" }
local FONT = "Fonts\\FRIZQT__.TTF"
local CREAM, PALE, BODY = { 0.98, 0.88, 0.72 }, { 0.84, 0.76, 0.66 }, { 0.98, 0.95, 0.9 }
local BRONZE, EMBER_LINE = { 0.55, 0.41, 0.3 }, { 1, 0.5, 0.16 }

local function Label(parent, size, color, layer)
    local text = parent:CreateFontString(nil, layer or "OVERLAY", "GameFontNormal")
    text:SetFont(FONT, size)
    text:SetTextColor(color[1], color[2], color[3])
    text:SetShadowOffset(1, -1)
    text:SetShadowColor(0, 0, 0, 0.9)
    return text
end

-- A thin line: bronze, or ember fading out to the right.
local function Line(parent, x, y, width, height, ember)
    local line = parent:CreateTexture(nil, "ARTWORK")
    line:SetPoint("TOPLEFT", x, -y)
    line:SetWidth(width)
    line:SetHeight(height or 1)
    line:SetTexture(1, 1, 1, 1)
    local color = ember and EMBER_LINE or BRONZE
    if line.SetGradientAlpha then
        line:SetGradientAlpha("HORIZONTAL", color[1], color[2], color[3], ember and 1 or 0.75, color[1], color[2],
            color[3], ember and 0 or 0.75)
    end
    return line
end

-- The painting under its veil, a bronze edge all round.
local function Dress(frame, veil)
    frame.art = frame:CreateTexture(nil, "BACKGROUND")
    frame.art:SetAllPoints()
    frame.art:SetTexture(ART .. "Background")
    frame.veil = frame:CreateTexture(nil, "BORDER")
    frame.veil:SetAllPoints()
    frame.veil:SetTexture(0.04, 0.02, 0.015, veil)
    for _, edge in ipairs({ { "TOPLEFT", "TOPRIGHT", true }, { "BOTTOMLEFT", "BOTTOMRIGHT", true },
        { "TOPLEFT", "BOTTOMLEFT", false }, { "TOPRIGHT", "BOTTOMRIGHT", false } }) do
        local line = frame:CreateTexture(nil, "ARTWORK")
        line:SetTexture(BRONZE[1], BRONZE[2], BRONZE[3], 0.9)
        line:SetPoint(edge[1])
        line:SetPoint(edge[2])
        if edge[3] then
            line:SetHeight(1)
        else
            line:SetWidth(1)
        end
    end
end

local function Movable(frame)
    frame:EnableMouse(true)
    frame:SetMovable(true)
    frame:SetClampedToScreen(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", frame.StartMoving)
    frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
end

-- The tiers: the Arena (Tier I, waves 1 to 105) and, past its floor, the Depths (Tier II, 106 to 210).
-- src/firepit.cpp's cadence: a boss every 5th wave; a major at 45, 60, 75, 90 and 105 (IsCarnage, MajorAt), then every
-- 10th from 120, the nine in turn (MAJOR_CYCLE: Onyxia first, at 105).
local DESCENT_WAVE = 105
local BOSS_EVERY = 5
local CRIMSON = { 1, 0.29, 0.23 }
local MAJORS = { [45] = "the Ashfleet Captain", [60] = "the Ironbound Colossus", [75] = "the Cinder Matron",
    [90] = "the Forgewarden", [105] = "Onyxia" }
local MAJOR_CYCLE = { "Onyxia", "Lord Marrowgar", "Heigan the Unclean", "Ignis the Furnace Master",
    "the Firepit Champion", "the Ashfleet Captain", "the Ironbound Colossus", "the Cinder Matron", "the Forgewarden" }

local function TierOf(wave)
    return (tonumber(wave) or 0) > DESCENT_WAVE and 2 or 1
end

local function IsMajor(wave)
    return MAJORS[wave] ~= nil or (wave >= 120 and wave % 10 == 0)
end

local function MajorName(wave)
    if MAJORS[wave] then
        return MAJORS[wave]
    end
    if wave >= 120 and wave % 10 == 0 then
        return MAJOR_CYCLE[(1 + (wave - 120) / 10) % #MAJOR_CYCLE + 1]
    end
end

-- The first major past a wave, and its name.
local function NextMajor(wave)
    local next = math.max(wave + 1, 1)
    while not IsMajor(next) do
        next = next + 1
    end
    return next, MajorName(next)
end

-- A tier's colour: ember above, crimson in the Depths.
local function TierColor(tier)
    return tier == 2 and CRIMSON or EMBER_LINE
end

-- A line's colour again (Line's gradient), for the tier.
local function Tint(line, color, alpha)
    if line.SetGradientAlpha then
        line:SetGradientAlpha("HORIZONTAL", color[1], color[2], color[3], alpha or 1, color[1], color[2], color[3], 0)
    end
end

-- A box with a thin edge: a tab, the tracker's chip.
local function Edged(frame, edge)
    frame.fill = frame:CreateTexture(nil, "BACKGROUND")
    frame.fill:SetAllPoints()
    frame.edges = {}
    for _, side in ipairs({ { "TOPLEFT", "TOPRIGHT", true }, { "BOTTOMLEFT", "BOTTOMRIGHT", true },
        { "TOPLEFT", "BOTTOMLEFT", false }, { "TOPRIGHT", "BOTTOMRIGHT", false } }) do
        local line = frame:CreateTexture(nil, "BORDER")
        line:SetPoint(side[1])
        line:SetPoint(side[2])
        if side[3] then
            line:SetHeight(1)
        else
            line:SetWidth(1)
        end
        frame.edges[#frame.edges + 1] = line
    end
    function frame:SetEdge(r, g, b, a)
        for _, line in ipairs(self.edges) do
            line:SetTexture(r, g, b, a)
        end
    end
    frame:SetEdge(edge[1], edge[2], edge[3], edge[4] or 0.9)
end

-- The wave tracker ------------------------------------------------------------------------------------------------
-- On the right, under the minimap (as a dungeon's objectives): the tier on a chip (crimson in the Depths), the wave
-- and its time running out on a bar, five pips to the next boss, the enemies alive and the Heroes standing, the enemy
-- forces by kind (each its icon and count), your best for the tier and how far off it is, the run's news, the
-- affixes. Drawn large, on the Firepit's painting; drag it anywhere, /firepit scale to size it.

local HUD_W, HUD_H, HUD_PAD = 320, 310, 16
local SCALE_DEFAULT, SCALE_MIN, SCALE_MAX = 1, 0.6, 2
local RESULTS_SCALE = 1.2                       -- the recap: a window of its own, as the queue's
local FORCE_ICON = 20                           -- the enemy forces' kind icons
local PIP_W, PIP_H, PIP_GAP = 30, 5, 4          -- the pips to the next boss

local ApplyScale
local hud = CreateFrame("Frame", "EmberforgeFirepitHud", UIParent)
hud:SetWidth(HUD_W)
hud:SetHeight(HUD_H)
hud:SetPoint("TOPRIGHT", UIParent, "TOPRIGHT", -24, -250)
hud:SetFrameStrata("MEDIUM")
Movable(hud)
hud:Hide()
Dress(hud, 0.74)
-- The glow along the top, under the header: the tier's colour.
hud.glow = hud:CreateTexture(nil, "ARTWORK")
hud.glow:SetPoint("TOPLEFT", 1, -1)
hud.glow:SetPoint("TOPRIGHT", -1, -1)
hud.glow:SetHeight(44)
hud.glow:SetTexture(1, 1, 1, 1)

hud.title = Label(hud, 15, CREAM)
hud.title:SetPoint("TOPLEFT", HUD_PAD, -15)
hud.title:SetText("THE FIREPIT")
-- The tier chip, top right.
hud.chip = CreateFrame("Frame", nil, hud)
hud.chip:SetHeight(17)
hud.chip:SetPoint("TOPRIGHT", -HUD_PAD, -13)
Edged(hud.chip, { 0.84, 0.67, 0.43 })
hud.chip.label = Label(hud.chip, 9, CREAM)
hud.chip.label:SetPoint("CENTER", 0, 0)
hud.line = Line(hud, HUD_PAD, 42, HUD_W - HUD_PAD * 2, 2, true)

hud.wave = Label(hud, 32, BODY)
hud.wave:SetPoint("TOPLEFT", HUD_PAD, -50)
hud.timer = Label(hud, 24, CREAM)
hud.timer:SetPoint("TOPRIGHT", -HUD_PAD, -58)

hud.bar = CreateFrame("StatusBar", nil, hud)
hud.bar:SetPoint("TOPLEFT", HUD_PAD, -94)
hud.bar:SetWidth(HUD_W - HUD_PAD * 2)
hud.bar:SetHeight(14)
hud.bar:SetStatusBarTexture("Interface\\TargetingFrame\\UI-StatusBar")
hud.bar:SetStatusBarColor(1, 0.45, 0.12)
hud.bar:SetMinMaxValues(0, 60)
hud.bar.back = hud.bar:CreateTexture(nil, "BACKGROUND")
hud.bar.back:SetAllPoints()
hud.bar.back:SetTexture(0, 0, 0, 0.7)
for _, edge in ipairs({ { "TOPLEFT", "TOPRIGHT", true }, { "BOTTOMLEFT", "BOTTOMRIGHT", true },
    { "TOPLEFT", "BOTTOMLEFT", false }, { "TOPRIGHT", "BOTTOMRIGHT", false } }) do
    local line = hud.bar:CreateTexture(nil, "OVERLAY")
    line:SetTexture(BRONZE[1], BRONZE[2], BRONZE[3], 0.9)
    line:SetPoint(edge[1])
    line:SetPoint(edge[2])
    if edge[3] then
        line:SetHeight(1)
    else
        line:SetWidth(1)
    end
end

-- Five pips, a wave each: the waves of this boss's five gone by, the last (the boss's own) outlined until it comes.
hud.pips = {}
for i = 1, BOSS_EVERY do
    local pip = hud:CreateTexture(nil, "ARTWORK")
    pip:SetWidth(PIP_W)
    pip:SetHeight(PIP_H)
    pip:SetPoint("TOPLEFT", HUD_PAD + (i - 1) * (PIP_W + PIP_GAP), -117)
    pip:SetTexture(1, 1, 1, 0.14)
    hud.pips[i] = pip
end
-- The boss line beside them: the waves to the next boss (or a major), Pressure, Marked for Carnage.
hud.boss = Label(hud, 12, { 1, 0.42, 0.31 })
hud.boss:SetPoint("TOPRIGHT", -HUD_PAD, -113)

local function Row(y, name)
    local label = Label(hud, 15, PALE)
    label:SetPoint("TOPLEFT", HUD_PAD, -y)
    label:SetText(name)
    local value = Label(hud, 18, BODY)
    value:SetPoint("TOPRIGHT", -HUD_PAD, -(y - 2))
    return value
end
hud.enemies = Row(132, "Enemies")
hud.standing = Row(156, "Heroes standing")
Line(hud, HUD_PAD, 181, HUD_W - HUD_PAD * 2, 1)
-- The Enemy Forces (F): each kind's icon and count, the reinforcements and the priority badges after them.
hud.forces = Label(hud, 14, BODY)
hud.forces:SetPoint("TOPLEFT", HUD_PAD, -190)
hud.forces:SetWidth(HUD_W - HUD_PAD * 2)
hud.forces:SetJustifyH("LEFT")
hud.forces:SetText("")
-- Under them: the reinforcements queued and the priority badges.
hud.extra = Label(hud, 11, { 1, 0.82, 0.38 })
hud.extra:SetPoint("TOPLEFT", HUD_PAD, -211)
hud.extra:SetWidth(HUD_W - HUD_PAD * 2)
hud.extra:SetJustifyH("LEFT")
hud.extra:SetText("")
-- Your best for the tier (PB), and how far off it is.
hud.best = Label(hud, 12, { 1, 0.69, 0.44 })
hud.best:SetPoint("TOPLEFT", HUD_PAD, -226)
hud.best:SetText("")
-- The run's news (A).
hud.event = Label(hud, 13, { 1, 0.62, 0.3 })
hud.event:SetPoint("TOPLEFT", HUD_PAD, -244)
hud.event:SetWidth(HUD_W - HUD_PAD * 2)
hud.event:SetJustifyH("LEFT")
-- The world affixes active now (X), at the bottom: each one's icon (the Affix Compendium's, Interface\Icons\
-- Firepit_Affix_*), what it does on hover, and their names beside them.
local AFFIX_TEXTS = {
    ["Molten Ground"] = "Every 20 sec a Hero is marked; 3 sec later a lava pool forms where they stand, burning for "
        .. "20 sec. Drop it at the edge.",
    ["Inferno"] = "Every 30 sec a firestorm crosses the arena along a marked path. Touching it burns and knocks you "
        .. "aside.",
    ["Vengeful"] = "Every enemy you kill sends an untargetable ghost after you at half speed. Outrun it: it hits "
        .. "for 20% of your health if it reaches you, and fades after 15 sec. At most 5 at once until wave 105.",
    ["Burning Trail"] = "Every 24 sec a Hero scorches the ground under them for 8 sec. It burns until the wave ends.",
    ["Necrotic"] = "Enemies' melee attacks stack a poison: 2% less healing received a stack, 50% at most.",
    ["Fortified"] = "The wave's enemies, but its bosses, have 25% more health.",
    ["Blazing Winds"] = "Every 40 sec a burning wind takes 8% of every Hero's health each second for 8 sec.",
    ["Eruption"] = "Every 30 sec a quarter of the ring erupts and burns for 15 sec. Get out of it.",
    ["Stampede"] = "Every 28 sec a gate rattles and a war beast charges down its marked lane 5 sec later.",
    ["Falling Debris"] = "Every 26 sec burning wreckage crashes down in marked circles, leaving rubble for 15 sec "
        .. "that blocks movement and sight.",
    ["Ashen Winds"] = "Every 35 sec embers show a gust's way; 5 sec later it drives everyone across the arena for "
        .. "6 sec.",
    ["Rupture"] = "Every 32 sec three sections of the floor crack and erupt in turn, 3 sec apart, throwing Heroes "
        .. "into the air. Only the next section to erupt is marked.",
    ["Marked for Destruction"] = "Every 30 sec a large circle under a Hero detonates 5 sec later, its damage "
        .. "shared among everyone in it. Empty, it hits everyone.",
    ["Soul Tethers"] = "Every 25 sec two Heroes are tethered for 8 sec, both burning while more than 10 yards apart.",
    ["Flame Jets"] = "Every 22 sec vents on the wall glow, then shoot streams of flame toward the middle for 6 sec.",
    ["Shattered Ground"] = "Every 26 sec a large area cracks, then collapses into a burning crater for 15 sec, "
        .. "slowing those caught.",
}
local AFFIX_ICON, AFFIX_GAP, AFFIXES_SHOWN = 24, 4, 4
hud.affixIcons = {}
for i = 1, AFFIXES_SHOWN do
    local icon = CreateFrame("Frame", nil, hud)
    icon:SetWidth(AFFIX_ICON)
    icon:SetHeight(AFFIX_ICON)
    icon:SetPoint("BOTTOMLEFT", HUD_PAD + (i - 1) * (AFFIX_ICON + AFFIX_GAP), 10)
    icon.texture = icon:CreateTexture(nil, "ARTWORK")
    icon.texture:SetAllPoints()
    icon.texture:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    icon:EnableMouse(true)
    icon:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:AddLine(self.affix or "", EMBER[1], EMBER[2], EMBER[3])
        GameTooltip:AddLine(AFFIX_TEXTS[self.affix] or "", 1, 1, 1, true)
        GameTooltip:Show()
    end)
    icon:SetScript("OnLeave", function() GameTooltip:Hide() end)
    icon:Hide()
    hud.affixIcons[i] = icon
end
hud.affixes = Label(hud, 11, { 1, 0.78, 0.45 })
hud.affixes:SetJustifyH("LEFT")
hud.affixes:SetText("")

-- The affixes active now: their icons (four at most), their names beside them.
local function ShowAffixes(names)
    for i, icon in ipairs(hud.affixIcons) do
        local affix = names[i]
        icon.affix = affix
        if affix then
            icon.texture:SetTexture("Interface\\Icons\\Firepit_Affix_" .. affix:gsub(" ", "_"))
            icon:Show()
        else
            icon:Hide()
        end
    end
    local shown = math.min(#names, AFFIXES_SHOWN)
    local left = HUD_PAD + shown * (AFFIX_ICON + AFFIX_GAP) + (shown > 0 and 2 or 0)
    hud.affixes:ClearAllPoints()
    hud.affixes:SetPoint("BOTTOMLEFT", left, 10)
    hud.affixes:SetWidth(HUD_W - HUD_PAD - left)
    hud.affixes:SetHeight(AFFIX_ICON)
    hud.affixes:SetText(table.concat(names, ", "))
end

local hudState = { seen = 0, left = 0, eventAt = 0, best = 0, tier = 1, depths = false }

-- The tracker in a tier's colours: the chip, the glow, the header line, the pips, the bar.
local function HudTier(tier)
    hudState.tier = tier
    local color = TierColor(tier)
    hud.chip.label:SetText(tier == 2 and "TIER II · THE DEPTHS" or "TIER I · THE ARENA")
    hud.chip:SetWidth(math.max(60, (hud.chip.label.GetStringWidth and hud.chip.label:GetStringWidth() or 110) + 12))
    if tier == 2 then
        hud.chip.fill:SetTexture(0.31, 0.04, 0.05, 0.8)
        hud.chip:SetEdge(0.88, 0.35, 0.35, 0.95)
        hud.bar:SetStatusBarColor(0.85, 0.16, 0.14)
    else
        hud.chip.fill:SetTexture(0.24, 0.1, 0.05, 0.7)
        hud.chip:SetEdge(0.84, 0.67, 0.43, 0.95)
        hud.bar:SetStatusBarColor(1, 0.45, 0.12)
    end
    if hud.glow.SetGradientAlpha then
        hud.glow:SetGradientAlpha("VERTICAL", color[1], color[2] * 0.8, color[3], 0, color[1], color[2] * 0.8,
            color[3], tier == 2 and 0.28 or 0.22)
    end
    Tint(hud.line, color)
end

-- The five pips: this boss's waves gone by (the wave you are on counted), lit in the tier's colour; and the line
-- beside them, the waves to the boss (a major's said so).
local function HudPips(wave)
    local color = TierColor(TierOf(wave))
    local done = wave > 0 and ((wave - 1) % BOSS_EVERY + 1) or 0
    local boss = wave + (BOSS_EVERY - wave % BOSS_EVERY) % BOSS_EVERY
    for i, pip in ipairs(hud.pips) do
        if i <= done then
            pip:SetTexture(color[1], color[2] * 1.2, color[3], 1)
        elseif i == BOSS_EVERY then
            pip:SetTexture(1, 0.35, 0.25, 0.45)
        else
            pip:SetTexture(1, 1, 1, 0.14)
        end
    end
    local kind = IsMajor(boss) and "MAJOR" or "BOSS"
    local left = boss - wave
    return left == 0 and (kind .. " WAVE") or (kind .. " IN " .. left)
end

-- Your best for the tier (PB: your best in this run's bracket) against the wave you are on.
local function HudBest(wave)
    local tier = TierOf(wave)
    local best = hudState.best or 0
    if tier == 1 then
        if best >= DESCENT_WAVE then
            hud.best:SetText("Best 105 · cleared")
        elseif best == 0 then
            hud.best:SetText("No best yet: this run sets it")
        elseif wave > best then
            hud.best:SetText("Past your best (wave " .. best .. ")")
        else
            hud.best:SetText("Best " .. best .. " · " .. (best - wave) .. " to go")
        end
    elseif best <= DESCENT_WAVE then
        hud.best:SetText("Your first time in the Depths")
    elseif wave > best then
        hud.best:SetText("Past your best (wave " .. best .. ")")
    else
        hud.best:SetText("Best " .. best .. " · " .. (best - wave) .. " to go")
    end
end

local function ShowHud(fields)
    local wave, left, alive = tonumber(fields[2]) or 0, tonumber(fields[3]) or 0, tonumber(fields[4]) or 0
    local standing, total, countdown = tonumber(fields[6]) or 0, tonumber(fields[7]) or 0, tonumber(fields[8]) or 0
    local pressure, cap, waiting = tonumber(fields[9]) or 0, tonumber(fields[10]) or 0, tonumber(fields[11]) or 0
    local carnage = tonumber(fields[12]) or 0
    local tier = (wave > DESCENT_WAVE or (wave == 0 and hudState.depths)) and 2 or 1
    HudTier(tier)
    if wave > 0 then
        EmberforgeFirepitTier = tier            -- the queue opens on the tier last played
    end
    if countdown > 0 or wave == 0 then
        hud.wave:SetText("Get ready")
        hud.timer:SetText(Clock(countdown))
        hud.bar:SetMinMaxValues(0, 10)
        hud.bar:SetValue(countdown)
        hud.boss:SetText("")
        HudPips(0)
    else
        hud.wave:SetText("Wave " .. wave)
        hud.timer:SetText(Clock(left))
        hud.bar:SetMinMaxValues(0, 75)
        hud.bar:SetValue(left)
        hud.boss:SetText(HudPips(wave))         -- fields[5], the boss wave flag: every 5th, as the pips count
    end
    HudBest(wave)
    -- Pressure (the field full too long): its stacks in red over the boss line; at the cap, the count shows it and
    -- the reinforcements waiting.
    if pressure > 0 then
        hud.boss:SetText("|cffff3b30PRESSURE +" .. (pressure * 5) .. "%|r")
    end
    -- Marked for Carnage: the boss's deadline, over everything else.
    if carnage > 0 then
        hud.boss:SetText("|cffff3b30CARNAGE " .. Clock(carnage) .. "|r")
    end
    if cap > 0 and alive >= cap * 0.75 then
        hud.enemies:SetText("|cffff3b30" .. alive .. "|r / " .. cap .. (waiting > 0 and (" +" .. waiting) or ""))
    else
        hud.enemies:SetText(alive > 0 and ("|cffff6a4a" .. alive .. "|r") or "0")
    end
    hud.standing:SetText(string.format("|cff7ee07a%d|r / %d", standing, total))
    hudState.seen = GetTime()
    hudState.left = left
    hud:Show()
end

-- The Enemy Forces (F,<bosses>,<tanks>,<melee>,<ranged>,<casters>,<healers>,<queued>,<badges>): every kind its icon
-- (a skull, a shield, a sword, a bow, a wand, a cross; Art/Role*.tga) and count, a kind with none greyed.
local function ShowForces(fields)
    local parts = {}
    for i, icon in ipairs(ROLE_ICONS) do
        local count = tonumber(fields[i + 1]) or 0
        parts[#parts + 1] = "|T" .. ART .. icon .. ":" .. FORCE_ICON .. ":" .. FORCE_ICON .. ":0:-2|t"
            .. (count > 0 and count or ("|cff7f7466" .. count .. "|r"))
    end
    hud.forces:SetText(table.concat(parts, "  "))
    local queued, extra = tonumber(fields[8]) or 0, {}
    if queued > 0 then
        local total = 0
        for i = 2, #ROLE_ICONS + 1 do
            total = total + (tonumber(fields[i]) or 0)
        end
        extra[1] = (total == 0 and "INCOMING " or "Queued ") .. queued
    end
    if (fields[9] or "") ~= "" then
        extra[#extra + 1] = "|cffff6a4a[" .. fields[9] .. "]|r"
    end
    hud.extra:SetText(table.concat(extra, "  "))
end

-- The run's news (A,<text>,<urgent 0|1>): on the tracker, a boss's in red with the raid warning's sound.
local function HudNews(text, urgent)
    hud.event:SetText(text)
    hud.event:SetTextColor(urgent and 1 or 1, urgent and 0.32 or 0.62, urgent and 0.24 or 0.3)
    hudState.eventAt = GetTime()
    if urgent and PlaySound then
        PlaySound("RaidWarning")
    end
end

hud:SetScript("OnUpdate", function(self)
    if GetTime() - hudState.seen > HUD_TIMEOUT then
        self:Hide()
    elseif hudState.eventAt > 0 and GetTime() - hudState.eventAt > 10 then
        self.event:SetText("")
        hudState.eventAt = 0
    end
end)
HudTier(1)

-- The way in: the Firepit's own title as you arrive (fades in, holds, fades out), over the middle of the screen.
local intro = CreateFrame("Frame", "EmberforgeFirepitIntro", UIParent)
intro:SetWidth(600)
intro:SetHeight(90)
intro:SetPoint("CENTER", UIParent, "CENTER", 0, 120)
intro:SetFrameStrata("HIGH")
intro:Hide()
intro.title = Label(intro, 36, CREAM)
intro.title:SetPoint("TOP", 0, 0)
intro.title:SetText("THE FIREPIT")
intro.line = intro:CreateTexture(nil, "ARTWORK")
intro.line:SetTexture(1, 1, 1, 1)
intro.line:SetPoint("TOP", 0, -46)
intro.line:SetWidth(300)
intro.line:SetHeight(2)
if intro.line.SetGradientAlpha then
    intro.line:SetGradientAlpha("HORIZONTAL", 1, 0.5, 0.16, 0, 1, 0.5, 0.16, 1)
end
intro.glow = intro:CreateTexture(nil, "ARTWORK")
intro.glow:SetTexture(1, 1, 1, 1)
intro.glow:SetPoint("LEFT", intro.line, "RIGHT")
intro.glow:SetWidth(300)
intro.glow:SetHeight(2)
if intro.glow.SetGradientAlpha then
    intro.glow:SetGradientAlpha("HORIZONTAL", 1, 0.5, 0.16, 1, 1, 0.5, 0.16, 0)
end
intro.line:ClearAllPoints()
intro.line:SetPoint("TOPRIGHT", intro, "TOP", 0, -46)
intro.subtitle = Label(intro, 13, PALE)
intro.subtitle:SetPoint("TOP", 0, -56)
intro.subtitle:SetText("The Arena burns. Hold as long as you can.")
local INTRO_IN, INTRO_HOLD, INTRO_OUT = 0.6, 3.6, 1.2
intro:SetScript("OnUpdate", function(self)
    local t = GetTime() - (self.started or 0)
    local alpha = t < INTRO_IN and t / INTRO_IN or t < INTRO_IN + INTRO_HOLD and 1
        or 1 - (t - INTRO_IN - INTRO_HOLD) / INTRO_OUT
    if alpha <= 0 then
        self:Hide()
    else
        self:SetAlpha(alpha)
    end
end)

local function ShowIntro()
    intro.started = GetTime()
    intro:SetAlpha(0)
    intro:Show()
end

-- The recap ------------------------------------------------------------------------------------------------------
-- When the run ends: the run in big numbers along the top, who stood out, then a row a Hero (sortable by any
-- column; the best in each lit in ember, your own row in gold), and Share.

-- The columns: header, the record's field, a formatter, width, the tooltip that explains it, best is the most.
local COLUMNS = {
    { "HERO", "name", nil, 110, "The Hero and their level." },
    { "PEAK", "peak", nil, 40, "The last wave they stood in.", true },
    { "FOES", "peakAlive", nil, 40, "The most enemies alive during their peak wave.", true },
    { "MOST", "mostAlive", nil, 40, "The most enemies alive at once while they stood.", true },
    { "DAMAGE", "damage", Short, 60, "Damage done (pets included).", true },
    { "HEALING", "healing", Short, 60, "Healing done.", true },
    { "TAKEN", "taken", Short, 60, "Damage taken." },
    { "KILLS", "kills", nil, 38, "Killing blows (pets included).", true },
    { "BOSS", "bossKills", nil, 34, "Killing blows on bosses.", true },
    { "BIG HIT", "hit", Short, 52, "Their biggest hit.", true },
    { "HIT TAKEN", "hitTaken", Short, 58, "The biggest hit they took." },
    { "FELL", "fell", nil, 50, "Times they fell, and the wave of the last." },
    { "REZ", "rezzes", nil, 30, "Times they were brought back during the run." },
    { "SPOILS", "loot", nil, 42, "Pieces of gear won (one every 15 waves, every 10 in the Depths).", true },
    { "FELLED BY", "killer", nil, 100, "What dealt the last blow." },
}
local RESULTS_W, RESULTS_H = 860, 470
local ROW_HEIGHT, MAX_ROWS, TABLE_X, TABLE_Y = 22, 10, 26, 186

local results = CreateFrame("Frame", "EmberforgeFirepitResults", UIParent)
results:SetWidth(RESULTS_W)
results:SetHeight(RESULTS_H)
results:SetPoint("CENTER", 0, 30)
results:SetFrameStrata("DIALOG")
results:SetToplevel(true)
Movable(results)
Dress(results, 0.82)
results:Hide()
tinsert(UISpecialFrames, "EmberforgeFirepitResults")

results.title = Label(results, 20, CREAM)
results.title:SetPoint("TOPLEFT", 26, -16)
results.title:SetText("THE FIREPIT")
local bar = results:CreateTexture(nil, "ARTWORK")
bar:SetTexture(BRONZE[1], BRONZE[2], BRONZE[3], 0.9)
bar:SetPoint("TOPLEFT", 168, -18)
bar:SetWidth(1)
bar:SetHeight(16)
results.subtitle = Label(results, 9, PALE)
results.subtitle:SetPoint("TOPLEFT", 180, -22)
results.subtitle:SetText("R U N   C O M P L E T E")
Line(results, 20, 44, RESULTS_W - 40, 1)
Line(results, 20, 44, 150, 2, true)
local close = CreateFrame("Button", nil, results)
close:SetWidth(18)
close:SetHeight(18)
close:SetPoint("TOPRIGHT", -14, -14)
close:SetNormalTexture(ART .. "Close")
close:SetHighlightTexture(ART .. "Close", "ADD")
close:SetScript("OnClick", function() results:Hide() end)

-- The run in big numbers.
local STATS = { "WAVE REACHED", "TIME SURVIVED", "ENEMIES SLAIN", "HEROES", "ENEMY HEALTH" }
local STAT_W = (RESULTS_W - 40) / #STATS
results.stats = {}
for index, name in ipairs(STATS) do
    local x = 20 + (index - 1) * STAT_W
    local label = Label(results, 9, PALE)
    label:SetPoint("TOP", results, "TOPLEFT", x + STAT_W / 2, -60)
    label:SetText(name)
    local value = Label(results, index == 1 and 30 or 24, index == 1 and { 1, 0.6, 0.23 } or CREAM)
    value:SetPoint("TOP", results, "TOPLEFT", x + STAT_W / 2, -76)
    results.stats[index] = { label = label, value = value }
    if index > 1 then
        local divider = results:CreateTexture(nil, "ARTWORK")
        divider:SetTexture(BRONZE[1], BRONZE[2], BRONZE[3], 0.6)
        divider:SetPoint("TOPLEFT", x, -58)
        divider:SetWidth(1)
        divider:SetHeight(56)
    end
end
results.start = Label(results, 9, PALE)
results.start:SetPoint("TOP", results, "TOPLEFT", 20 + STAT_W / 2, -110)
results.highlights = Label(results, 11, BODY)
results.highlights:SetPoint("TOP", results, "TOP", 0, -134)
Line(results, 20, 156, RESULTS_W - 40, 1)

local run = { players = {} }
local sortKey, sortDown = "peak", true

local headers, rows = {}, {}
local x = TABLE_X
for index, column in ipairs(COLUMNS) do
    local header = CreateFrame("Button", nil, results)
    header:SetWidth(column[4])
    header:SetHeight(16)
    header:SetPoint("TOPLEFT", x, -164)
    header.text = Label(header, 9, CREAM)
    header.text:SetAllPoints()
    header.text:SetJustifyH(index == 1 and "LEFT" or index == #COLUMNS and "RIGHT" or "CENTER")
    header.column = column
    header:SetScript("OnClick", function(self)
        if sortKey == self.column[2] then
            sortDown = not sortDown
        else
            sortKey, sortDown = self.column[2], self.column[2] ~= "name" and self.column[2] ~= "killer"
        end
        results:Refresh()
    end)
    header:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        GameTooltip:AddLine(self.column[1], GOLD[1], GOLD[2], GOLD[3])
        GameTooltip:AddLine(self.column[5], 1, 1, 1, true)
        GameTooltip:AddLine("Click to sort.", 0.6, 0.6, 0.6)
        GameTooltip:Show()
    end)
    header:SetScript("OnLeave", function() GameTooltip:Hide() end)
    headers[index] = header
    x = x + column[4]
end
local TABLE_W = x - TABLE_X
Line(results, TABLE_X - 6, 182, TABLE_W + 12, 1)

for index = 1, MAX_ROWS do
    local row = CreateFrame("Frame", nil, results)
    row:SetWidth(TABLE_W + 12)
    row:SetHeight(ROW_HEIGHT)
    row:SetPoint("TOPLEFT", TABLE_X - 6, -TABLE_Y - (index - 1) * ROW_HEIGHT)
    row.shade = row:CreateTexture(nil, "BACKGROUND")
    row.shade:SetAllPoints()
    row.shade:SetTexture(1, 0.62, 0.3, index % 2 == 0 and 0.05 or 0)
    row.cells = {}
    local cellX = 6
    for column = 1, #COLUMNS do
        local cell = Label(row, column == 1 and 11 or 10, BODY)
        cell:SetWidth(COLUMNS[column][4])
        cell:SetHeight(ROW_HEIGHT)
        cell:SetPoint("LEFT", cellX, 0)
        cell:SetJustifyH(column == 1 and "LEFT" or column == #COLUMNS and "RIGHT" or "CENTER")
        row.cells[column] = cell
        cellX = cellX + COLUMNS[column][4]
    end
    rows[index] = row
end

results.footer = results:CreateTexture(nil, "ARTWORK")
results.footer:SetTexture(BRONZE[1], BRONZE[2], BRONZE[3], 0.75)
results.footer:SetPoint("BOTTOMLEFT", 20, 44)
results.footer:SetWidth(RESULTS_W - 40)
results.footer:SetHeight(1)
local hint = Label(results, 9, PALE)
hint:SetPoint("BOTTOMLEFT", 26, 18)
hint:SetText("Claim your spoils chest, then speak to the Keeper to leave.  /firepit shows this again.")

local function Sorted()
    local list = {}
    for _, player in ipairs(run.players) do
        list[#list + 1] = player
    end
    table.sort(list, function(a, b)
        local left, right = a[sortKey], b[sortKey]
        if left == right then
            return (a.peak or 0) > (b.peak or 0)
        end
        if type(left) == "string" or type(right) == "string" then
            left, right = tostring(left), tostring(right)
        end
        if sortDown then
            return left > right
        end
        return left < right
    end)
    return list
end

-- The Hero who did the most of a field (nil when no one did any).
local function Best(field)
    local best
    for _, player in ipairs(run.players) do
        if (player[field] or 0) > 0 and (not best or player[field] > best[field]) then
            best = player
        end
    end
    return best
end

function results:Refresh()
    -- As tall as its Heroes need (three rows at least).
    self:SetHeight(TABLE_Y + math.max(3, math.min(#run.players, MAX_ROWS)) * ROW_HEIGHT + 60)
    local stats = self.stats
    stats[1].value:SetText(tostring(run.reached or 0))
    stats[2].value:SetText(Clock(run.seconds))
    stats[3].value:SetText(Thousands(run.kills))
    stats[4].value:SetText(tostring(run.size or 1))
    stats[5].value:SetText(string.format("x%.1f", (run.health or 100) / 100))
    self.start:SetText((run.start or 1) > 1 and ("started at wave " .. run.start) or "")

    local parts = {}
    for _, pick in ipairs({ { "Top damage", "damage" }, { "Top healing", "healing" }, { "Most kills", "kills" } }) do
        local best = Best(pick[2])
        if best then
            parts[#parts + 1] = string.format("|cffbfae99%s|r  %s |cffff9a3a%s|r", pick[1], best.name,
                Short(best[pick[2]]))
        end
    end
    local last = Best("peak")
    if last and #run.players > 1 then
        parts[#parts + 1] = "|cffbfae99Last standing|r  " .. last.name
    end
    self.highlights:SetText(table.concat(parts, "      "))

    for index, header in ipairs(headers) do
        local column = COLUMNS[index]
        header.text:SetText(column[1] .. (sortKey == column[2] and (sortDown and " v" or " ^") or ""))
    end
    local tops = {}
    for _, column in ipairs(COLUMNS) do
        if column[6] and #run.players > 1 then
            tops[column[2]] = Best(column[2])
        end
    end
    local list = Sorted()
    local me = UnitName("player")
    for index, row in ipairs(rows) do
        local player = list[index]
        if player then
            for column, cell in ipairs(row.cells) do
                local spec = COLUMNS[column]
                local value = player[spec[2]]
                if spec[2] == "name" then
                    value = player.name .. " |cff998877" .. player.level .. "|r"
                elseif spec[2] == "fell" then
                    value = player.deaths > 0 and (player.deaths .. " (w" .. player.deathWave .. ")") or "-"
                elseif spec[3] then
                    value = spec[3](value)
                end
                cell:SetText(value == "" and "-" or tostring(value))
                if tops[spec[2]] == player then
                    cell:SetTextColor(1, 0.6, 0.23)
                elseif player.name == me then
                    cell:SetTextColor(1, 0.84, 0.5)
                else
                    cell:SetTextColor(BODY[1], BODY[2], BODY[3])
                end
            end
            row:Show()
        else
            row:Hide()
        end
    end
end

-- Share: the result in group chat (or to yourself, alone).
local share = CreateFrame("Button", nil, results)
share:SetWidth(150)
share:SetHeight(26)
share:SetPoint("BOTTOMRIGHT", -24, 12)
share:SetNormalTexture(ART .. "Button")
share:SetPushedTexture(ART .. "ButtonPushed")
share:SetHighlightTexture(ART .. "ButtonHighlight", "ADD")
share.label = Label(share, 12, BODY)
share.label:SetPoint("CENTER")
share:SetFontString(share.label)
share:SetText("Share in chat")
share:SetScript("OnClick", function()
    local best = Best("damage")
    local text = string.format("The Firepit: wave %d reached by %d in %s, %s kills.", run.reached or 0,
        run.size or 1, Clock(run.seconds), Thousands(run.kills))
    if best then
        text = text .. string.format(" Top damage: %s (%s).", best.name, Short(best.damage))
    end
    local channel = (GetNumRaidMembers() > 0 and "RAID") or (GetNumPartyMembers() > 0 and "PARTY") or nil
    if channel then
        SendChatMessage(text, channel)
    else
        DEFAULT_CHAT_FRAME:AddMessage("|cffff7f2a" .. text .. "|r")
    end
end)

-- The queue: the group finder's Firepit tab ------------------------------------------------------------------------
-- A painting of the ring under a dark veil, thin bronze lines, two tabs in the header: Tier I, the Arena (waves 1 to
-- 105), and Tier II, the Depths (106 to 210; sealed until you clear 105). Each tier its own page: how it works, the
-- rewards and your group (a portrait a Hero, their answer under it) on the left; your records for the tier by group
-- size, how far into it you are, the starting wave and the button on the right; the group's difficulty along the
-- bottom. The records open the tier's leaderboards (runs, every Hero of each named) in the window's place. The art:
-- build_firepit_art.py, drawn at this layout; the Depths tint it crimson.

local BRACKETS = { "Solo", "Duo", "Trio", "Group" }
local CHECKPOINT_EVERY = 5
local DEPTHS_START = 110                        -- the first wave a run may start at below
local TIERS = {
    {
        numeral = "I", name = "The Arena", range = "1-105",
        how = { "A new wave every 60 seconds", "Surviving enemies remain", "Each wave is 10% stronger",
            "A boss every 5th wave; Onyxia at 105" },
        foot = "Clear wave 105 and the floor gives way to the Depths.",
        note = "Hover an icon for details.",
        rewards = {
            { "Interface\\Icons\\INV_Box_04", "Spoils of the Firepit",
                "Beat the boss of wave 15, 30, 45 ... 105 and your share waits in the great chest when the run " ..
                "ends. The wave you start on never pays out." },
            { "Interface\\Icons\\INV_Chest_Plate16", "Rare Fireforged gear",
                "Waves 15 and 30: a Rare piece for one of your weakest slots, above what you wear there." },
            { "Interface\\Icons\\INV_Sword_62", "Epic Fireforged gear",
                "From wave 45, every 15 waves: an Epic piece with one bonus effect chosen for your role and build. " ..
                "It may roll a socket (red, yellow or blue; a head's a meta too), sometimes two, with a socket " ..
                "bonus." },
            { "Interface\\Icons\\INV_Misc_Gem_Variety_02", "Titanforged",
                "A rare roll on an Epic piece: one of its stats 35% higher (green in its tooltip), and now and then " ..
                "a third socket." },
        },
        go = "Enter the Firepit", goGroup = "Queue group (%d)",
        ranks = "Cleared first, by clear time; then by wave",
    },
    {
        numeral = "II", name = "The Depths", range = "106-210",
        how = { "Enemies twice as hardy and deadly", "Affixes strike 50% harder", "No cap on the field",
            "A major every 10th wave; the run ends at 210" },
        foot = "Your run arrives from wave 105, or starts below from 110.",
        note = "Tier set piece: 1 in 5 Epic armor spoils.",
        rewards = {
            { "Interface\\Icons\\INV_Box_04", "Spoils of the Depths",
                "Beat the boss of wave 110, 120, 130 ... and your share waits in the great chest when the run " ..
                "ends: a piece every 10 waves down here. The wave you start on never pays out." },
            { "Interface\\Icons\\INV_Sword_62", "Firepit Tier II gear",
                "Every spoil past wave 105 rolls its Tier II affix, a quarter higher, and climbs from item " ..
                "level 120 at wave 105 to 180 at wave 210." },
            { "Interface\\Icons\\INV_Chest_Plate16", "Firepit Tier II sets",
                "An Epic armor spoil is, 1 time in 5, your role's set piece instead: five 8-piece sets, bonuses at "
                .. "2, 4 and 6 pieces." },
            { "Interface\\Icons\\Achievement_Boss_LordMarrowgar", "Lord Marrowgar, wave 120",
                "The Bone Tempest. Bring him down within 4 minutes of his pull for the Scorched Frostblood "
                .. "Vanquisher, a flying mount." },
        },
        go = "Descend", goGroup = "Descend: group (%d)",
        ranks = "Deepest wave, then time in the Depths",
    },
}
-- The layout, in the panel's units (16:9, as the painting): build_firepit_art.py draws its lines at the same places.
local PANEL_W, PANEL_H = 560, 315
local CHROME_ROWS = 576 / 1024                  -- the panel's share of Chrome's texture
local REWARD_X, REWARD_Y, REWARD_SIZE, REWARD_STEP = 35, 164, 29, 41.6
local SLOT_CX, SLOT_CY, SLOT_SIZE, SLOT_STEP = 40, 236.5, 25, 30.6
local CELLS = { { 403, 64 }, { 488, 64 }, { 403, 105 }, { 488, 105 } }    -- a record's label (its centre, top)
local PICKER_X, PICKER_Y, PICKER_W, PICKER_H = 360, 186, 177, 23
local BUTTON_X, BUTTON_Y, BUTTON_W, BUTTON_H = 360, 223, 177, 26
local TAB_X, TAB_Y, TAB_W, TAB_H = { 190, 350 }, 9, 150, 22
local PROGRESS_X, PROGRESS_Y, PROGRESS_W = 358, 150, 179
local FINDER_SCALE = 1.5                        -- a window of its own, in the screen's middle: larger than a panel
local CHECK = "|T" .. READY .. ":11:11:0:0|t"   -- a tier's top cleared

local finder = CreateFrame("Frame", "EmberforgeFirepitFinder", UIParent)
finder:SetWidth(PANEL_W)
finder:SetHeight(PANEL_H)
finder:SetPoint("CENTER", UIParent, "CENTER", 0, 40)
finder:SetScale(FINDER_SCALE)
finder:SetFrameStrata("HIGH")
finder:SetClampedToScreen(true)
finder:EnableMouse(true)
finder:SetMovable(true)
finder:RegisterForDrag("LeftButton")
finder:SetScript("OnDragStart", finder.StartMoving)
finder:SetScript("OnDragStop", finder.StopMovingOrSizing)
finder:SetToplevel(true)
finder:Hide()
tinsert(UISpecialFrames, "EmberforgeFirepitFinder")   -- Escape closes it

-- The painting of the ring (16:9, squeezed into 1024x512: the panel's own shape again here), and over it the veil,
-- the frame and the lines (Chrome).
finder.art = finder:CreateTexture(nil, "BACKGROUND")
finder.art:SetAllPoints()
finder.art:SetTexture(ART .. "Background")
finder.chrome = finder:CreateTexture(nil, "ARTWORK")
finder.chrome:SetAllPoints()
finder.chrome:SetTexture(ART .. "Chrome")
finder.chrome:SetTexCoord(0, 1, 0, CHROME_ROWS)

local function TextOn(parent, x, y, size, color, anchor)
    local line = parent:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    line:SetFont(FONT, size)
    line:SetPoint(anchor or "TOPLEFT", parent, "TOPLEFT", x, -y)
    line:SetJustifyH(anchor == "TOP" and "CENTER" or anchor == "TOPRIGHT" and "RIGHT" or "LEFT")
    line:SetTextColor(color[1], color[2], color[3])
    line:SetShadowOffset(1, -1)
    line:SetShadowColor(0, 0, 0, 0.9)
    return line
end

local function Text(x, y, size, color, anchor)
    return TextOn(finder, x, y, size, color, anchor)
end

local function CloseButton(parent, onClick)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(18)
    button:SetHeight(18)
    button:SetPoint("TOPRIGHT", -13, -10)
    button:SetNormalTexture(ART .. "Close")
    button:SetHighlightTexture(ART .. "Close", "ADD")
    button:SetScript("OnClick", onClick)
    return button
end
CloseButton(finder, function() finder:Hide() end)

-- An underlined link of small cream text (Leaderboard, Back).
local function Link(parent, x, y, text, onClick)
    local link = CreateFrame("Button", nil, parent)
    link:SetHeight(14)
    link:SetPoint("TOPRIGHT", parent, "TOPLEFT", x, -y)
    link.label = TextOn(link, 0, 1, 9, CREAM, "TOPRIGHT")
    link.label:ClearAllPoints()
    link.label:SetPoint("TOPRIGHT", 0, -1)
    link.label:SetText(text)
    link:SetWidth(math.max(40, (link.label.GetStringWidth and link.label:GetStringWidth() or 60) + 2))
    link.under = link:CreateTexture(nil, "ARTWORK")
    link.under:SetTexture(CREAM[1], CREAM[2], CREAM[3], 0.7)
    link.under:SetPoint("BOTTOMLEFT", 0, 1)
    link.under:SetPoint("BOTTOMRIGHT", 0, 1)
    link.under:SetHeight(1)
    link:SetScript("OnClick", onClick)
    link:SetScript("OnEnter", function(self) self.label:SetTextColor(1, 0.7, 0.35) end)
    link:SetScript("OnLeave", function(self) self.label:SetTextColor(CREAM[1], CREAM[2], CREAM[3]) end)
    return link
end

-- A tab: an edged box, lit with the tier's colour along its foot while chosen.
local function Tab(parent, x, y, width, height)
    local tab = CreateFrame("Button", nil, parent)
    tab:SetWidth(width)
    tab:SetHeight(height)
    tab:SetPoint("TOPLEFT", x, -y)
    Edged(tab, { BRONZE[1], BRONZE[2], BRONZE[3], 0.7 })
    tab.foot = tab:CreateTexture(nil, "ARTWORK")
    tab.foot:SetPoint("BOTTOMLEFT", 1, 1)
    tab.foot:SetPoint("BOTTOMRIGHT", -1, 1)
    tab.foot:SetHeight(2)
    tab.label = TextOn(tab, 0, 0, 10, PALE, "TOP")
    tab.label:ClearAllPoints()
    tab.label:SetPoint("CENTER", 0, 0)
    function tab:SetOn(on, color)
        self.on = on
        if on then
            self.fill:SetTexture(color == CRIMSON and 0.27 or 0.24, color == CRIMSON and 0.05 or 0.1,
                color == CRIMSON and 0.05 or 0.05, 0.75)
            self:SetEdge(0.84, 0.67, 0.43, 0.95)
            self.foot:SetTexture(color[1], color[2], color[3], 1)
            self.label:SetTextColor(1, 0.95, 0.89)
        else
            self.fill:SetTexture(0, 0, 0, 0.35)
            self:SetEdge(BRONZE[1], BRONZE[2], BRONZE[3], 0.7)
            self.foot:SetTexture(0, 0, 0, 0)
            self.label:SetTextColor(PALE[1], PALE[2], PALE[3])
        end
    end
    return tab
end

finder.title = Text(24, 11, 19, CREAM)
finder.title:SetText("THE FIREPIT")

local queue = { state = nil, best = { 0, 0, 0, 0 }, level = 10, checkpoint = 1, start = { 1, DEPTHS_START },
    answers = {}, leader = nil, why = nil, tier = 1 }

-- The tiers' tabs, in the header.
local tierTabs = {}
for index, tier in ipairs(TIERS) do
    local tab = Tab(finder, TAB_X[index], TAB_Y, TAB_W, TAB_H)
    tab.label:SetText("|cfffae0b8" .. tier.numeral .. "|r  " .. tier.name .. " · " .. tier.range)
    tab.tier = index
    tab:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_BOTTOM")
        GameTooltip:AddLine("Tier " .. TIERS[self.tier].numeral .. ": " .. TIERS[self.tier].name, 1, 0.6, 0.2)
        GameTooltip:AddLine("Waves " .. TIERS[self.tier].range .. ".", 1, 1, 1)
        if self.locked then
            GameTooltip:AddLine("Sealed: clear wave 105 in the Arena to open it.", 1, 0.35, 0.3, true)
        end
        GameTooltip:Show()
    end)
    tab:SetScript("OnLeave", function() GameTooltip:Hide() end)
    tierTabs[index] = tab
end

finder.howTitle = Text(26, 44, 12, CREAM)
finder.howTitle:SetText("HOW IT WORKS")
finder.how = {}
for index = 1, 4 do
    finder.how[index] = Text(33, 62 + (index - 1) * 14, 10, BODY)
end
finder.foot = Text(31, 118, 9, PALE)
finder.foot:SetWidth(305)

Text(26, 142, 12, CREAM):SetText("POTENTIAL REWARDS")
local rewardButtons = {}
for index = 1, 4 do
    local button = CreateFrame("Button", nil, finder)
    button:SetWidth(REWARD_SIZE)
    button:SetHeight(REWARD_SIZE)
    button:SetPoint("TOPLEFT", REWARD_X + (index - 1) * REWARD_STEP, -REWARD_Y)
    button.icon = button:CreateTexture(nil, "BACKGROUND")
    button.icon:SetAllPoints()
    button.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    button:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
    button:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
        GameTooltip:AddLine(self.reward[2], 1, 0.82, 0)
        GameTooltip:AddLine(self.reward[3], 1, 1, 1, true)
        GameTooltip:Show()
    end)
    button:SetScript("OnLeave", function() GameTooltip:Hide() end)
    rewardButtons[index] = button
end
finder.note = Text(205, 167, 9, PALE)
finder.note:SetWidth(132)

Text(26, 202, 12, CREAM):SetText("YOUR GROUP")
finder.readyCount = Text(326, 204, 10, BODY, "TOPRIGHT")

-- A place a Hero (its outline drawn in Chrome): their portrait in a gold ring, their answer under it.
local members = {}
for index = 1, MOST_HEROES do
    local slot = CreateFrame("Button", nil, finder)
    slot:SetWidth(SLOT_SIZE)
    slot:SetHeight(SLOT_SIZE)
    slot:SetPoint("CENTER", finder, "TOPLEFT", SLOT_CX + (index - 1) * SLOT_STEP, -SLOT_CY)
    slot.portrait = slot:CreateTexture(nil, "BACKGROUND")
    slot.portrait:SetAllPoints()
    slot.vacant = slot:CreateTexture(nil, "BACKGROUND")
    slot.vacant:SetAllPoints()
    slot.vacant:SetTexture(ART .. "Slot")
    slot.ring = slot:CreateTexture(nil, "OVERLAY")
    slot.ring:SetPoint("CENTER")
    slot.ring:SetWidth(SLOT_SIZE + 4)
    slot.ring:SetHeight(SLOT_SIZE + 4)
    slot.ring:SetTexture(ART .. "Ring")
    slot.status = slot:CreateTexture(nil, "OVERLAY")
    slot.status:SetWidth(10)
    slot.status:SetHeight(10)
    slot.status:SetPoint("BOTTOMRIGHT", 2, -1)
    slot.label = slot:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    slot.label:SetFont(FONT, 7.5)
    slot.label:SetPoint("TOP", slot, "BOTTOM", 0, -1)
    slot:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_TOP")
        if self.member then
            GameTooltip:AddLine(self.member.name .. "  |cff999999level " .. self.member.level .. "|r", 1, 1, 1)
            if self.why then
                GameTooltip:AddLine(self.why, 1, 0.25, 0.25, true)
            elseif self.answer == 1 then
                GameTooltip:AddLine("Ready.", 0.3, 1, 0.3)
            elseif self.answer == 0 then
                GameTooltip:AddLine("Deciding...", 1, 0.82, 0)
            end
        else
            GameTooltip:AddLine("An open place", 0.7, 0.7, 0.7)
            GameTooltip:AddLine("Invite a Hero to bring them along.", 1, 1, 1, true)
        end
        GameTooltip:Show()
    end)
    slot:SetScript("OnLeave", function() GameTooltip:Hide() end)
    members[index] = slot
end
Text(27, 262, 9, PALE):SetText("Up to 10 players. Everyone must accept.")

-- The records for the tier, four to a cross of lines (Chrome); each opens its leaderboard.
Text(358, 44, 12, CREAM):SetText("RECORDS")
local OpenBoard
finder.boardLink = Link(finder, 537, 45, "Leaderboard >", function() OpenBoard() end)
local records = {}
for index, cell in ipairs(CELLS) do
    local record = CreateFrame("Button", nil, finder)
    record:SetWidth(78)
    record:SetHeight(38)
    record:SetPoint("TOP", finder, "TOPLEFT", cell[1], -(cell[2] - 2))
    record.label = record:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    record.label:SetFont(FONT, 10)
    record.label:SetPoint("TOP", 0, -2)
    record.label:SetTextColor(CREAM[1], CREAM[2], CREAM[3])
    record.label:SetText(BRACKETS[index])
    record.value = record:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    record.value:SetFont(FONT, 21)
    record.value:SetPoint("TOP", 0, -13)
    record.value:SetTextColor(0.97, 0.92, 0.84)
    record.value:SetShadowOffset(1, -1)
    record.value:SetText("0")
    record.bracket = index
    record:SetScript("OnEnter", function(self)
        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
        GameTooltip:AddLine(BRACKETS[self.bracket] .. ": Tier " .. TIERS[queue.tier].numeral, 1, 0.6, 0.2)
        GameTooltip:AddLine(self.hint or "", 1, 1, 1, true)
        GameTooltip:AddLine("Click for the leaderboard.", 0.6, 0.6, 0.6)
        GameTooltip:Show()
    end)
    record:SetScript("OnLeave", function() GameTooltip:Hide() end)
    record:SetScript("OnClick", function(self) OpenBoard(self.bracket) end)
    records[index] = record
end

-- How far into the tier you are: the Arena's bar fills toward 105; the Depths have no top, so their bar runs to the
-- next major.
finder.progressText = Text(PROGRESS_X, PROGRESS_Y - 12, 9, PALE)
finder.progressBack = finder:CreateTexture(nil, "ARTWORK")
finder.progressBack:SetPoint("TOPLEFT", PROGRESS_X, -PROGRESS_Y)
finder.progressBack:SetWidth(PROGRESS_W)
finder.progressBack:SetHeight(5)
finder.progressBack:SetTexture(0, 0, 0, 0.6)
finder.progressFill = finder:CreateTexture(nil, "OVERLAY")
finder.progressFill:SetPoint("TOPLEFT", PROGRESS_X, -PROGRESS_Y)
finder.progressFill:SetHeight(5)
finder.progressFill:SetWidth(1)

-- Where the run starts: wave 1 or any 5th wave everyone in the group has reached, within the tier (below: 110 on).
Text(358, 160, 12, CREAM):SetText("STARTING WAVE")
local start = CreateFrame("Frame", nil, finder)
start:SetWidth(PICKER_W)
start:SetHeight(PICKER_H)
start:SetPoint("TOPLEFT", PICKER_X, -PICKER_Y)
start.text = start:CreateFontString(nil, "OVERLAY", "GameFontNormal")
start.text:SetFont(FONT, 14)
start.text:SetPoint("CENTER", 0, 0)
start.text:SetTextColor(0.97, 0.92, 0.84)
local startPrev = CreateFrame("Button", nil, start)
local startNext = CreateFrame("Button", nil, start)
for _, pair in ipairs({ { startPrev, "LEFT", 6, false }, { startNext, "RIGHT", -6, true } }) do
    local button, flip = pair[1], pair[4]
    button:SetWidth(16)
    button:SetHeight(16)
    button:SetPoint(pair[2], pair[3], 0)
    for _, state in ipairs({ { "SetNormalTexture", "Arrow" }, { "SetDisabledTexture", "ArrowDisabled" },
        { "SetHighlightTexture", "Arrow" } }) do
        button[state[1]](button, ART .. state[2], state[1] == "SetHighlightTexture" and "ADD" or nil)
    end
    if flip then
        for _, texture in ipairs({ button:GetNormalTexture(), button:GetDisabledTexture(),
            button:GetHighlightTexture() }) do
            if texture then
                texture:SetTexCoord(1, 0, 0, 1)
            end
        end
    end
end

-- The big button.
local queueButton = CreateFrame("Button", nil, finder)
queueButton:SetWidth(BUTTON_W)
queueButton:SetHeight(BUTTON_H)
queueButton:SetPoint("TOPLEFT", BUTTON_X, -BUTTON_Y)
queueButton:SetNormalTexture(ART .. "Button")
queueButton:SetPushedTexture(ART .. "ButtonPushed")
queueButton:SetDisabledTexture(ART .. "ButtonDisabled")
queueButton:SetHighlightTexture(ART .. "ButtonHighlight", "ADD")
queueButton.label = queueButton:CreateFontString(nil, "OVERLAY", "GameFontNormal")
queueButton.label:SetFont(FONT, 14)
queueButton.label:SetPoint("CENTER", 0, 0)
queueButton.label:SetShadowOffset(1, -1)
queueButton:SetFontString(queueButton.label)
queueButton:SetPushedTextOffset(1, -1)
finder.status = Text(448.5, 255, 10, BODY, "TOP")
finder.status:SetWidth(190)

-- The bottom line: the group's difficulty, the level it opens at.
finder.difficulty = Text(23, 288, 10.5, BODY)
finder.requirement = Text(537, 288, 10.5, BODY, "TOPRIGHT")

-- The Depths sealed (Tier II before you clear 105): over the right-hand column, saying why.
local lock = CreateFrame("Frame", nil, finder)
lock:SetPoint("TOPLEFT", 352, -44)
lock:SetPoint("BOTTOMRIGHT", -20, 36)
lock:EnableMouse(true)
Edged(lock, { BRONZE[1], BRONZE[2], BRONZE[3], 0.8 })
lock.fill:SetTexture(0.03, 0.01, 0.01, 0.86)
lock.text = TextOn(lock, 0, 0, 10, PALE, "TOP")
lock.text:ClearAllPoints()
lock.text:SetPoint("CENTER", 0, 0)
lock.text:SetWidth(160)
lock:Hide()

-- The group as the client knows it: { name, level, online, unit } (yourself first when in a party).
local function Roster()
    local list = {}
    local raid = GetNumRaidMembers and GetNumRaidMembers() or 0
    if raid > 0 then
        for i = 1, raid do
            local name, _, _, level, _, _, _, online = GetRaidRosterInfo(i)
            if name then
                list[#list + 1] = { name = name, level = level or 0, online = online, unit = "raid" .. i }
            end
        end
    else
        list[1] = { name = UnitName("player"), level = UnitLevel("player"), online = true, unit = "player" }
        for i = 1, (GetNumPartyMembers and GetNumPartyMembers() or 0) do
            local unit = "party" .. i
            list[#list + 1] = { name = UnitName(unit) or "?", level = UnitLevel(unit) or 0,
                online = UnitIsConnected(unit), unit = unit }
        end
    end
    return list
end

local function Leading(list)
    if #list <= 1 then
        return true
    end
    if GetNumRaidMembers and GetNumRaidMembers() > 0 then
        return IsRaidLeader and IsRaidLeader()
    end
    return IsPartyLeader and IsPartyLeader()
end

-- Your best in any bracket (the records are kept per bracket; a tier's top cleared in any opens what comes after).
local function Highest()
    local highest = 0
    for index = 1, #BRACKETS do
        highest = math.max(highest, queue.best[index] or 0)
    end
    return highest
end

local function DepthsSealed()
    return Highest() < DESCENT_WAVE
end

-- A tier's record from a bracket's best: the Arena's is 105 at most (cleared at 105), the Depths' past it.
local function TierRecord(tier, best)
    if tier == 1 then
        return math.min(best, DESCENT_WAVE), best >= DESCENT_WAVE
    end
    return best > DESCENT_WAVE and best or 0, false
end

-- The waves a run may start at in the tier: the Arena 1, 5, 10 ... (to 105); the Depths 110, 115 ... (105 itself
-- until 110 is reached: Onyxia, then down).
local function StartRange(tier)
    if tier == 1 then
        return 1, math.min(queue.checkpoint, DESCENT_WAVE)
    end
    if queue.checkpoint >= DEPTHS_START then
        return DEPTHS_START, queue.checkpoint
    end
    return DESCENT_WAVE, DESCENT_WAVE
end

function finder:Refresh()
    local tier = queue.tier
    local spec = TIERS[tier]
    local color = TierColor(tier)
    local sealed = tier == 2 and DepthsSealed()
    for index, tab in ipairs(tierTabs) do
        tab.locked = index == 2 and DepthsSealed()
        tab:SetOn(index == tier, TierColor(index))
        tab:SetAlpha(tab.locked and index ~= tier and 0.55 or 1)
    end
    self.art:SetVertexColor(1, tier == 2 and 0.55 or 1, tier == 2 and 0.55 or 1)
    for index, line in ipairs(self.how) do
        line:SetText(spec.how[index])
    end
    self.foot:SetText(spec.foot)
    for index, button in ipairs(rewardButtons) do
        button.reward = spec.rewards[index]
        button.icon:SetTexture(button.reward[1])
    end
    self.note:SetText(spec.note)

    local list = Roster()
    local problem
    for index, slot in ipairs(members) do
        local member = list[index]
        slot.member, slot.why, slot.answer = member, nil, nil
        if member then
            slot.vacant:Hide()
            if SetPortraitTexture then
                SetPortraitTexture(slot.portrait, member.unit)
            end
            slot.portrait:Show()
            slot.ring:Show()
            if not member.online then
                slot.why = "Offline."
            elseif member.level < queue.level then
                slot.why = "Needs level " .. queue.level .. "."
                problem = problem or (member.name .. " must be level " .. queue.level .. ".")
            end
            local answer = queue.answers[member.name]
            slot.answer = queue.state == "proposal" and (answer or 0) or nil
            slot.status:SetTexture(slot.why and NOT_READY or answer == 2 and NOT_READY or nil)
            slot.portrait:SetVertexColor(1, slot.why and 0.45 or 1, slot.why and 0.45 or 1)
            if slot.why then
                slot.label:SetText(member.online and ("Level " .. member.level) or "Offline")
                slot.label:SetTextColor(1, 0.35, 0.3)
            elseif slot.answer == 1 then
                slot.label:SetText("Ready")
                slot.label:SetTextColor(0.55, 0.95, 0.5)
            elseif slot.answer == 0 then
                slot.label:SetText("Pending")
                slot.label:SetTextColor(0.93, 0.84, 0.71)
            else
                slot.label:SetText("")
            end
        else
            slot.vacant:Show()
            slot.portrait:Hide()
            slot.ring:Hide()
            slot.status:SetTexture(nil)
            slot.label:SetText("")
        end
    end
    local size = math.max(1, math.min(#list, MOST_HEROES))
    if #list > MOST_HEROES then
        problem = "The Firepit takes at most 10."
    end
    self.difficulty:SetText(string.format("%d %s:  enemy health x%.1f   |cff8c6a4c|||r   enemy count x%.1f%s", size,
        size == 1 and "player" or "players", 1 + GROUP_HEALTH * (size - 1), 1 + GROUP_COUNT * (size - 1),
        tier == 2 and "   |cffff6a5ax2 Tier II|r" or ""))
    self.requirement:SetText("Level " .. queue.level .. "+")

    -- The tier's records, and how far into it you are.
    for index, record in ipairs(records) do
        local value, cleared = TierRecord(tier, queue.best[index] or 0)
        record.value:SetText(value > 0 and (tostring(value) .. (cleared and (" " .. CHECK) or "")) or "-")
        record.hint = value > 0 and ("Your best: wave " .. value .. (cleared and ", the Arena cleared." or "."))
            or "No run yet."
    end
    local highest = Highest()
    local share
    if tier == 1 then
        share = math.min(highest, DESCENT_WAVE) / DESCENT_WAVE
        self.progressText:SetText(highest >= DESCENT_WAVE and "The Arena: cleared"
            or ("The Arena: wave " .. highest .. " of 105"))
    else
        local deepest = highest > DESCENT_WAVE and highest or 0
        local next = NextMajor(math.max(deepest, DESCENT_WAVE))
        local from = math.max(DESCENT_WAVE, next - 10)
        share = math.max(0, deepest - from) / (next - from)
        self.progressText:SetText((deepest > 0 and ("Deepest: wave " .. deepest) or "Not yet below")
            .. " · next: " .. next)
    end
    self.progressFill:SetWidth(math.max(1, PROGRESS_W * math.min(1, share)))
    self.progressFill:SetTexture(color[1], color[2] * (tier == 2 and 1 or 1.25), color[3], 1)

    -- The starting wave, within the tier.
    local first, last = StartRange(tier)
    local chosen = math.max(first, math.min(queue.start[tier] or first, last))
    queue.start[tier] = chosen
    start.text:SetText("Wave " .. chosen)
    if chosen > first then
        startPrev:Enable()
    else
        startPrev:Disable()
    end
    if chosen < last then
        startNext:Enable()
    else
        startNext:Disable()
    end

    local leading = Leading(list)
    local enabled
    if queue.state == "proposal" then
        local accepted = 0
        for _, member in ipairs(list) do
            if queue.answers[member.name] == 1 then
                accepted = accepted + 1
            end
        end
        self.readyCount:SetText(string.format("%d of %d ready", accepted, #list))
        self.status:SetText(string.format("Waiting for your group: %d of %d ready.", accepted, #list))
        queueButton:SetText(leading and "Leave queue" or "Decline")
        enabled = true
    else
        self.readyCount:SetText(#list > 1 and (#list .. " players") or "")
        local note = tier == 2 and (chosen > DESCENT_WAVE and "Starts below, in the Depths."
            or "Starts at Onyxia; the Depths after her.") or ""
        self.status:SetText(queue.why and ("|cffff5a48" .. queue.why .. "|r") or (problem and ("|cffff5a48"
            .. problem .. "|r") or note))
        queueButton:SetText(#list > 1 and string.format(spec.goGroup, #list) or spec.go)
        enabled = leading and not problem and not sealed and UnitLevel("player") >= queue.level
        if not leading then
            self.status:SetText("Only your group's leader can queue.")
        end
    end
    if enabled then
        queueButton:Enable()
        queueButton.label:SetTextColor(0.97, 0.92, 0.84)
    else
        queueButton:Disable()
        queueButton.label:SetTextColor(0.6, 0.55, 0.5)
    end
    if sealed then
        lock.text:SetText("|cfffae0b8The Depths are sealed|r\n\nClear wave 105 in the Arena to open Tier II.\n\n"
            .. (highest > 0 and ("Your best: wave " .. highest) or "No run yet."))
        lock:Show()
    else
        lock:Hide()
    end
end

local function SelectTier(tier)
    queue.tier = tier
    finder:Refresh()
end
for _, tab in ipairs(tierTabs) do
    tab:SetScript("OnClick", function(self) SelectTier(self.tier) end)
end

startPrev:SetScript("OnClick", function()
    local tier = queue.tier
    local first = StartRange(tier)
    local chosen = queue.start[tier] - CHECKPOINT_EVERY
    queue.start[tier] = chosen < CHECKPOINT_EVERY and 1 or math.max(first, chosen)
    finder:Refresh()
end)
startNext:SetScript("OnClick", function()
    local tier = queue.tier
    local chosen = queue.start[tier]
    queue.start[tier] = chosen == 1 and CHECKPOINT_EVERY or chosen + CHECKPOINT_EVERY
    finder:Refresh()
end)

queueButton:SetScript("OnClick", function()
    if queue.state == "proposal" then
        Send(Leading(Roster()) and "LEAVE" or "DECLINE")
    else
        queue.why = nil
        local chosen = queue.start[queue.tier] or 1
        Send(chosen > 1 and ("QUEUE," .. chosen) or "QUEUE")
    end
end)

-- The leaderboards ----------------------------------------------------------------------------------------------
-- In the queue's place (from the records, or Leaderboard): runs, not single Heroes, each row naming everyone who was
-- in the run, by group size along the top; the tier the queue's tab is on. Eight rows show, the wheel scrolls to
-- the rest; hover a row for the whole group. Your best run is pinned along the bottom (your rank on it), or your
-- place said when you are on the board. Asked of the server as it opens (BOARD), kept until asked again.

local BOARD_SHOWN, BOARD_ROW_H, BOARD_TOP = 8, 22, 84
local BOARD_COLUMNS = { { 20, 22, "#" }, { 50, 40, "Wave" }, { 98, 56, "Time" }, { 162, 326, "Heroes" },
    { 496, 44, "Date" } }
local Date = date or (os and os.date)
local boards = {}           -- "<tier>:<bracket>": { rows, mine } as the server last sent them
local pendingBoard

local boardView = CreateFrame("Frame", "EmberforgeFirepitBoard", finder)
boardView:SetAllPoints()
-- Over the queue's own buttons (records, tabs, rewards, slots), not level with them: set before its own children.
boardView:SetFrameLevel(finder:GetFrameLevel() + 20)
boardView:EnableMouse(true)
boardView:EnableMouseWheel(true)
boardView:RegisterForDrag("LeftButton")     -- the window moves from it too
boardView:SetScript("OnDragStart", function() finder:StartMoving() end)
boardView:SetScript("OnDragStop", function() finder:StopMovingOrSizing() end)
Dress(boardView, 0.74)
boardView:Hide()
boardView.bracket, boardView.offset = 1, 0
CloseButton(boardView, function() finder:Hide() end)

boardView.title = TextOn(boardView, 24, 11, 17, CREAM)
boardView.title:SetText("LEADERBOARD")
boardView.subtitle = TextOn(boardView, 150, 17, 10, PALE)
boardView.subtitle:ClearAllPoints()
boardView.subtitle:SetPoint("BOTTOMLEFT", boardView.title, "BOTTOMRIGHT", 10, 2)
boardView.back = Link(boardView, 518, 14, "< Back", function() boardView:Hide() end)
Line(boardView, 20, 33, PANEL_W - 40, 1)
boardView.tabs = {}
for index, name in ipairs(BRACKETS) do
    local tab = Tab(boardView, 24 + (index - 1) * 66, 40, 60, TAB_H)
    tab.label:SetText(name)
    tab.bracket = index
    boardView.tabs[index] = tab
end
boardView.ranks = TextOn(boardView, 540, 46, 9, PALE, "TOPRIGHT")
for _, column in ipairs(BOARD_COLUMNS) do
    local header = TextOn(boardView, column[1], 69, 9, PALE)
    header:SetText(column[3])
    if column[3] == "Date" then
        header:ClearAllPoints()
        header:SetPoint("TOPRIGHT", boardView, "TOPLEFT", column[1] + column[2], -69)
    end
end
Line(boardView, 20, 81, PANEL_W - 40, 1)

-- A row's cells: rank, wave, time, Heroes, date.
local function BoardCells(parent, size)
    local cells = {}
    for index, column in ipairs(BOARD_COLUMNS) do
        local cell = TextOn(parent, column[1] - 20, 5, size, BODY)
        cell:SetWidth(column[2])
        cell:SetHeight(13)
        cell:SetJustifyH(index == #BOARD_COLUMNS and "RIGHT" or "LEFT")
        cells[index] = cell
    end
    return cells
end

local function RowTooltip(self)
    if not self.run then
        return
    end
    GameTooltip:SetOwner(self, "ANCHOR_TOP")
    local run = self.run
    GameTooltip:AddLine((run.rank > 0 and ("#" .. run.rank .. "  ") or "") .. "Wave " .. run.wave
        .. (run.cleared and " · the Arena cleared" or ""), 1, 0.6, 0.2)
    for _, name in ipairs(run.names) do
        GameTooltip:AddLine(name, 1, 1, 1)
    end
    if run.legacy then
        GameTooltip:AddLine("From the records kept before the leaderboards: one Hero, no time.", 0.6, 0.6, 0.6, true)
    elseif run.size > #run.names then
        GameTooltip:AddLine("A group of " .. run.size .. ".", 0.6, 0.6, 0.6)
    end
    GameTooltip:Show()
end

boardView.rows = {}
for index = 1, BOARD_SHOWN do
    local row = CreateFrame("Button", nil, boardView)
    row:SetWidth(PANEL_W - 40)
    row:SetHeight(BOARD_ROW_H)
    row:SetPoint("TOPLEFT", 20, -(BOARD_TOP + (index - 1) * BOARD_ROW_H))
    row.shade = row:CreateTexture(nil, "BACKGROUND")
    row.shade:SetAllPoints()
    row.rule = row:CreateTexture(nil, "BORDER")
    row.rule:SetPoint("BOTTOMLEFT")
    row.rule:SetPoint("BOTTOMRIGHT")
    row.rule:SetHeight(1)
    row.rule:SetTexture(BRONZE[1], BRONZE[2], BRONZE[3], 0.25)
    row.cells = BoardCells(row, 10.5)
    row:SetScript("OnEnter", RowTooltip)
    row:SetScript("OnLeave", function() GameTooltip:Hide() end)
    boardView.rows[index] = row
end
Line(boardView, 20, 270, PANEL_W - 40, 1)
boardView.empty = TextOn(boardView, PANEL_W / 2, 160, 11, PALE, "TOP")
-- Along the bottom: your place, or your best run pinned with its rank.
boardView.place = TextOn(boardView, PANEL_W / 2, 282, 10.5, { 1, 0.82, 0.48 }, "TOP")
boardView.mine = CreateFrame("Button", nil, boardView)
boardView.mine:SetWidth(PANEL_W - 40)
boardView.mine:SetHeight(BOARD_ROW_H)
boardView.mine:SetPoint("TOPLEFT", 20, -276)
boardView.mine.shade = boardView.mine:CreateTexture(nil, "BACKGROUND")
boardView.mine.shade:SetAllPoints()
boardView.mine.shade:SetTexture(1, 0.63, 0.24, 0.1)
boardView.mine.cells = BoardCells(boardView.mine, 10.5)
boardView.mine:SetScript("OnEnter", RowTooltip)
boardView.mine:SetScript("OnLeave", function() GameTooltip:Hide() end)

local function Duration(seconds)
    seconds = tonumber(seconds) or 0
    return string.format("%d:%02d:%02d", math.floor(seconds / 3600), math.floor(seconds / 60) % 60, seconds % 60)
end

-- A run in a row's cells: your name lit, the group's size after its names (Group).
local function FillRun(cells, run, bracket, me)
    local names = {}
    for _, name in ipairs(run.names) do
        names[#names + 1] = name == me and ("|cffffd27a" .. name .. "|r") or name
    end
    cells[1]:SetText(run.rank > 0 and tostring(run.rank) or "-")
    cells[1]:SetTextColor(run.rank > 0 and run.rank <= 3 and 1 or PALE[1], run.rank > 0 and run.rank <= 3 and 0.78
        or PALE[2], run.rank > 0 and run.rank <= 3 and 0.45 or PALE[3])
    cells[2]:SetText(run.wave .. (run.cleared and (" " .. CHECK) or ""))
    cells[3]:SetText(run.legacy and "-" or Duration(run.seconds))
    cells[4]:SetText(table.concat(names, ", ") .. (bracket == 4 and (" |cffa08a74(" .. run.size .. ")|r") or ""))
    cells[5]:SetText(Date and run.date > 0 and Date("%b %d", run.date) or "")
end

function boardView:Refresh()
    local tier, bracket = queue.tier, self.bracket
    local color = TierColor(tier)
    self.art:SetVertexColor(1, tier == 2 and 0.55 or 1, tier == 2 and 0.55 or 1)
    self.subtitle:SetText("Tier " .. TIERS[tier].numeral .. " · " .. TIERS[tier].name)
    self.ranks:SetText(TIERS[tier].ranks)
    for index, tab in ipairs(self.tabs) do
        tab:SetOn(index == bracket, color)
    end
    local board = boards[tier .. ":" .. bracket]
    local rows = board and board.rows or {}
    self.offset = math.max(0, math.min(self.offset, #rows - BOARD_SHOWN))
    local me = UnitName("player")
    local mineShown = false
    for index, row in ipairs(self.rows) do
        local run = rows[index + self.offset]
        row.run = run
        if run then
            FillRun(row.cells, run, bracket, me)
            local ours = false
            for _, name in ipairs(run.names) do
                ours = ours or name == me
            end
            mineShown = mineShown or ours
            row.shade:SetTexture(1, 0.63, 0.24, ours and 0.12 or 0)
            row:Show()
        else
            row:Hide()
        end
    end
    if not board then
        self.empty:SetText("Reading the board...")
    elseif #rows == 0 then
        self.empty:SetText("No runs yet. Be the first.")
    else
        self.empty:SetText("")
    end
    -- Your place: said when your row is on the board, else your best pinned (unranked past the runs read).
    local mine = board and board.mine
    local placed
    for _, run in ipairs(rows) do
        for _, name in ipairs(run.names) do
            placed = placed or (name == me and run.rank)
        end
    end
    self.mine.run = nil
    if placed then
        self.place:SetText("You are #" .. placed .. " on this board." .. (mineShown and "" or "  Scroll to see it."))
        self.mine:Hide()
    elseif mine then
        self.place:SetText("")
        self.mine.run = mine
        FillRun(self.mine.cells, mine, bracket, me)
        self.mine.cells[4]:SetText("Your best: " .. self.mine.cells[4]:GetText())
        self.mine:Show()
    else
        self.place:SetText(board and "No run of yours on this board yet." or "")
        self.mine:Hide()
    end
end

-- The queue's buttons step aside while the board is up (each as it was when it comes back), so none shows through.
local hiddenUnder = {}
boardView:SetScript("OnShow", function(self)
    for _, child in ipairs({ finder:GetChildren() }) do
        if child ~= self and child:IsShown() then
            hiddenUnder[#hiddenUnder + 1] = child
            child:Hide()
        end
    end
end)
boardView:SetScript("OnHide", function()
    for index, child in ipairs(hiddenUnder) do
        child:Show()
        hiddenUnder[index] = nil
    end
end)

local function AskBoard()
    Send("BOARD," .. queue.tier .. "," .. boardView.bracket)
end

for _, tab in ipairs(boardView.tabs) do
    tab:SetScript("OnClick", function(self)
        boardView.bracket, boardView.offset = self.bracket, 0
        boardView:Refresh()
        AskBoard()
    end)
end
boardView:SetScript("OnMouseWheel", function(self, delta)
    self.offset = self.offset - delta
    self:Refresh()
end)

-- The board for a bracket (by default your group's size), the tier the queue is on.
OpenBoard = function(bracket)
    boardView.bracket = bracket or math.max(1, math.min(#BRACKETS, #Roster()))
    boardView.offset = 0
    boardView:Show()
    boardView:Refresh()
    AskBoard()
end

-- BS,<tier>,<bracket>  B,<rank>,<wave>,<cleared>,<seconds>,<legacy>,<date>,<size>,<a:b:c>  BM,<the same>  BE
local function ReadRun(fields)
    local names = {}
    for name in string.gmatch((fields[9] or "") .. ":", "([^:]*):") do
        names[#names + 1] = name ~= "" and name or "?"
    end
    return { rank = tonumber(fields[2]) or 0, wave = tonumber(fields[3]) or 0, cleared = fields[4] == "1",
        seconds = tonumber(fields[5]) or 0, legacy = fields[6] == "1", date = tonumber(fields[7]) or 0,
        size = tonumber(fields[8]) or 1, names = names }
end

local function OnBoardMessage(kind, fields)
    if kind == "BS" then
        pendingBoard = { key = (fields[2] or "1") .. ":" .. (fields[3] or "1"), rows = {} }
    elseif kind == "B" and pendingBoard then
        pendingBoard.rows[#pendingBoard.rows + 1] = ReadRun(fields)
    elseif kind == "BM" and pendingBoard then
        pendingBoard.mine = ReadRun(fields)
    elseif kind == "BE" and pendingBoard then
        boards[pendingBoard.key] = pendingBoard
        pendingBoard = nil
        if boardView:IsShown() then
            boardView:Refresh()
        end
    else
        return false
    end
    return true
end

finder:SetScript("OnShow", function(self)
    queue.why = nil
    queue.tier = EmberforgeFirepitTier == 2 and 2 or 1     -- the tier you last played
    boardView:Hide()
    self:Refresh()
    Send("STATE")
end)
finder:RegisterEvent("PARTY_MEMBERS_CHANGED")
finder:RegisterEvent("RAID_ROSTER_UPDATE")
finder:RegisterEvent("PLAYER_LEVEL_UP")
finder:SetScript("OnEvent", function(self)
    if self:IsShown() then
        self:Refresh()
    end
end)

-- Only our own keys: never StaticPopupDialogs itself. Writing the global from an addon (even to the same table) taints
-- it, and every Blizzard popup read through it runs tainted: their protected actions are blocked (Okay on "this item
-- will become non-tradeable" did nothing, so no poison or enchant could go on a freshly looted weapon).
StaticPopupDialogs["EMBERFORGE_FIREPIT_PROPOSAL"] = {
    text = "%s is taking your group into the Firepit%s. Waves come every 60 seconds and never stop: you fight until "
        .. "you all fall. Enter?",
    button1 = ACCEPT or "Accept",
    button2 = DECLINE or "Decline",
    OnAccept = function() Send("ACCEPT") end,
    OnCancel = function(_, _, reason)
        if reason ~= "override" then
            Send("DECLINE")
        end
    end,
    timeout = 40,
    whileDead = 1,
    hideOnEscape = 0,
}
-- The same ready check for something else (.fpraid's test raid: QP's <what>).
StaticPopupDialogs["EMBERFORGE_FIREPIT_RAID_PROPOSAL"] = {
    text = "%s is taking your group into %s. Ready?",
    button1 = READY or "Ready",
    button2 = NOT_READY or "Not Ready",
    OnAccept = StaticPopupDialogs["EMBERFORGE_FIREPIT_PROPOSAL"].OnAccept,
    OnCancel = StaticPopupDialogs["EMBERFORGE_FIREPIT_PROPOSAL"].OnCancel,
    timeout = 40,
    whileDead = 1,
    hideOnEscape = 0,
}

local function HideProposals()
    StaticPopup_Hide("EMBERFORGE_FIREPIT_RAID_PROPOSAL")
    StaticPopup_Hide("EMBERFORGE_FIREPIT_PROPOSAL")
end

-- In the group finder's place (it and Player vs. Player close; their tabs follow this window).
local function OpenFinder()
    for _, name in ipairs({ "LFDParentFrame", "PVPParentFrame" }) do
        local frame = _G[name]
        if frame and frame:IsShown() then
            HideUIPanel(frame)
        end
    end
    finder:Show()
end

local function OnQueueMessage(kind, fields)
    if OnBoardMessage(kind, fields) then
        return true
    end
    if kind == "OPEN" then
        OpenFinder()
    elseif kind == "S" then
        for index = 1, 4 do
            queue.best[index] = tonumber(fields[index + 1]) or 0
        end
        if fields[6] ~= "1" and queue.state == "proposal" then
            queue.state = nil
        end
        queue.level = tonumber(fields[7]) or queue.level
        queue.checkpoint = math.max(1, tonumber(fields[8]) or 1)
    elseif kind == "QP" then
        local what = fields[6] ~= "" and fields[6] or nil
        queue.state, queue.leader, queue.why, queue.answers = "proposal", fields[2], nil, {}
        queue.what = what
        if fields[2] ~= UnitName("player") then
            if PlaySound then
                PlaySound("ReadyCheck")
            end
            if what then
                StaticPopup_Show("EMBERFORGE_FIREPIT_RAID_PROPOSAL", fields[2], what)
            else
                local from = tonumber(fields[5]) or 1
                StaticPopup_Show("EMBERFORGE_FIREPIT_PROPOSAL", fields[2], from > 1 and (" from wave " .. from) or "")
            end
        end
    elseif kind == "QA" then
        queue.answers[fields[2] or "?"] = tonumber(fields[3]) or 0
    elseif kind == "QC" then
        local title = queue.what and "Ready check" or "The Firepit"
        queue.state, queue.answers, queue.why, queue.what = nil, {}, fields[2], nil
        HideProposals()
        DEFAULT_CHAT_FRAME:AddMessage("|cffff7f2a" .. title .. ":|r " .. (fields[2] or "the queue ended."))
    elseif kind == "QG" then
        queue.state, queue.answers, queue.why, queue.what = nil, {}, nil, nil
        HideProposals()
        finder:Hide()
    else
        return false
    end
    if finder:IsShown() then
        finder:Refresh()
    end
    return true
end

-- The eye -----------------------------------------------------------------------------------------------------------
-- The dungeon finder's eye on the minimap (MiniMapLFGFrame) shows only for the dungeon finder's own groups: in the
-- Firepit it shows too, its menu offering the way out. The dungeon finder's own uses of it are left as they were.

local FIREPIT_MAP_NAME = "The Firepit"     -- the client patch's Map.dbc (client-patch/hd/make_atmosphere.py)
local DEPTHS_MAP_NAME = "The Firepit Depths"    -- its lower ring, where the run goes on past wave 105
local MUSIC = "Interface\\AddOns\\Emberforge_Firepit\\PressurePoint.mp3"  -- the Firepit's own, on a loop inside
local inside = false
local eye = MiniMapLFGFrame
local eyeMenu = CreateFrame("Frame", "EmberforgeFirepitEyeMenu", UIParent, "UIDropDownMenuTemplate")

StaticPopupDialogs["EMBERFORGE_FIREPIT_EXIT"] = {
    text = "Leave the Firepit?\n\nIf the run is still going, you fall where you stand.",
    button1 = YES or "Yes",
    button2 = NO or "No",
    OnAccept = function() Send("EXIT") end,
    timeout = 0,
    whileDead = true,
    hideOnEscape = true,
}

local function Firepit()
    return inside and not (GetLFGMode and GetLFGMode())
end

local function UpdateEye()
    if not eye then
        return
    end
    if Firepit() then
        eye:Show()
        if EyeTemplate_StopAnimating and eye.eye then
            EyeTemplate_StopAnimating(eye.eye)
        end
    elseif not (GetLFGMode and GetLFGMode()) then
        eye:Hide()
    end
end

local function SetInside(now)
    if inside ~= now then
        inside = now
        UpdateEye()
        if now and PlayMusic then
            PlayMusic(MUSIC)
        elseif not now and StopMusic then
            StopMusic()
        end
    end
end

local function CheckInside()
    local name, kind = nil, nil
    if GetInstanceInfo then
        name, kind = GetInstanceInfo()
    end
    hudState.depths = name == DEPTHS_MAP_NAME and kind ~= "none"    -- the tracker's tier while counting down
    SetInside((name == FIREPIT_MAP_NAME or name == DEPTHS_MAP_NAME) and kind ~= "none")
end

local function EyeMenu()
    return {
        { text = FIREPIT_MAP_NAME, isTitle = true, notCheckable = true },
        { text = TELEPORT_OUT_OF_DUNGEON or "Teleport out of Dungeon", notCheckable = true,
          func = function() StaticPopup_Show("EMBERFORGE_FIREPIT_EXIT") end },
        { text = "Show last results", notCheckable = true,
          func = function() SlashCmdList.EMBERFORGEFIREPIT() end },
    }
end

if eye then
    local onEvent, onClick = eye:GetScript("OnEvent"), eye:GetScript("OnClick")
    local onEnter, onLeave = eye:GetScript("OnEnter"), eye:GetScript("OnLeave")
    eye:SetScript("OnEvent", function(...)
        if onEvent then
            onEvent(...)
        end
        UpdateEye()
    end)
    eye:SetScript("OnClick", function(self, button)
        if not Firepit() then
            return onClick and onClick(self, button)
        end
        PlaySound("igMainMenuOpen")
        EasyMenu(EyeMenu(), eyeMenu, self, 0, -5, "MENU")
    end)
    eye:SetScript("OnEnter", function(self)
        if not Firepit() then
            return onEnter and onEnter(self)
        end
        GameTooltip:SetOwner(self, "ANCHOR_LEFT")
        GameTooltip:SetText(FIREPIT_MAP_NAME)
        GameTooltip:AddLine("You are in the Firepit. Click to leave.", 1, 0.82, 0, 1)
        GameTooltip:Show()
    end)
    eye:SetScript("OnLeave", function(self)
        if onLeave then
            onLeave(self)
        end
        GameTooltip:Hide()
    end)
    if hooksecurefunc and MiniMapLFG_UpdateIsShown then
        hooksecurefunc("MiniMapLFG_UpdateIsShown", UpdateEye)    -- the dungeon finder's own calls
    end
end

-- Messages ----------------------------------------------------------------------------------------------------------

local pending

local function OnMessage(message)
    local fields = Split(message)
    local kind = fields[1]
    if OnQueueMessage(kind, fields) then
        return
    end
    if kind == "H" then
        SetInside(true)
        ShowHud(fields)
    elseif kind == "A" then
        HudNews(fields[2] or "", fields[3] == "1")
    elseif kind == "F" then
        ShowForces(fields)
    elseif kind == "PB" then
        hudState.best = tonumber(fields[2]) or 0
    elseif kind == "X" then
        local names = {}
        for i = 2, #fields do
            names[#names + 1] = fields[i]
        end
        ShowAffixes(names)
    elseif kind == "INTRO" then
        SetInside(true)
        ShowIntro()
    elseif kind == "RUN" then
        pending = { reached = tonumber(fields[2]) or 0, seconds = tonumber(fields[3]) or 0,
            size = tonumber(fields[4]) or 1, kills = tonumber(fields[5]) or 0, health = tonumber(fields[6]) or 100,
            start = tonumber(fields[7]) or 1, players = {} }
    elseif kind == "P" and pending then
        local n = function(i) return tonumber(fields[i]) or 0 end
        pending.players[#pending.players + 1] = {
            name = fields[2] or "?", level = n(3), peak = n(4), peakAlive = n(5), mostAlive = n(6), damage = n(7),
            healing = n(8), taken = n(9), kills = n(10), bossKills = n(11), hit = n(12), hitTaken = n(13),
            deaths = n(14), deathWave = n(15), rezzes = n(16), loot = n(17), killer = fields[18] or "",
            fell = n(14) * 1000 + n(15),
        }
    elseif kind == "END" and pending then
        run = pending
        pending = nil
        EmberforgeFirepitLast = run
        hud:Hide()
        results:Refresh()
        results:Show()
    end
end

-- The Firepit's windows sized together: the tracker, the recap and the queue (each from its own size), kept per
-- character (/firepit scale).
ApplyScale = function(scale)
    scale = tonumber(scale) or SCALE_DEFAULT
    scale = math.max(SCALE_MIN, math.min(SCALE_MAX, scale))
    EmberforgeFirepitScale = scale
    hud:SetScale(scale)
    results:SetScale(RESULTS_SCALE * scale)
    finder:SetScale(FINDER_SCALE * scale)
    return scale
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("ADDON_LOADED")
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("ZONE_CHANGED_NEW_AREA")
events:SetScript("OnEvent", function(_, event, prefix, message)
    if event == "PLAYER_ENTERING_WORLD" or event == "ZONE_CHANGED_NEW_AREA" then
        CheckInside()
    elseif event == "ADDON_LOADED" then
        if prefix == "Emberforge_Firepit" and EmberforgeFirepitLast then
            run = EmberforgeFirepitLast
        end
        if prefix == "Emberforge_Firepit" then
            ApplyScale(EmberforgeFirepitScale)
        end
    elseif prefix == PREFIX and message then
        OnMessage(message)
    end
end)

SLASH_EMBERFORGEFIREPIT1 = "/firepit"
SlashCmdList.EMBERFORGEFIREPIT = function(input)
    local word, value = (input or ""):match("^%s*(%a*)%s*(.-)%s*$")
    if word == "scale" then
        if value == "" then
            DEFAULT_CHAT_FRAME:AddMessage("|cffff7f2aThe Firepit:|r its windows are at " .. EmberforgeFirepitScale
                .. "; /firepit scale <" .. SCALE_MIN .. " to " .. SCALE_MAX .. "> to change it.")
            return
        end
        local scale = ApplyScale(value)
        hud:Show()
        hudState.seen = GetTime()
        DEFAULT_CHAT_FRAME:AddMessage("|cffff7f2aThe Firepit:|r windows at " .. scale .. ".")
        return
    end
    if #run.players == 0 then
        DEFAULT_CHAT_FRAME:AddMessage("|cffff7f2aThe Firepit:|r no run yet. Find the Firepit Keeper beside Silas "
            .. "Darkmoon in Stormwind or Orgrimmar.")
        return
    end
    results:Refresh()
    results:Show()
end

-- For the tests.
EmberforgeFirepitDebug = { intro = intro, hud = hud, results = results, rows = rows, headers = headers,
    OnMessage = OnMessage,
    Run = function() return run end, finder = finder, members = members, records = records,
    queueButton = queueButton, start = start, startPrev = startPrev, startNext = startNext,
    Inside = function() return inside end, tierTabs = tierTabs, lock = lock, board = boardView,
    boardLink = finder.boardLink, rewards = rewardButtons }
