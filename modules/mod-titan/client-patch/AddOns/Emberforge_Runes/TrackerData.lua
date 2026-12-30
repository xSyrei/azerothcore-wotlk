-- Emberforge Runes: the rune trackers' data. What each Legendary Rune builds up (the server reads it where the rune
-- keeps it and sends it: src/runes.cpp, Track), each tracker's settings and their defaults, the textures and fonts the
-- trackers can use (their own, the game's, and any other add-on's through LibSharedMedia), and share strings.
-- Trackers.lua draws them and has the editor.

EmberforgeTrackers = EmberforgeTrackers or {}
local T = EmberforgeTrackers

local ART = "Interface\\AddOns\\Emberforge_Runes\\Art\\"
local FONTS = "Interface\\AddOns\\Emberforge_Runes\\Fonts\\"
T.ART = ART

-- ---- What each rune tracks ------------------------------------------------------------------------------------
-- By rune id (src/runes.cpp RUNE_*), its keys as the server numbers them. kind: "count" (default), "pct" (a share of
-- 100), "time" (seconds left on a window or a mark: counted down here between messages), "ready" (seconds until a
-- recharge is back, shown filling up). marks: values worth seeing on the bar.
local GOLD, FEL, FROST, FIRE, SHADOW, NATURE, HOLY, BLOOD = { 1, 0.8, 0.3 }, { 0.45, 0.9, 0.2 },
    { 0.55, 0.82, 1 }, { 1, 0.45, 0.15 }, { 0.62, 0.36, 0.9 }, { 0.42, 0.82, 0.3 }, { 1, 0.9, 0.55 },
    { 0.85, 0.15, 0.2 }
T.CATALOG = {
    [23] = { { name = "Charges", color = { 0.3, 0.6, 1 } } },
    [24] = { { name = "Thunder", color = { 0.45, 0.7, 1 }, kind = "pct" } },
    [25] = { { name = "Wellspring", color = { 0.2, 0.65, 1 }, kind = "pct" } },
    [86] = { { name = "Teachings", color = { 0.35, 0.9, 0.65 } } },
    [87] = { { name = "Tide", color = { 0.25, 0.75, 0.95 }, kind = "pct" } },
    [29] = { { name = "Dawn Mark", color = GOLD, kind = "time" } },
    [30] = { { name = "Hollow Acolytes", color = SHADOW } },
    [31] = { { name = "Dawn", color = FIRE, kind = "time" }, { name = "Dusk", color = FROST, kind = "time" },
        { name = "Eclipse", color = GOLD, kind = "time" } },
    [32] = { { name = "Marked", color = { 0.6, 0.6, 0.85 }, kind = "time" } },
    [33] = { { name = "Spectral Beasts", color = { 0.45, 0.85, 0.7 } } },
    [34] = { { name = "Pressure", color = { 0.75, 0.45, 1 }, marks = { { 60, "Full" } } } },
    [35] = { { name = "Splinters", color = FROST } },
    [36] = { { name = "Kindling", color = FIRE }, { name = "Fire Blast charges", color = { 1, 0.75, 0.25 } } },
    [37] = { { name = "Place Star", color = { 0.7, 0.5, 1 } }, { name = "Stars", color = { 0.55, 0.65, 1 } } },
    [38] = { { name = "Star", color = HOLY } },
    [39] = { { name = "Owls", color = { 0.7, 0.8, 1 } } },
    [40] = { { name = "Marked", color = { 0.95, 0.85, 0.5 } } },
    [41] = { { name = "Ursoc's Guard", color = { 0.75, 0.52, 0.3 }, kind = "pct" } },
    [42] = { { name = "Rounds", color = FIRE } },
    [43] = { { name = "Tempo", color = { 0.4, 0.7, 1 } } },
    [93] = { { name = "Brands", color = FIRE, marks = { { 5, "Burst" } } } },
    [94] = { { name = "Heat", color = FIRE, marks = { { 10, "Blazing" } } } },
    [95] = { { name = "Static", color = { 0.53, 0.55, 1 } } },
    [44] = { { name = "Cinder Wound", color = FIRE, kind = "time" } },
    [45] = { { name = "Frozen Prey", color = FROST, kind = "time" } },
    [46] = { { name = "Crimson Links", color = BLOOD },
        { name = "Sanguine Recall", color = { 0.95, 0.35, 0.35 }, kind = "ready" } },
    [47] = { { name = "Command", color = { 0.85, 0.65, 0.3 }, kind = "time" },
        { name = "Held", color = FROST },
        { name = "Worldheart Anchored", color = NATURE, kind = "time" } },
    [48] = { { name = "Dark Intercession", color = SHADOW, kind = "ready" },
        { name = "Hollowed", color = { 0.5, 0.3, 0.75 }, kind = "time" } },
    [49] = { { name = "Rifts", color = { 0.55, 0.25, 0.75 } } },
    [50] = { { name = "Gale Force", color = FROST, marks = { { 5, "Storm" } } } },
    [51] = { { name = "Aim", color = { 0.55, 0.8, 0.35 } }, { name = "Loaded Arrows", color = { 0.94, 0.78, 0.43 } } },
    [89] = { { name = "Venom", color = NATURE } },
    [52] = { { name = "Benediction", color = BLOOD }, { name = "Echoes", color = { 0.95, 0.5, 0.5 } } },
    [53] = { { name = "Rejuvenation", color = NATURE } },
    [54] = { { name = "Iron", color = { 0.75, 0.75, 0.8 }, marks = { { 10, "Full" } } },
        { name = "Bulwark", color = { 0.55, 0.6, 0.7 }, kind = "time" } },
    [55] = { { name = "Beats", color = BLOOD } },
    [56] = { { name = "Husks", color = { 0.55, 0.75, 0.3 } }, { name = "Next Husk", color = SHADOW } },
    [57] = { { name = "Charges", color = FEL, marks = { { 5, "Momentum" } } } },
    [58] = { { name = "Wounds", color = BLOOD } },
    [59] = { { name = "Zeal", color = GOLD, marks = { { 4, "Momentum" } } } },
    [91] = { { name = "Guidance", color = GOLD, marks = { { 5, "Blade" } } } },
    [60] = { { name = "Burden", color = { 0.9, 0.75, 0.35 }, kind = "pct" } },
    [61] = { { name = "Cinders", color = FIRE } },
    [62] = { { name = "Vigils", color = { 0.8, 0.85, 1 } } },
    [63] = { { name = "Dragon Coils", color = { 0.35, 0.85, 0.6 } } },
    [64] = { { name = "Soul Fragments", color = SHADOW, marks = { { 4, "Soul Ward" } } } },
    [88] = { { name = "Embers", color = FIRE }, { name = "Branded enemies", color = { 1, 0.55, 0.2 } } },
    [65] = { { name = "Whispers", color = SHADOW, marks = { { 10, "Break" } } } },
    [66] = { { name = "Radiance", color = HOLY } },
    [67] = { { name = "Toxin", color = NATURE, marks = { { 6, "Relentless" } } } },
    [68] = { { name = "Shades", color = { 0.45, 0.35, 0.7 }, marks = { { 3, "Ambush" } } } },
    [69] = { { name = "Cyclones", color = { 0.75, 0.8, 0.85 } } },
    [70] = { { name = "Bombs", color = { 1, 0.55, 0.15 }, marks = { { 3, "Keg" } } } },
    [90] = { { name = "Ferocity", color = BLOOD, marks = { { 2, "Raptor" } } },
        { name = "Raptors", color = { 0.55, 0.75, 0.3 } } },
    [71] = { { name = "Fel Storms", color = FEL } },
    [72] = { { name = "Rot", color = { 0.55, 0.85, 0.2 }, marks = { { 10, "Ripe" } } } },
    [73] = { { name = "Magma", color = FIRE } },
    [74] = { { name = "Wild Imps", color = FEL, marks = { { 5, "Arrival" } } } },
    [75] = { { name = "Fervor", color = { 1, 0.6, 0.2 } } },
    [76] = { { name = "Sanctity", color = HOLY } },
    [77] = { { name = "Wraiths", color = { 0.5, 0.8, 0.9 } } },
    [78] = { { name = "Thorns", color = NATURE }, { name = "Nature's Fury", color = { 0.3, 0.9, 0.4 } } },
    [79] = { { name = "Soul Fragments", color = SHADOW } },
    [80] = { { name = "Fel Glaives", color = FEL } },
    [81] = { { name = "Spellbound", color = { 0.6, 0.6, 1 }, marks = { { 5, "Attuned" }, { 10, "Spellsteel" } } },
        { name = "Instant at", color = { 0.45, 0.75, 1 } } },
    [82] = { { name = "Spirits", color = { 0.9, 0.7, 0.4 } } },
    [83] = { { name = "Weave", color = SHADOW } },
    [84] = { { name = "Frostbite", color = FROST }, { name = "Glacial Storms", color = { 0.55, 0.85, 1 } } },
    [85] = { { name = "Words of Flame", color = FIRE } },
}

function T.Info(id)
    local rune, key = id:match("^(%d+):(%d+)$")
    local entries = T.CATALOG[tonumber(rune) or 0]
    local info = entries and entries[tonumber(key) or 0]
    return info or { name = "Tracker", color = GOLD }, tonumber(rune), tonumber(key)
end

-- The rune's icon (Catalog.lua's).
function T.Icon(rune)
    for _, entry in ipairs(EmberforgeRunesCatalog or {}) do
        if entry.id == rune and entry.icon then
            return "Interface\\Icons\\" .. entry.icon
        end
    end
    return "Interface\\Icons\\INV_Misc_QuestionMark"
end

function T.RuneName(rune)
    for _, entry in ipairs(EmberforgeRunesCatalog or {}) do
        if entry.id == rune then
            return (entry.name or ""):gsub("^Rune of the ", ""):gsub("^Rune of ", "")
        end
    end
    return "Rune " .. tostring(rune)
end

-- ---- Textures and fonts ---------------------------------------------------------------------------------------
-- The trackers' own first, then the game's, then whatever other add-ons share through LibSharedMedia (ElvUI,
-- WeakAuras, Details!, SharedMedia packs...). A setting keeps the name; "" is the skin's own.
local OWN = {
    statusbar = {
        { "Emberforge Glaze", ART .. "TrackerGlaze" },
        { "Emberforge Minimal", ART .. "TrackerMinimal" },
        { "Emberforge Striped", ART .. "TrackerStriped" },
        { "Emberforge Ember", ART .. "TrackerEmber" },
        { "Blizzard", "Interface\\TargetingFrame\\UI-StatusBar" },
        { "Blizzard Raid", "Interface\\RaidFrame\\Raid-Bar-Hp-Fill" },
        { "Blizzard Skills", "Interface\\PaperDollInfoFrame\\UI-Character-Skills-Bar" },
        { "Flat", "Interface\\Buttons\\WHITE8X8" },
    },
    font = {
        { "Friz Quadrata", "Fonts\\FRIZQT__.TTF" },
        { "Arial Narrow", "Fonts\\ARIALN.TTF" },
        { "Morpheus", "Fonts\\MORPHEUS.TTF" },
        { "Skurri", "Fonts\\skurri.ttf" },
        { "Emberforge Cinzel", FONTS .. "Cinzel-Bold.ttf" },
        { "Emberforge Marcellus", FONTS .. "Marcellus-Regular.ttf" },
        { "Emberforge Alegreya", FONTS .. "AlegreyaSans-Medium.ttf" },
        { "Emberforge Alegreya Bold", FONTS .. "AlegreyaSans-Bold.ttf" },
    },
}
T.OWN = OWN

function T.LSM()
    return LibStub and LibStub("LibSharedMedia-3.0", true)
end

-- Every choice of a kind ("statusbar", "font"): { name, path, shared }.
function T.Media(kind)
    local list, seen = {}, {}
    for _, entry in ipairs(OWN[kind]) do
        list[#list + 1] = { entry[1], entry[2] }
        seen[entry[1]] = true
    end
    local lsm = T.LSM()
    if lsm and lsm.List then
        local names = lsm:List(kind) or {}
        local shared = {}
        for _, name in ipairs(names) do
            if not seen[name] then
                local path = lsm:Fetch(kind, name, true)
                if path then
                    shared[#shared + 1] = { name, path, true }
                end
            end
        end
        table.sort(shared, function(a, b) return a[1]:lower() < b[1]:lower() end)
        for _, entry in ipairs(shared) do
            list[#list + 1] = entry
        end
    end
    return list
end

-- The path for a setting's name; the fallback when it is gone (an add-on that shared it was turned off).
function T.Resolve(kind, name, fallback)
    if name and name ~= "" then
        for _, entry in ipairs(OWN[kind]) do
            if entry[1] == name then
                return entry[2]
            end
        end
        local lsm = T.LSM()
        local path = lsm and lsm.Fetch and lsm:Fetch(kind, name, true)
        if path then
            return path
        end
    end
    return fallback
end

-- Ours, shared the other way: other add-ons can use the Emberforge textures and fonts too.
function T.ShareOwn()
    local lsm = T.LSM()
    if not (lsm and lsm.Register) or T.shared then
        return
    end
    T.shared = true
    for kind, entries in pairs(OWN) do
        for _, entry in ipairs(entries) do
            if entry[1]:find("^Emberforge") then
                lsm:Register(kind, entry[1], entry[2])
            end
        end
    end
end

-- ---- Settings -------------------------------------------------------------------------------------------------
-- EmberforgeTrackersDB (account wide): the skin, where the bars and the buff icons sit, and each tracker's look by
-- "<rune>:<key>" (only what differs from its defaults is meaningful, but all of it is kept).
T.SHOW = { "always", "combat", "active" }
T.SHOW_TEXT = { always = "Always", combat = "In combat", active = "When not empty" }

function T.Defaults(id)
    local info = T.Info(id)
    local kind = info.kind or "count"
    local right = kind == "pct" and "{pct}%" or kind == "time" and "{time}" or kind == "ready" and "{remain}"
        or "{value} / {max}"
    local marks = {}
    for _, mark in ipairs(info.marks or {}) do
        marks[#marks + 1] = { value = mark[1], label = mark[2], color = { 1, 0.86, 0.45 } }
    end
    return {
        texture = "", color = { info.color[1], info.color[2], info.color[3] }, bg = { 0.04, 0.03, 0.02, 0.8 },
        width = 220, height = 18, icon = "LEFT", spark = true, smooth = true,
        breaks = -1,                                -- -1: one a step when the bar counts 12 or fewer
        marks = marks,
        left = "{name}", center = "", right = right,
        font = "", size = 11, outline = true,
        recolorAt = 0, recolor = { 1, 0.3, 0.2 },
        glowFull = true,
        asBuff = false, buffText = kind == "pct" and "{pct}%" or "{time}",
        show = "always",
    }
end

local function Copy(value)
    if type(value) ~= "table" then
        return value
    end
    local copy = {}
    for k, v in pairs(value) do
        copy[k] = Copy(v)
    end
    return copy
end
T.Copy = Copy

function T.DB()
    EmberforgeTrackersDB = type(EmberforgeTrackersDB) == "table" and EmberforgeTrackersDB or {}
    local db = EmberforgeTrackersDB
    db.skin = db.skin or "auto"
    db.trackers = type(db.trackers) == "table" and db.trackers or {}
    if db.locked == nil then
        db.locked = true
    end
    db.scale = tonumber(db.scale) or 1
    db.spacing = tonumber(db.spacing) or 4
    return db
end

-- A tracker's settings, its defaults filling anything missing (a new setting, an older share string).
local checked = {}                                 -- id -> the settings table already filled (the bars ask often)

function T.Settings(id)
    local db = T.DB()
    local settings = db.trackers[id]
    if settings ~= nil and checked[id] == settings then
        return settings
    end
    if type(settings) ~= "table" then
        settings = {}
        db.trackers[id] = settings
    end
    for key, value in pairs(T.Defaults(id)) do
        if settings[key] == nil or type(settings[key]) ~= type(value) then
            settings[key] = Copy(value)
        end
    end
    checked[id] = settings
    return settings
end

function T.Reset(id)
    T.DB().trackers[id] = nil
    return T.Settings(id)
end

-- ---- Text ------------------------------------------------------------------------------------------------------
function T.Number(value)
    value = math.floor((tonumber(value) or 0) * 10 + 0.5) / 10
    if value == math.floor(value) then
        return tostring(value)
    end
    return string.format("%.1f", value)
end

function T.Time(seconds)
    seconds = tonumber(seconds) or 0
    if seconds <= 0 then
        return ""
    elseif seconds >= 60 then
        return string.format("%d:%02d", math.floor(seconds / 60), math.floor(seconds % 60))
    elseif seconds >= 10 then
        return string.format("%ds", math.floor(seconds + 0.5))
    end
    return string.format("%.1fs", seconds)
end

T.TOKENS = { "{name}", "{value}", "{max}", "{pct}", "{missing}", "{time}", "{remain}" }

-- {name} {value} {max} {pct} {missing} {time} (left on its aura or window) {remain} (until full: "Ready").
function T.Format(text, name, value, most, left)
    if not text or text == "" then
        return ""
    end
    value, most = tonumber(value) or 0, tonumber(most) or 0
    local pct = most > 0 and math.floor(value * 100 / most + 0.5) or 0
    local remain = most - value
    local values = {
        name = name or "", value = T.Number(value), max = T.Number(most), pct = tostring(pct),
        missing = T.Number(math.max(0, remain)), time = T.Time(left),
        remain = remain <= 0.05 and "Ready" or T.Time(remain),
    }
    return (text:gsub("{(%a+)}", function(token)
        return values[token]
    end))
end

-- ---- Messages ---------------------------------------------------------------------------------------------------
-- T,<rune>:<key>:<value>:<most>:<sec left>;...  ->  { { id, rune, key, value, most, left }, ... }
function T.Parse(message)
    local list = {}
    local body = message:match("^T,(.*)$")
    if not body then
        return list
    end
    for entry in body:gmatch("[^;]+") do
        local rune, key, value, most, left = entry:match("^(%d+):(%d+):([%d%.%-]+):([%d%.%-]+):([%d%.%-]+)$")
        if rune then
            list[#list + 1] = { id = rune .. ":" .. key, rune = tonumber(rune), key = tonumber(key),
                value = tonumber(value) or 0, most = tonumber(most) or 0, left = tonumber(left) or 0 }
        end
    end
    return list
end

-- ---- Share strings ------------------------------------------------------------------------------------------------
-- "EFT1:" and a tracker's settings, written so they read back exactly and never run as code.
local function Encode(value, out)
    local kind = type(value)
    if kind == "number" then
        out[#out + 1] = "n" .. T.Number(value) .. ";"
    elseif kind == "string" then
        out[#out + 1] = "s" .. #value .. ":" .. value
    elseif kind == "boolean" then
        out[#out + 1] = value and "b1" or "b0"
    elseif kind == "table" then
        out[#out + 1] = "t"
        local keys = {}
        for key in pairs(value) do
            keys[#keys + 1] = key
        end
        table.sort(keys, function(a, b) return tostring(a) < tostring(b) end)
        for _, key in ipairs(keys) do
            Encode(key, out)
            Encode(value[key], out)
        end
        out[#out + 1] = "e"
    end
end

local function Decode(text, at, depth)
    if depth > 6 then
        return nil, at
    end
    local tag = text:sub(at, at)
    if tag == "n" then
        local stop = text:find(";", at, true)
        if not stop then
            return nil, at
        end
        return tonumber(text:sub(at + 1, stop - 1)), stop + 1
    elseif tag == "s" then
        local colon = text:find(":", at, true)
        local length = colon and tonumber(text:sub(at + 1, colon - 1))
        if not length or length > 300 then
            return nil, at
        end
        return text:sub(colon + 1, colon + length), colon + length + 1
    elseif tag == "b" then
        return text:sub(at + 1, at + 1) == "1", at + 2
    elseif tag == "t" then
        local result, count = {}, 0
        at = at + 1
        while text:sub(at, at) ~= "e" do
            if at > #text or count > 200 then
                return nil, at
            end
            local key, value
            key, at = Decode(text, at, depth + 1)
            if key == nil then
                return nil, at
            end
            value, at = Decode(text, at, depth + 1)
            if value == nil then
                return nil, at
            end
            result[key] = value
            count = count + 1
        end
        return result, at + 1
    end
    return nil, at
end

function T.Export(settings)
    local out = { "EFT1:" }
    Encode(settings, out)
    return table.concat(out)
end

-- The settings in a share string, checked against what a tracker has (nothing else is taken), or nil.
function T.Import(text, id)
    text = (text or ""):gsub("^%s+", ""):gsub("%s+$", "")
    local body = text:match("^EFT1:(.*)$")
    if not body then
        return nil
    end
    local value = Decode(body, 1, 0)
    if type(value) ~= "table" then
        return nil
    end
    local settings = T.Defaults(id)
    for key, default in pairs(settings) do
        if type(value[key]) == type(default) then
            settings[key] = value[key]
        end
    end
    return settings
end
