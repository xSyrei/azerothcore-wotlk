-- Emberforge Transmog: the Transmogrifier window's state, apart from any frame (tests/transmog_test.lua plays it).
--
-- The server (src/transmog_window.cpp, prefix EFTM) sends what each slot wears (S), the outfits (O ... END) and the
-- results (R); the window keeps the changes picked but not applied yet (pending), prices them, and sends them all at
-- once (APPLY). Slots are the server's equipment slots (0 head ... 18 tabard); a look is an item entry, 0 for the
-- item's own look, 1 for hidden.

EmberforgeTransmogLogic = {}
local T = EmberforgeTransmogLogic

T.HIDDEN = 1
T.NEW_OUTFIT = 255
T.NAME_MAX = 24                                          -- letters in an outfit's name

-- The window's slot buttons: the equipment slot, the catalog section (armor; weapons pick among sections), the
-- label, where the button sits and the paperdoll slot it takes its empty art from.
T.SLOTS = {
    { slot = 0, key = "HEAD", label = "Head", side = "left", art = "HeadSlot" },
    { slot = 2, key = "SHOULDER", label = "Shoulder", side = "left", art = "ShoulderSlot" },
    { slot = 14, key = "BACK", label = "Back", side = "left", art = "BackSlot" },
    { slot = 4, key = "CHEST", label = "Chest", side = "left", art = "ChestSlot" },
    { slot = 3, key = "SHIRT", label = "Shirt", side = "left", art = "ShirtSlot" },
    { slot = 18, key = "TABARD", label = "Tabard", side = "left", art = "TabardSlot" },
    { slot = 8, key = "WRIST", label = "Wrist", side = "left", art = "WristSlot" },
    { slot = 9, key = "HANDS", label = "Hands", side = "right", art = "HandsSlot" },
    { slot = 5, key = "WAIST", label = "Waist", side = "right", art = "WaistSlot" },
    { slot = 6, key = "LEGS", label = "Legs", side = "right", art = "LegsSlot" },
    { slot = 7, key = "FEET", label = "Feet", side = "right", art = "FeetSlot" },
    { slot = 15, weapon = "MAINHAND", label = "Main Hand", side = "bottom", art = "MainHandSlot" },
    { slot = 16, weapon = "OFFHAND", label = "Off Hand", side = "bottom", art = "SecondaryHandSlot" },
    { slot = 17, weapon = "RANGED", label = "Ranged", side = "bottom", art = "RangedSlot" },
}
T.BY_SLOT = {}
for _, info in ipairs(T.SLOTS) do
    T.BY_SLOT[info.slot] = info
end

-- The weapon sections each hand takes (the catalog's keys): any melee weapon in either hand, shields and held in
-- off-hand items too in the off hand, every ranged weapon in the ranged slot.
T.MELEE = { "AXE1H", "AXE2H", "MACE1H", "MACE2H", "SWORD1H", "SWORD2H", "DAGGER", "FIST", "POLEARM", "STAFF",
    "FISHING", "MISCWEAPON" }
T.OFF_HAND_ONLY = { "SHIELD", "HELD" }
T.RANGED = { "BOW", "CROSSBOW", "GUN", "WAND", "THROWN" }

local WEAPON_SECTION = { [0] = "AXE1H", [1] = "AXE2H", [2] = "BOW", [3] = "GUN", [4] = "MACE1H", [5] = "MACE2H",
    [6] = "POLEARM", [7] = "SWORD1H", [8] = "SWORD2H", [10] = "STAFF", [13] = "FIST", [14] = "MISCWEAPON",
    [15] = "DAGGER", [16] = "THROWN", [18] = "CROSSBOW", [19] = "WAND", [20] = "FISHING" }
local ITEM_CLASS_WEAPON, ITEM_CLASS_ARMOR = 2, 4
local INVTYPE_SHIELD, INVTYPE_HOLDABLE = 14, 23

-- The sections a slot's looks come from.
function T.Sections(slot)
    local info = T.BY_SLOT[slot]
    if not info then
        return {}
    end
    if info.key then
        return { info.key }
    end
    local list = {}
    local from = info.weapon == "RANGED" and T.RANGED or T.MELEE
    for _, key in ipairs(from) do
        list[#list + 1] = key
    end
    if info.weapon == "OFFHAND" then
        for _, key in ipairs(T.OFF_HAND_ONLY) do
            list[#list + 1] = key
        end
    end
    return list
end

-- The catalog section of an item (class, subclass, inventory type), or nil.
function T.SectionOf(class, subclass, inventoryType)
    if class == ITEM_CLASS_WEAPON then
        return WEAPON_SECTION[subclass]
    elseif class == ITEM_CLASS_ARMOR and inventoryType == INVTYPE_SHIELD then
        return "SHIELD"
    elseif class == ITEM_CLASS_ARMOR and inventoryType == INVTYPE_HOLDABLE then
        return "HELD"
    end
end

-- The window slot a section's pieces go to (a set's pieces).
function T.SlotOfSection(key)
    for _, info in ipairs(T.SLOTS) do
        if info.key == key then
            return info.slot
        end
    end
    for _, candidate in ipairs(T.RANGED) do
        if candidate == key then
            return 17
        end
    end
    for _, candidate in ipairs(T.OFF_HAND_ONLY) do
        if candidate == key then
            return 16
        end
    end
    for _, candidate in ipairs(T.MELEE) do
        if candidate == key then
            return 15
        end
    end
end

-- State ---------------------------------------------------------------------------------------------------------------
function T.New()
    return {
        slots = {},                                      -- slot -> { item, fake, price, display, class, subclass, inv }
        pending = {},                                    -- slot -> look not applied yet
        outfits = {},                                    -- { id, name, look = { [slot] = entry } }, by id
        cfg = { outfits = 0, hide = true, hideFree = true },
    }
end

local function Split(text, limit)
    local fields, start = {}, 1
    while true do
        if limit and #fields == limit - 1 then
            fields[#fields + 1] = text:sub(start)
            return fields
        end
        local comma = text:find(",", start, true)
        if not comma then
            fields[#fields + 1] = text:sub(start)
            return fields
        end
        fields[#fields + 1] = text:sub(start, comma - 1)
        start = comma + 1
    end
end

-- "0:123;14:1" <-> { [0] = 123, [14] = 1 }
function T.DecodeLook(text)
    local look = {}
    for slot, entry in (text or ""):gmatch("(%d+):(%d+)") do
        look[tonumber(slot)] = tonumber(entry)
    end
    return look
end

function T.EncodeLook(look)
    local slots = {}
    for slot, entry in pairs(look) do
        if entry and entry ~= 0 then
            slots[#slots + 1] = slot
        end
    end
    table.sort(slots)
    local parts = {}
    for _, slot in ipairs(slots) do
        parts[#parts + 1] = slot .. ":" .. look[slot]
    end
    return table.concat(parts, ";")
end

function T.Applied(state, slot)
    local info = state.slots[slot]
    return info and info.fake or 0
end

function T.HasItem(state, slot)
    local info = state.slots[slot]
    return info ~= nil and info.item ~= 0
end

-- Pending changes that no longer change anything (applied meanwhile, or the slot emptied) are dropped.
function T.Prune(state)
    for slot, value in pairs(state.pending) do
        if not T.HasItem(state, slot) or value == T.Applied(state, slot) then
            state.pending[slot] = nil
        end
    end
end

-- Reads one message from the server; returns what it was ("cfg", "open", "slot", "outfit", "state", "applied",
-- "saved", "error") and its detail.
function T.Read(state, message)
    local tag = message:match("^(%u+)")
    if tag == "CFG" then
        local f = Split(message)
        state.cfg = { outfits = tonumber(f[2]) or 0, hide = f[3] == "1", hideFree = f[4] == "1" }
        return "cfg"
    elseif tag == "OPEN" then
        return "open", message:sub(6)
    elseif tag == "S" then
        local f = Split(message)
        local slot = tonumber(f[2])
        if slot then
            state.slots[slot] = { item = tonumber(f[3]) or 0, fake = tonumber(f[4]) or 0, price = tonumber(f[5]) or 0,
                display = tonumber(f[6]) or 0, class = tonumber(f[7]) or 0, subclass = tonumber(f[8]) or 0,
                inv = tonumber(f[9]) or 0 }
        end
        return "slot", slot
    elseif tag == "O" then
        local f = Split(message, 4)
        local id = tonumber(f[2])
        if id then
            state.incoming = state.incoming or {}
            state.incoming[#state.incoming + 1] = { id = id, look = T.DecodeLook(f[3]), name = f[4] or "" }
        end
        return "outfit", id
    elseif tag == "END" then
        state.outfits = state.incoming or {}
        state.incoming = nil
        table.sort(state.outfits, function(a, b) return a.id < b.id end)
        T.Prune(state)
        return "state"
    elseif tag == "R" then
        local f = Split(message, 3)
        if f[2] == "OK" then
            return "applied", tonumber(f[3]) or 0
        elseif f[2] == "SAVED" then
            return "saved", tonumber(f[3])
        end
        return "error", f[3] or ""
    end
end

-- The look a slot shows: the pending one, else what it wears now.
function T.Effective(state, slot)
    local value = state.pending[slot]
    if value ~= nil then
        return value
    end
    return T.Applied(state, slot)
end

-- Picks a look for a slot (0: its own look, HIDDEN, or an item entry); a change back to what it wears is no change.
-- False if the slot can't take it (nothing worn there, or hiding is off).
function T.SetPending(state, slot, value)
    if not T.HasItem(state, slot) or not T.BY_SLOT[slot] then
        return false
    end
    if value == T.HIDDEN and not state.cfg.hide then
        return false
    end
    if value == T.Applied(state, slot) then
        state.pending[slot] = nil
    else
        state.pending[slot] = value
    end
    return true
end

function T.Revert(state, slot)
    state.pending[slot] = nil
end

function T.RevertAll(state)
    state.pending = {}
end

function T.IsPending(state, slot)
    return state.pending[slot] ~= nil
end

function T.HasPending(state)
    return next(state.pending) ~= nil
end

-- What the pending changes cost (copper) and how many there are: a new look costs the slot's price, the item's own
-- look nothing, hiding nothing when hiding is free.
function T.Cost(state)
    local total, count = 0, 0
    for slot, value in pairs(state.pending) do
        local info = state.slots[slot]
        count = count + 1
        if info and value ~= 0 and not (value == T.HIDDEN and state.cfg.hideFree) then
            total = total + (info.price or 0)
        end
    end
    return total, count
end

-- "APPLY,0:123;14:0" (every pending change, by slot), or nil when there is none.
function T.EncodeApply(state)
    local slots = {}
    for slot in pairs(state.pending) do
        slots[#slots + 1] = slot
    end
    if #slots == 0 then
        return nil
    end
    table.sort(slots)
    local parts = {}
    for _, slot in ipairs(slots) do
        parts[#parts + 1] = slot .. ":" .. state.pending[slot]
    end
    return "APPLY," .. table.concat(parts, ";")
end

-- The whole look the window shows (what's worn with the pending changes over it), for saving as an outfit.
function T.CurrentLook(state)
    local look = {}
    for _, info in ipairs(T.SLOTS) do
        if T.HasItem(state, info.slot) then
            local value = T.Effective(state, info.slot)
            if value ~= 0 then
                look[info.slot] = value
            end
        end
    end
    return look
end

-- An outfit's pieces become pending changes (slots it has nothing for, or with nothing worn, stay as they are).
function T.LoadOutfit(state, outfit)
    local count = 0
    for slot, value in pairs(outfit.look or {}) do
        if T.SetPending(state, slot, value) then
            count = count + 1
        end
    end
    return count
end

-- The outfit that is the look worn now, if one is (every piece it has is worn, and nothing else is transmogrified).
function T.WornOutfit(state)
    for _, outfit in ipairs(state.outfits) do
        local same = next(outfit.look) ~= nil
        for slot, value in pairs(outfit.look) do
            if T.Applied(state, slot) ~= value then
                same = false
            end
        end
        for _, info in ipairs(T.SLOTS) do
            if T.Applied(state, info.slot) ~= 0 and outfit.look[info.slot] == nil then
                same = false
            end
        end
        if same then
            return outfit.id
        end
    end
end

function T.Outfit(state, id)
    for _, outfit in ipairs(state.outfits) do
        if outfit.id == id then
            return outfit
        end
    end
end

-- A name as the server takes it: trimmed, at most NAME_MAX letters, without quotes, backslashes, bars or commas'
-- trouble (commas are fine: the name is the message's last field).
function T.CleanName(name)
    name = (name or ""):gsub("[\"\\|%c]", ""):gsub("^%s+", ""):gsub("%s+$", "")
    local letters, cut = 0, #name
    for position in name:gmatch("()[^\128-\191]") do
        letters = letters + 1
        if letters > T.NAME_MAX then
            cut = position - 1
            break
        end
    end
    return name:sub(1, cut)
end

function T.EncodeSave(id, look, name)
    return "OSAVE," .. (id or T.NEW_OUTFIT) .. "," .. T.EncodeLook(look) .. "," .. T.CleanName(name)
end

-- The item to wear a look with: the first of its items the account has (or nil).
function T.PickItem(look, collected, preferred)
    if preferred and collected[preferred] then
        return preferred
    end
    for index = 4, #look do
        if collected[look[index]] then
            return look[index]
        end
    end
end

-- A set's pieces: { slot, entry (one of the account's with that look, else the set's own), collected }. lookOf and
-- keyOf: the catalog's item -> look and item -> section.
function T.SetPieces(set, lookOf, keyOf, collected)
    local pieces = {}
    for index = 3, #set do
        local entry = set[index]
        local slot = T.SlotOfSection(keyOf(entry) or "")
        if slot then
            local look = lookOf(entry)
            local have = look and T.PickItem(look, collected, entry)
            pieces[#pieces + 1] = { slot = slot, entry = have or entry, collected = have ~= nil }
        end
    end
    return pieces
end

-- A set's collected pieces become pending changes; returns how many.
function T.ApplySet(state, pieces)
    local count = 0
    for _, piece in ipairs(pieces) do
        if piece.collected and T.SetPending(state, piece.slot, piece.entry) then
            count = count + 1
        end
    end
    return count
end

-- Copper as gold, silver and copper.
function T.Money(copper)
    copper = math.max(0, math.floor(copper or 0))
    return math.floor(copper / 10000), math.floor(copper / 100) % 100, copper % 100
end
