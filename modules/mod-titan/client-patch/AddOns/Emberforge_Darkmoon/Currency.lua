-- The character window's Currency tab: an "Emberforge" group at its top with the account's Emberspark and the
-- character's Eyes of Unlearning. Neither is an item (the client's currency list is items only), so the group is
-- drawn here, above the game's list, which moves down to make room. The values come from the same whispers as
-- Silas Darkmoon's window (prefix EFDM: S's first field, E's first field); opening the tab asks for them afresh
-- (BALANCE, src/cards.cpp).

local PREFIX = "EFDM"
local SPARK_ICON = "Interface\\Icons\\INV_Emberforge_Emberspark"
local EYE_ICON = "Interface\\Icons\\Spell_Shadow_EvilEye"
local ROW_H, HEADER_H = 18, 20

local values = { spark = nil, eyes = nil }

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

local group, rows, shifted
local ENTRIES = {
    { key = "spark", name = "Emberspark", icon = SPARK_ICON,
        tip = "Your account's server currency: earned by prestiging, in the Firepit and more; spent with Silas "
            .. "Darkmoon and the Keeper of the Ember." },
    { key = "eyes", name = "Eyes of Unlearning", icon = EYE_ICON,
        tip = "This character's: one rerolls a Wildcard ability or talent. Claimed as you level, bought at 60 from "
            .. "Silas Darkmoon." },
}

local function Refresh()
    if not rows then
        return
    end
    for _, row in ipairs(rows) do
        local value = values[row.entry.key]
        row.count:SetText(value and Thousands(value) or "...")
    end
end

-- The group, made the first time the tab opens; the game's list (TokenFrameContainer) moved down under it.
local function Build()
    if group or not TokenFrame then
        return
    end
    local container = TokenFrameContainer
    local height = HEADER_H + #ENTRIES * ROW_H + 6
    group = CreateFrame("Frame", "EmberforgeCurrencyGroup", TokenFrame)
    group:SetHeight(height)
    if container then
        group:SetPoint("TOPLEFT", container, "TOPLEFT", 0, 0)
        group:SetPoint("TOPRIGHT", container, "TOPRIGHT", -20, 0)
    else
        group:SetPoint("TOPLEFT", TokenFrame, "TOPLEFT", 24, -78)
        group:SetWidth(300)
    end

    local header = CreateFrame("Frame", nil, group)
    header:SetHeight(HEADER_H)
    header:SetPoint("TOPLEFT")
    header:SetPoint("TOPRIGHT")
    local band = header:CreateTexture(nil, "BACKGROUND")
    band:SetTexture("Interface\\TokenFrame\\UI-TokenFrame-CategoryButton")
    band:SetTexCoord(0, 1, 0, 0.296875)
    band:SetAllPoints()
    local title = header:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    title:SetPoint("CENTER")
    title:SetText("Emberforge")

    rows = {}
    for index, entry in ipairs(ENTRIES) do
        local row = CreateFrame("Frame", nil, group)
        row:SetHeight(ROW_H)
        row:SetPoint("TOPLEFT", 0, -HEADER_H - (index - 1) * ROW_H - 2)
        row:SetPoint("TOPRIGHT", 0, -HEADER_H - (index - 1) * ROW_H - 2)
        if index % 2 == 1 then
            local stripe = row:CreateTexture(nil, "BACKGROUND")
            stripe:SetTexture(1, 1, 1, 0.06)
            stripe:SetAllPoints()
        end
        row.name = row:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
        row.name:SetPoint("LEFT", 11, 0)
        row.name:SetText(entry.name)
        row.icon = row:CreateTexture(nil, "ARTWORK")
        row.icon:SetWidth(15)
        row.icon:SetHeight(15)
        row.icon:SetPoint("RIGHT", -6, 0)
        row.icon:SetTexture(entry.icon)
        row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
        row.count = row:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
        row.count:SetPoint("RIGHT", row.icon, "LEFT", -5, 0)
        row.entry = entry
        row:EnableMouse(true)
        row:SetScript("OnEnter", function(self)
            GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
            GameTooltip:AddLine(entry.name, 1, 0.55, 0.12)
            GameTooltip:AddLine(entry.tip, 1, 1, 1, true)
            GameTooltip:Show()
        end)
        row:SetScript("OnLeave", function() GameTooltip:Hide() end)
        rows[index] = row
    end

    -- The game's list starts under the group (its other anchors kept: it gets shorter by as much).
    if container and not shifted then
        local point, relative, relativePoint, x, y = container:GetPoint(1)
        if point then
            container:SetPoint(point, relative, relativePoint, x, (y or 0) - height)
            group:ClearAllPoints()
            group:SetPoint("TOPLEFT", relative, relativePoint, x, y or 0)
            group:SetWidth(math.max(200, (container:GetWidth() or 320) - 20))
            shifted = true
        end
    end
    Refresh()
end

local function Ask()
    SendAddonMessage(PREFIX, "BALANCE", "WHISPER", UnitName("player"))
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_LOGIN")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "PLAYER_LOGIN" then
        if TokenFrame then
            TokenFrame:HookScript("OnShow", function()
                Build()
                Ask()
            end)
        end
        return
    end
    if prefix ~= PREFIX or sender ~= UnitName("player") or type(message) ~= "string" then
        return
    end
    local kind, first = message:match("^(%a+),([^,]*)")
    if kind == "S" then
        values.spark = tonumber(first)
        Refresh()
    elseif kind == "E" then
        values.eyes = tonumber(first)
        Refresh()
    end
end)

EmberforgeCurrency_Values = values      -- for tests
