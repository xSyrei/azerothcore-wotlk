-- Rune spells on the action bars. The client patch leaves rune costs to the server (patch_spells.py,
-- drop_client_rune_costs): the client only recharges a real Death Knight's runes for casting. So the client thinks a
-- rune spell is always usable; this greys its button while its runes are not ready (as an unusable spell) and lights
-- it again once they are, and lists its runes on the tooltip. The costs: RuneCosts.lua (EmberforgeRuneCosts, spell id
-- = { blood, unholy, frost }). A Death rune stands in for any rune. Which runes are ready comes from the server
-- (src/hero_resources.cpp, prefix EFRN): the client's GetRuneCooldown calls a Hero's runes never ready once the
-- server has resynced them (only a real Death Knight's are cleared). ElvUI's bars (LibActionButton's,
-- ElvUI_Bar<n>Button<m>) are its own buttons, updated by it, not by ActionButton_UpdateUsable: their rune spells are
-- greyed and lit again here.

local RUNE_NAMES = { "Blood", "Unholy", "Frost" }
local RUNE_COLORS = { "|cffff4040", "|cff40ff40", "|cff40c0ff" }
local DEATH = 4
local PREFIX = "EFRN"
local GREY = 0.4
-- From the server: each rune's type (1 Blood, 2 Unholy, 3 Frost, 4 Death) and whether it is ready; nil until heard.
local serverRunes
local BUTTON_BARS = {
    "ActionButton", "BonusActionButton", "MultiBarBottomLeftButton", "MultiBarBottomRightButton",
    "MultiBarRightButton", "MultiBarLeftButton",
}

local function RuneCost(spellId)
    return spellId and EmberforgeRuneCosts and EmberforgeRuneCosts[spellId]
end

-- A rune's type and whether it is ready: the server's word, else the client's (start 0, or its cooldown over).
local function RuneState(rune)
    if serverRunes then
        return serverRunes[rune][1], serverRunes[rune][2]
    end
    local start, duration, runeReady = GetRuneCooldown(rune)
    local ready = runeReady or start == 0 or (duration and duration > 0 and start and GetTime
        and GetTime() >= start + duration) or false
    return GetRuneType(rune), ready
end

-- True if the ready runes pay the cost: each type its own runes first, then Death runes for what is left.
local function RunesReady(cost)
    local ready = { 0, 0, 0, [DEATH] = 0 }
    for rune = 1, 6 do
        local runeType, runeReady = RuneState(rune)
        if runeReady and runeType and ready[runeType] then
            ready[runeType] = ready[runeType] + 1
        end
    end
    local missing = 0
    for runeType = 1, 3 do
        missing = missing + math.max(0, cost[runeType] - ready[runeType])
    end
    return missing <= ready[DEATH]
end

-- A button's action slot: Blizzard's keep it in .action; LibActionButton's (ElvUI) in ._state_action.
local function ButtonAction(button)
    if type(button._state_type) == "string" then
        return button._state_type == "action" and tonumber(button._state_action) or nil
    end
    return button.action
end

local function ActionRuneCost(action)
    return RuneCost(EmberforgeResources.ActionSpellId(action))
end

-- After the stock ActionButton_UpdateUsable: a usable rune spell whose runes are not ready looks unusable.
local function UpdateUsable(button)
    if not button.action then
        return
    end
    local cost = ActionRuneCost(button.action)
    if not cost or not IsUsableAction(button.action) or RunesReady(cost) then
        return
    end
    local name = button:GetName()
    local icon, normalTexture = _G[name .. "Icon"], _G[name .. "NormalTexture"]
    if icon then
        icon:SetVertexColor(GREY, GREY, GREY)
    end
    if normalTexture then
        normalTexture:SetVertexColor(1.0, 1.0, 1.0)
    end
end
hooksecurefunc("ActionButton_UpdateUsable", UpdateUsable)

-- ElvUI's buttons: a rune spell's whose runes are not ready greyed (each pass: ElvUI's own updates light it again),
-- and lit once they are (the ones dimmed here only).
local ELVUI_BARS, ELVUI_BUTTONS = 10, 12
local dimmed = {}
local function UpdateElvUI()
    if not _G.ElvUI_Bar1Button1 then
        return
    end
    for bar = 1, ELVUI_BARS do
        for i = 1, ELVUI_BUTTONS do
            local button = _G["ElvUI_Bar" .. bar .. "Button" .. i]
            local action = button and button:IsVisible() and ButtonAction(button)
            local cost = action and ActionRuneCost(action)
            local icon = button and (button.icon or _G[button:GetName() .. "Icon"])
            if icon and cost and IsUsableAction(action) and not RunesReady(cost) then
                icon:SetVertexColor(GREY, GREY, GREY)
                dimmed[button] = true
            elseif icon and dimmed[button] then
                dimmed[button] = nil
                icon:SetVertexColor(1, 1, 1)
            end
        end
    end
end

-- The client sends no usable update when a rune comes back or is spent: every rune button is updated then.
local function UpdateAll()
    for _, bar in ipairs(BUTTON_BARS) do
        for i = 1, 12 do
            local button = _G[bar .. i]
            if button and button:IsVisible() and button.action and ActionRuneCost(button.action) then
                ActionButton_UpdateUsable(button)
            end
        end
    end
    UpdateElvUI()
end

-- The tooltip's rune cost line, which the client no longer writes.
local function AddRuneLine(tooltip, spellId)
    local cost = RuneCost(spellId)
    if not cost then
        return
    end
    local parts = {}
    for runeType = 1, 3 do
        if cost[runeType] > 0 then
            parts[#parts + 1] = RUNE_COLORS[runeType] .. cost[runeType] .. " " .. RUNE_NAMES[runeType] .. "|r"
        end
    end
    if #parts > 0 then
        tooltip:AddLine(table.concat(parts, "  "), 1, 1, 1)
        tooltip:Show()
    end
end

GameTooltip:HookScript("OnTooltipSetSpell", function(tooltip)
    local _, _, spellId = tooltip:GetSpell()
    if type(spellId) == "number" then
        AddRuneLine(tooltip, spellId)
    end
end)

-- Each rune's type and whether it is ready, as one string: what the buttons were last updated for.
local function RunesString()
    local state = ""
    for rune = 1, 6 do
        local runeType, ready = RuneState(rune)
        state = state .. (runeType or 0) .. (ready and "r" or "-")
    end
    return state
end

-- The server's message: six pairs of a type (0 Blood, 1 Unholy, 2 Frost, 3 Death) and r (ready) or -.
local function SetServerRunes(message)
    local runes = {}
    for runeType, ready in tostring(message):gmatch("(%d)([r%-])") do
        runes[#runes + 1] = { tonumber(runeType) + 1, ready == "r" }
    end
    if #runes == 6 then
        serverRunes = runes
    end
end

local lastState
local function UpdateIfChanged()
    local state = RunesString()
    if state ~= lastState then
        lastState = state
        UpdateAll()
    end
end

local frame = CreateFrame("Frame")
frame:RegisterEvent("RUNE_POWER_UPDATE")
frame:RegisterEvent("RUNE_TYPE_UPDATE")
frame:RegisterEvent("PLAYER_ENTERING_WORLD")
frame:RegisterEvent("CHAT_MSG_ADDON")
frame:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix ~= PREFIX or sender ~= UnitName("player") then
            return
        end
        SetServerRunes(message)
    end
    lastState = RunesString()
    UpdateAll()
end)

-- The buttons are also checked a few times a second, and updated when a rune is spent or comes back.
local POLL = 0.1
local elapsed = 0
frame:SetScript("OnUpdate", function(_, delta)
    elapsed = elapsed + delta
    if elapsed >= POLL then
        elapsed = 0
        UpdateIfChanged()
        UpdateElvUI()                               -- ElvUI's own updates light its buttons again in between
    end
end)

EmberforgeRunes = { RunesReady = RunesReady, UpdateAll = UpdateAll, SetServerRunes = SetServerRunes,
    ButtonAction = ButtonAction }
