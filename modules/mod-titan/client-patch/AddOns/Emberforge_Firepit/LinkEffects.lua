-- Emberforge Firepit: a linked Fireforged or Smoldering Cache piece's extra effects on its tooltip.
--
-- The effects (the Firepit's modifiers, the Cache's minor effect) are enchantments in the piece's random property
-- slots, which an item link does not carry: the client shows them on the piece in its owner's bags, never on a link.
-- The server (mod-titan src/item_links.cpp) puts them in the link's second and third gem fields as the owner sends
-- it (our pieces fill neither: one socket at most). Here, on any tooltip of one of our pieces (entry from 900000),
-- each such enchantment gets its line, worded as the client words it: the line it adds to the same piece as its
-- permanent enchantment, read once from a hidden tooltip and kept.

local FIRST_OWN_ITEM = 900000

local scanner = CreateFrame("GameTooltip", "EmberforgeLinkScanner", nil, "GameTooltipTemplate")
local names = {}            -- enchantment id -> its line, or false when it adds none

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

-- A link's item id and its second and third gem fields.
local function Parse(link)
    local id, _, _, second, third = link:match("item:(%d+):(%-?%d+):(%-?%d+):(%-?%d+):(%-?%d+)")
    return tonumber(id), tonumber(second), tonumber(third)
end

local function OnSetItem(tooltip)
    local _, link = tooltip:GetItem()
    if not link then
        return
    end
    local id, second, third = Parse(link)
    if not id or id < FIRST_OWN_ITEM then
        return
    end
    local added = false
    for _, enchant in ipairs({ second or 0, third or 0 }) do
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

for _, name in ipairs({ "GameTooltip", "ItemRefTooltip", "ShoppingTooltip1", "ShoppingTooltip2" }) do
    local tooltip = _G[name]
    if tooltip and tooltip.HookScript then
        tooltip:HookScript("OnTooltipSetItem", OnSetItem)
    end
end

-- For the tests.
EmberforgeLinkEffectsDebug = { Parse = Parse, EffectLine = EffectLine, OnSetItem = OnSetItem, names = names }
