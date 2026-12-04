-- Emberforge Firepit: a linked Fireforged or Smoldering Cache piece's extra effects on its tooltip.
--
-- The effects (the Firepit's modifiers, the Cache's minor effect) are enchantments in the piece's random property
-- slots, which an item link does not carry: the client shows them on the piece in its owner's bags, never on a link.
-- The server (mod-titan src/item_links.cpp) remembers them as the owner sends the link, by the piece's entry, suffix
-- and seed. A tooltip shown for a link to one of our pieces (entry from 900000) asks the server for them once
-- ("?entry:suffix:seed", answered "entry:suffix:seed:effect1:effect2"), and each enchantment gets its line, worded
-- as the client words it: the line it adds to the same piece as its permanent enchantment, read once from a hidden
-- tooltip and kept. (The link itself is left as the client made it: the effects once rode in its gem fields, and
-- the client's item comparison crashed on them.)

local FIRST_OWN_ITEM = 900000
local PREFIX = "EFLK"
local TOOLTIPS = { "GameTooltip", "ItemRefTooltip" }

local scanner = CreateFrame("GameTooltip", "EmberforgeLinkScanner", nil, "GameTooltipTemplate")
local names = {}            -- enchantment id -> its line, or false when it adds none
local known = {}            -- "entry:suffix:seed" -> { effect1, effect2 }
local asked = {}            -- "entry:suffix:seed" -> true once asked

local function Lines(link)
    scanner:SetOwner(WorldFrame, "ANCHOR_NONE")
    scanner:ClearLines()
    scanner:SetHyperlink(link)
    local lines = {}
    for i = 1, scanner:NumLines() do
        local text = _G["EmberforgeLinkScannerTextLeft" .. i]
        text = text and text:GetText()
        if text and text ~= "" then
            lines[#lines + 1] = text
        end
    end
    scanner:Hide()
    return lines
end

-- The line an enchantment adds to the piece (the first line the enchanted piece has that the bare one has not).
local function EffectLine(itemId, enchant)
    if names[enchant] ~= nil then
        return names[enchant] or nil
    end
    local count = {}
    for _, text in ipairs(Lines("item:" .. itemId .. ":0:0:0:0:0:0:0")) do
        count[text] = (count[text] or 0) + 1
    end
    local found
    for _, text in ipairs(Lines("item:" .. itemId .. ":" .. enchant .. ":0:0:0:0:0:0")) do
        if (count[text] or 0) > 0 then
            count[text] = count[text] - 1
        else
            found = text
            break
        end
    end
    names[enchant] = found or false
    return found
end

-- A link's item id and its key ("entry:suffix:seed"), for one of our pieces only.
local function Parse(link)
    if type(link) ~= "string" then
        return nil
    end
    local id, suffix, seed = link:match("item:(%d+):%-?%d+:%-?%d+:%-?%d+:%-?%d+:%-?%d+:(%-?%d+):(%-?%d+)")
    id = tonumber(id)
    if not id or id < FIRST_OWN_ITEM then
        return nil
    end
    -- The seed reads signed in some clients: the server's unsigned reading.
    seed = tonumber(seed)
    if seed < 0 then
        seed = seed + 4294967296
    end
    return id, id .. ":" .. suffix .. ":" .. tostring(seed)
end

local function Ask(key)
    if asked[key] then
        return
    end
    asked[key] = true
    SendAddonMessage(PREFIX, "?" .. key, "WHISPER", UnitName("player"))
end

-- The effects' lines on a tooltip showing a link to one of our pieces, once per showing.
local function Apply(tooltip)
    if tooltip.emberforgeApplied or not tooltip.emberforgeLink then
        return
    end
    local id, key = Parse(tooltip.emberforgeLink)
    if not id then
        return
    end
    local _, shown = tooltip:GetItem()
    local _, shownKey = Parse(shown)
    if shownKey ~= key then
        return
    end
    local effects = known[key]
    if not effects then
        Ask(key)
        return
    end
    tooltip.emberforgeApplied = true
    local added = false
    for _, enchant in ipairs(effects) do
        if enchant > 0 then
            local line = EffectLine(id, enchant)
            if line then
                tooltip:AddLine(line, 0.1, 1, 0.1, true)
                added = true
            end
        end
    end
    if added then
        tooltip:Show()
    end
end

local function OnAnswer(message)
    local entry, suffix, seed, first, second = message:match("^(%d+):(%-?%d+):(%d+):(%d+):(%d+)$")
    if not entry then
        return
    end
    local key = entry .. ":" .. suffix .. ":" .. seed
    known[key] = { tonumber(first), tonumber(second) }
    for _, name in ipairs(TOOLTIPS) do
        local tooltip = _G[name]
        if tooltip and tooltip:IsShown() then
            Apply(tooltip)
        end
    end
end

for _, name in ipairs(TOOLTIPS) do
    local tooltip = _G[name]
    if tooltip and tooltip.HookScript then
        hooksecurefunc(tooltip, "SetHyperlink", function(self, link)
            self.emberforgeLink = link
            Apply(self)
        end)
        tooltip:HookScript("OnTooltipSetItem", Apply)
        tooltip:HookScript("OnTooltipCleared", function(self)
            self.emberforgeApplied = nil
        end)
        tooltip:HookScript("OnHide", function(self)
            self.emberforgeLink, self.emberforgeApplied = nil, nil
        end)
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:SetScript("OnEvent", function(_, _, prefix, message)
    if prefix == PREFIX and message then
        OnAnswer(message)
    end
end)

-- For the tests.
EmberforgeLinkEffectsDebug = { Parse = Parse, EffectLine = EffectLine, Apply = Apply, OnAnswer = OnAnswer,
    names = names, known = known, asked = asked }
