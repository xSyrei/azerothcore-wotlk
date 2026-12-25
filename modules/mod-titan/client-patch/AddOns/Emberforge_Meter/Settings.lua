-- Emberforge Meter: the saved settings, per character (EmberforgeMeterDB). Pages of the settings window (Options.lua)
-- read and write them by path ("bars.height"); every change is applied at once to every window (M.ApplyAll, set by
-- Window.lua). The first version kept one window's place, size, mode and lock at the top of the table: it becomes
-- window 1.
local M = EmberforgeMeter

M.DB_VERSION = 2

M.DEFAULTS = {
    general = { interval = 0.25, wheel = 2, numbers = "short", timeMeasure = "active", segments = 10,
        erase = "manual", reportLines = 10 },
    bars = { height = 20, fontSize = 13, spacing = 1, texture = "flat", outline = "shadow", icons = true,
        rank = true, total = true, perSecond = true, percent = true, ownColor = { 0.98, 0.72, 0.24 } },
    title = { fontSize = 12, mode = true, segment = true, report = true, reset = true, settings = true,
        close = true },
    window = { alpha = 0.8, border = true, scale = 1, locked = false, clickThrough = false },
    tooltips = { anchor = "side", spells = 6 },
    options = { scale = 1 },
}

-- A window's saved state; x and y are its bottom left corner (UIParent's coordinates at the window's scale).
function M.NewWindowConf(mode)
    return { mode = mode or "damage", segment = 0, width = 300, height = nil, hidden = false }
end

local function Fill(target, defaults)
    for key, value in pairs(defaults) do
        if type(value) == "table" then
            if type(target[key]) ~= "table" then
                target[key] = {}
            end
            Fill(target[key], value)
        elseif target[key] == nil then
            target[key] = value
        end
    end
end

-- The first version's modes were numbered.
local OLD_MODES = { "damage", "dps", "healing", "taken" }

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
    Fill(db, M.DEFAULTS)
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
