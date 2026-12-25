-- Emberforge Meter: the saved settings, per character (EmberforgeMeterDB). Pages of the settings window (Options.lua)
-- read and write them by path ("bars.height"); every change is applied at once to every window (M.ApplyAll, set by
-- Window.lua). The first version kept one window's place, size, mode and lock at the top of the table: it becomes
-- window 1. Version 3 split the text settings off the bars (rows: `text`; title bar: `title`) and made the bars darker
-- by default.
local M = EmberforgeMeter

M.DB_VERSION = 3

M.DEFAULTS = {
    general = { interval = 0.25, wheel = 2, numbers = "short", timeMeasure = "active", segments = 10,
        erase = "manual", reportLines = 10 },
    -- alpha: the fill's opacity; brightness and saturation: multipliers on its colour (M.BarColor); track: the faint
    -- full-width strip behind each bar; iconSize: the icon's share of the row height. colorBy: "palette" (a colour
    -- per name, spells their school's) or "single" (singleColor for every row); ownColored: your own bar ownColor.
    bars = { height = 20, spacing = 1, alpha = 0.85, brightness = 0.6, saturation = 1, track = 0.05,
        texture = "flat", colorBy = "palette", singleColor = { 0.30, 0.45, 0.65 }, ownColored = true,
        ownColor = { 0.98, 0.72, 0.24 }, icons = true, iconSize = 1,
        rank = true, total = true, perSecond = true, percent = true },
    -- A text style (rows, and the title bar's): font key (M.FONTS), size, bold, italic, outline ("none", "thin",
    -- "thick", "mono"), shadow and its strength (the shadow's alpha), colour; rows also a muted colour (rank and
    -- brackets).
    text = { font = "barlow", size = 13, bold = false, italic = false, outline = "thin", shadow = true,
        shadowStrength = 0.8, color = { 1, 1, 1 }, muted = { 0.80, 0.78, 0.74 } },
    title = { font = "friz", size = 13, bold = false, italic = false, outline = "none", shadow = true,
        shadowStrength = 1, color = { 1.0, 0.82, 0.38 },
        mode = true, segment = true, report = false, reset = false, settings = true, close = true },
    window = { alpha = 0.8, border = true, scale = 1, locked = false, clickThrough = false },
    tooltips = { anchor = "side", spells = 6 },
    options = { scale = 1 },
}

-- Fonts: the client's own (one file: Bold falls back to a thick outline, no Italic) and the families shipped in
-- Fonts/ (a file per weight and slant; their licences beside them).
local OWN = "Interface\\AddOns\\Emberforge_Meter\\Fonts\\"
M.FONTS = {
    { key = "barlow", name = "Barlow Semi Condensed", files = { OWN .. "BarlowSemiCondensed-Regular.ttf",
        OWN .. "BarlowSemiCondensed-Bold.ttf", OWN .. "BarlowSemiCondensed-Italic.ttf",
        OWN .. "BarlowSemiCondensed-BoldItalic.ttf" } },
    { key = "opensans", name = "Open Sans", files = { OWN .. "OpenSans-Regular.ttf", OWN .. "OpenSans-Bold.ttf",
        OWN .. "OpenSans-Italic.ttf", OWN .. "OpenSans-BoldItalic.ttf" } },
    { key = "arialn", name = "Arial Narrow", path = "Fonts\\ARIALN.TTF" },
    { key = "friz", name = "Friz Quadrata", path = "Fonts\\FRIZQT__.TTF" },
    { key = "skurri", name = "Skurri", path = "Fonts\\skurri.ttf" },
    { key = "morpheus", name = "Morpheus", path = "Fonts\\MORPHEUS.TTF" },
}
M.FONT_BY_KEY = {}
for _, font in ipairs(M.FONTS) do
    M.FONT_BY_KEY[font.key] = font
end

-- Whether a font has real bold and italic files (else Bold is a thick outline and Italic is unavailable).
function M.FontHasStyles(key)
    local font = M.FONT_BY_KEY[key or ""]
    return font ~= nil and font.files ~= nil
end

-- The file for a font key, bold and italic, and whether bold must be faked with a thick outline.
function M.FontFile(key, bold, italic)
    local font = M.FONT_BY_KEY[key or ""] or M.FONT_BY_KEY.arialn
    if font.files then
        return font.files[1 + (bold and 1 or 0) + (italic and 2 or 0)], false
    end
    return font.path, bold and true or false
end

local OUTLINE_FLAGS = { none = "", thin = "OUTLINE", thick = "THICKOUTLINE", mono = "MONOCHROME" }

-- Pure: a text style's font file, SetFont flags, and shadow (x, y, alpha; alpha 0 when off).
function M.TextStyle(style)
    local path, fakeBold = M.FontFile(style.font, style.bold, style.italic)
    local flags = OUTLINE_FLAGS[style.outline or "none"] or ""
    if fakeBold then
        flags = "THICKOUTLINE"
    end
    local alpha = style.shadow and math.max(0, math.min(1, style.shadowStrength or 1)) or 0
    return path, flags, 1, -1, alpha
end

local function Clamp(value)
    return value < 0 and 0 or (value > 1 and 1 or value)
end

-- Pure: a bar's colour after the Bars page: saturation (towards its own grey, Rec. 601 luma; 0 grey, 1 as is, more
-- is richer), then brightness, each channel kept in 0..1; and the fill's alpha.
function M.BarColor(color, b)
    local r, g, bl = color[1], color[2], color[3]
    local sat, bright = b.saturation or 1, b.brightness or 1
    local grey = 0.299 * r + 0.587 * g + 0.114 * bl
    r, g, bl = grey + (r - grey) * sat, grey + (g - grey) * sat, grey + (bl - grey) * sat
    return Clamp(r * bright), Clamp(g * bright), Clamp(bl * bright), Clamp(b.alpha or 1)
end

-- "|cffRRGGBB" for a 0..1 colour.
function M.ColorCode(c)
    return string.format("|cff%02x%02x%02x", math.floor(Clamp(c[1]) * 255 + 0.5),
        math.floor(Clamp(c[2]) * 255 + 0.5), math.floor(Clamp(c[3]) * 255 + 0.5))
end

-- A window's saved state; x and y are its bottom left corner (UIParent's coordinates at the window's scale).
function M.NewWindowConf(mode)
    return { mode = mode or "damage", segment = 0, width = 300, height = nil, hidden = false }
end

local function Copy(value)
    if type(value) ~= "table" then
        return value
    end
    local out = {}
    for k, v in pairs(value) do
        out[k] = Copy(v)
    end
    return out
end

local function Fill(target, defaults)
    for key, value in pairs(defaults) do
        if type(value) == "table" then
            if type(target[key]) ~= "table" then
                target[key] = Copy(value)
            elseif #value == 0 then
                Fill(target[key], value)                -- a section (a colour is kept whole)
            end
        elseif target[key] == nil then
            target[key] = value
        end
    end
end

-- The first version's modes were numbered.
local OLD_MODES = { "damage", "dps", "healing", "taken" }

-- Version 2 to 3: the row text's size and edge move to `text`, the title's size to `title.size`. Values left at the
-- old defaults take the new ones (larger title, outlined row text, fewer title buttons), others are kept.
local function From2(db)
    local bars, title = db.bars or {}, db.title or {}
    db.text = db.text or {}
    if bars.fontSize and bars.fontSize ~= 13 then
        db.text.size = bars.fontSize
    end
    if bars.outline == "outline" then
        db.text.outline = "thin"
    end
    if title.fontSize and title.fontSize ~= 12 then
        title.size = title.fontSize
    end
    if title.mode ~= false and title.segment ~= false and title.report ~= false and title.reset ~= false
        and title.settings ~= false and title.close ~= false then
        title.report, title.reset = false, false   -- all six (the old default): room for the fight's name
    end
    bars.fontSize, bars.outline, title.fontSize = nil, nil, nil
end

-- Brings a saved table (of any version) to this one's shape, in place. Returns it.
function M.Migrate(db)
    db = db or {}
    if not db.version then
        local old = db.point or db.mode or db.width or db.height or db.locked ~= nil or db.hidden ~= nil
        db.windows = db.windows or {}
        if old then
            local conf = M.NewWindowConf(OLD_MODES[db.mode or 1] or "damage")
            conf.segment = db.segment == -1 and -1 or 0
            conf.width, conf.height, conf.hidden = db.width or conf.width, db.height, db.hidden and true or false
            conf.oldPoint = db.point                -- placed where it was, then saved as x and y
            db.windows[1] = conf
            db.window = db.window or {}
            db.window.locked = db.locked and true or false
        end
        db.point, db.mode, db.segment, db.width, db.height, db.locked, db.hidden = nil, nil, nil, nil, nil, nil, nil
        db.version = M.DB_VERSION
    end
    if db.version < 3 then
        From2(db)
        db.version = 3
    end
    Fill(db, M.DEFAULTS)
    if not M.FONT_BY_KEY[db.text.font] then
        db.text.font = M.DEFAULTS.text.font
    end
    if not M.FONT_BY_KEY[db.title.font] then
        db.title.font = M.DEFAULTS.title.font
    end
    db.windows = db.windows or {}
    if #db.windows == 0 then
        db.windows[1] = M.NewWindowConf("damage")
    end
    for _, conf in ipairs(db.windows) do
        if not M.MODE_BY_KEY[conf.mode or ""] then
            conf.mode = "damage"
        end
        conf.segment = conf.segment == -1 and -1 or 0
    end
    return db
end

M.db = M.Migrate({})
M.opts = M.db.general

function M.LoadSettings()
    EmberforgeMeterDB = M.Migrate(EmberforgeMeterDB)
    M.db = EmberforgeMeterDB
    M.opts = M.db.general
    M.SELF_COLOR = M.db.bars.ownColor
end
M.SELF_COLOR = M.db.bars.ownColor

-- "bars.height" -> M.db.bars, "height".
local function Resolve(path)
    local node, key = M.db, nil
    for part in path:gmatch("[^%.]+") do
        if key then
            node = node[key]
        end
        key = part
    end
    return node, key
end

function M.GetOption(path)
    local node, key = Resolve(path)
    return node and node[key]
end

-- Saves a setting and applies it to every window at once.
function M.SetOption(path, value)
    local node, key = Resolve(path)
    if not node then
        return
    end
    node[key] = value
    if path == "general.segments" then
        M.Trim()
    elseif path == "bars.ownColor" then
        M.SELF_COLOR = value
    end
    M.Touch()
    if M.ApplyAll then
        M.ApplyAll()
    end
end
