-- Emberforge Classless: the roll odds panel, to the left of the Classless window. Every ability the Hero's next
-- ability roll can give (Wildcard, src/wildcard.cpp NextAbilityOdds), likeliest first, with its exact chance and
-- weight; hovering one shows how its weight is made. For tuning the Wildcard rolls; the "Roll odds" button on the
-- window shows or hides it (kept per character).
--
-- Prefix EFCL (src/classless.cpp):
--   to server     ODDS
--   from server   W0,<role>,<candidates>,<heal-only %>,<kit need>,<no cooldown>,<off role>
--                 W,<first rank id>.<weight x100>.<chance per million>.<role factor x10>.<school matches>.<bits>;...
--                 WE    (bits: 1 builds on what you know, 2 resource match, 4 utility, 8 cooldown)
-- Asked for when the panel shows, and again (a moment later) when what you know, your role or a roll changes.
local UI = EmberforgeClasslessUI
local window = EmberforgeClassless
local PREFIX = "EFCL"
local WIDTH, ROW_HEIGHT, NOTES_TOP, LIST_BOTTOM = 330, 28, 60, 30
-- The list starts under the notes (however many lines they take), so the rows shown are as many as fit.
local MAX_ROWS = 23
local visibleRows = MAX_ROWS
local TAGS = { [2] = "Melee", [4] = "Ranged", [8] = "Healer", [16] = "Tank" }

local odds = { list = {}, incoming = nil, summary = nil, offset = 0, asked = 0, waiting = false }
EmberforgeClasslessOdds = odds

local panel = CreateFrame("Frame", "EmberforgeClasslessOddsPanel", window)
panel:SetWidth(WIDTH)
panel:SetHeight(window:GetHeight())
panel:SetPoint("TOPRIGHT", window, "TOPLEFT", -8, 0)
panel:EnableMouse(true)
UI.Box(panel, UI.WINDOW_FILL, UI.WINDOW_EDGE)
panel:Hide()

local title = panel:CreateFontString(nil, "ARTWORK", "GameFontNormalHuge")
title:SetFont("Fonts\\MORPHEUS.TTF", 20)
title:SetShadowOffset(1, -1)
title:SetPoint("TOP", 0, -14)
title:SetTextColor(unpack(UI.GOLD))
title:SetText("Roll Odds")

local subtitle = panel:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
subtitle:SetPoint("TOP", 0, -40)
subtitle:SetTextColor(unpack(UI.SUBTEXT))
subtitle:SetText("Your next ability roll")

-- What shapes this roll (role, the Healer's heal-only share, the kit floor, the cooldown streak).
local notes = panel:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
notes:SetPoint("TOPLEFT", 18, -NOTES_TOP)
notes:SetWidth(WIDTH - 36)
notes:SetJustifyH("LEFT")
notes:SetJustifyV("TOP")

local list = CreateFrame("Frame", nil, panel)
list:SetPoint("TOPLEFT", 10, -160)
list:SetPoint("BOTTOMRIGHT", -10, LIST_BOTTOM)
UI.Box(list, UI.PANEL_FILL, UI.PANEL_EDGE)
list:EnableMouseWheel(true)

local empty = list:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
empty:SetPoint("TOP", 0, -20)
empty:SetWidth(WIDTH - 60)

local footer = panel:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
footer:SetPoint("BOTTOM", 0, 12)
footer:SetWidth(WIDTH - 30)

local track = list:CreateTexture(nil, "ARTWORK")
track:SetTexture(0, 0, 0, 0.5)
track:SetWidth(4)
track:SetPoint("TOPRIGHT", -6, -8)
track:SetPoint("BOTTOMRIGHT", -6, 8)
local thumb = list:CreateTexture(nil, "OVERLAY")
thumb:SetTexture(0.86, 0.64, 0.32, 0.9)
thumb:SetWidth(4)

local function Percent(chance)
    local pct = chance * 100
    if pct >= 10 then
        return string.format("%.1f%%", pct)
    elseif pct >= 0.01 then
        return string.format("%.2f%%", pct)
    end
    return "<0.01%"
end

local function ClassOf(id)
    local ability = UI.data.abilities[id]
    local info = ability and UI.CLASS_INFO[ability.class]
    if not info then
        return "", 0.8, 0.8, 0.8
    end
    local color = info.color or (RAID_CLASS_COLORS and RAID_CLASS_COLORS[info.token])
    if color and color.r then
        return info.name, color.r, color.g, color.b
    elseif color then
        return info.name, color[1], color[2], color[3]
    end
    return info.name, 0.8, 0.8, 0.8
end

-- How an ability's weight is made, factor by factor (src/wildcard.cpp: Weight, RoleWeight, UTILITY_WEIGHT).
function odds.Factors(entry)
    local lines = {}
    local role = entry.role / 10
    local roleText = role >= 3 and "your role's own work" or (role >= 1 and "other work your role may take"
        or "no role (for everyone)")
    if (odds.summary and odds.summary.role or 0) == 0 then
        roleText = "no role chosen"
    end
    lines[#lines + 1] = { "Role: " .. roleText, string.format("x%g", role) }
    if entry.buildsOn then
        lines[#lines + 1] = { "Builds on what you know", "x1.5" }
    end
    if entry.schools > 0 then
        lines[#lines + 1] = { string.format("Its school: %d known damage abilit%s", entry.schools,
            entry.schools == 1 and "y" or "ies"), string.format("x%.1f", 1 + 0.1 * entry.schools) }
    end
    if entry.resource then
        lines[#lines + 1] = { "Spends a resource you already use", "x1.15" }
    end
    if entry.utility then
        lines[#lines + 1] = { "Utility (teleport, portal, conjure)", "x0.1" }
    end
    return lines
end

local rows = {}
local function Row(index)
    local row = CreateFrame("Button", nil, list)
    row:SetHeight(ROW_HEIGHT)
    row:SetPoint("TOPLEFT", 8, -8 - (index - 1) * ROW_HEIGHT)
    row:SetPoint("RIGHT", -14, 0)
    row.bar = row:CreateTexture(nil, "BACKGROUND")
    row.bar:SetTexture(1, 0.45, 0.1, 0.22)
    row.bar:SetPoint("TOPLEFT", 0, -1)
    row.bar:SetPoint("BOTTOMLEFT", 0, 1)
    row.icon = row:CreateTexture(nil, "ARTWORK")
    row.icon:SetWidth(22)
    row.icon:SetHeight(22)
    row.icon:SetPoint("LEFT", 2, 0)
    row.icon:SetTexCoord(0.07, 0.93, 0.07, 0.93)
    row.rank = row:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
    row.rank:SetPoint("LEFT", row.icon, "RIGHT", 4, 0)
    row.rank:SetWidth(22)
    row.rank:SetJustifyH("RIGHT")
    row.name = row:CreateFontString(nil, "ARTWORK", "GameFontHighlightSmall")
    row.name:SetPoint("TOPLEFT", 56, -3)
    row.name:SetPoint("RIGHT", -64, 0)
    row.name:SetJustifyH("LEFT")
    row.info = row:CreateFontString(nil, "ARTWORK", "GameFontDisableSmall")
    row.info:SetPoint("TOPLEFT", row.name, "BOTTOMLEFT", 0, -1)
    row.info:SetPoint("RIGHT", -64, 0)
    row.info:SetJustifyH("LEFT")
    row.chance = row:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    row.chance:SetPoint("RIGHT", -4, 0)
    row.chance:SetJustifyH("RIGHT")
    row:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
    row:SetScript("OnEnter", function(self)
        local entry = self.entry
        if not entry then
            return
        end
        GameTooltip:SetOwner(self, "ANCHOR_RIGHT")    -- over the window: the panel is at the screen's left
        GameTooltip:SetHyperlink("spell:" .. entry.id)
        GameTooltip:AddLine(" ")
        GameTooltip:AddDoubleLine("Chance on your next ability roll", Percent(entry.chance), 1, 0.82, 0, 1, 1, 1)
        GameTooltip:AddDoubleLine("Weight", string.format("%.2f", entry.weight), 1, 0.82, 0, 1, 1, 1)
        for _, line in ipairs(odds.Factors(entry)) do
            GameTooltip:AddDoubleLine("  " .. line[1], line[2], 0.8, 0.8, 0.8, 0.8, 0.8, 0.8)
        end
        if entry.cooldown then
            GameTooltip:AddLine("A cooldown (10 sec or more)", 0.6, 0.6, 0.6)
        end
        if odds.summary and odds.summary.healOnly > 0 then
            GameTooltip:AddLine(string.format("Your rolls are heals only %d%% of the time: the chance adds both.",
                odds.summary.healOnly), 0.6, 0.6, 0.6, true)
        end
        GameTooltip:Show()
    end)
    row:SetScript("OnLeave", function() GameTooltip:Hide() end)
    rows[index] = row
    return row
end
for i = 1, MAX_ROWS do
    Row(i)
end

function odds.Refresh()
    local summary = odds.summary
    if not summary then
        notes:SetText("")
        footer:SetText("")
        empty:SetText(odds.waiting and "Asking the server..." or "")
    else
        local text = {}
        local role = UI.ROLE_NAMES[summary.role]
        text[#text + 1] = role and ("Role: |cffffffff" .. role .. "|r")
            or "Role: |cffffffffnone chosen|r (every role's)"
        if summary.offRole then
            text[#text + 1] = "|cffff6060Nothing left suits your role: any ability can come.|r"
        end
        if summary.healOnly > 0 then
            text[#text + 1] = string.format("Healer: %d%% of rolls are heals only, the rest anything.",
                summary.healOnly)
        end
        if summary.kitNeed > 0 then
            local tags = {}
            for bit, name in pairs(TAGS) do
                if summary.kitNeed % (bit * 2) >= bit then
                    tags[#tags + 1] = name
                end
            end
            text[#text + 1] = "Kit floor: only " .. table.concat(tags, " or ")
                .. " abilities until 2 of them do your role's work."
        end
        if summary.noCooldown then
            text[#text + 1] = "Two cooldowns in a row: the next is one you can press on repeat."
        end
        notes:SetText(table.concat(text, "\n"))
        footer:SetText(string.format("%d abilities can come", #odds.list))
        empty:SetText(#odds.list == 0 and "No ability can come on your next roll." or "")
    end

    -- The list right under the notes, and as many rows as fit in it.
    local listTop = NOTES_TOP + (summary and notes:GetStringHeight() or 0) + 12
    list:ClearAllPoints()
    list:SetPoint("TOPLEFT", 10, -listTop)
    list:SetPoint("BOTTOMRIGHT", -10, LIST_BOTTOM)
    local listHeight = (panel:GetHeight() or 756) - listTop - LIST_BOTTOM
    visibleRows = math.max(1, math.min(MAX_ROWS, math.floor((listHeight - 16) / ROW_HEIGHT)))

    local total = #odds.list
    local maxOffset = math.max(0, total - visibleRows)
    odds.offset = math.max(0, math.min(odds.offset, maxOffset))
    local top = odds.list[1] and odds.list[1].chance or 1
    local barWidth = WIDTH - 20 - 22
    for i, row in ipairs(rows) do
        local entry = i <= visibleRows and odds.list[odds.offset + i] or nil
        row.entry = entry
        if entry then
            local name, _, icon = GetSpellInfo(entry.id)
            row.icon:SetTexture(icon or "Interface\\Icons\\INV_Misc_QuestionMark")
            row.rank:SetText(odds.offset + i)
            row.name:SetText(name or ("Spell " .. entry.id))
            local class, r, g, b = ClassOf(entry.id)
            row.name:SetTextColor(r, g, b)
            row.info:SetText(string.format("%s%sweight %.2f", class, class ~= "" and " · " or "", entry.weight))
            row.chance:SetText(Percent(entry.chance))
            row.bar:SetWidth(math.max(1, barWidth * entry.chance / top))
            row:Show()
        else
            row:Hide()
        end
    end
    if maxOffset == 0 then
        track:Hide()
        thumb:Hide()
    else
        local height = listHeight - 16
        local size = math.max(24, height * visibleRows / total)
        thumb:SetHeight(size)
        thumb:ClearAllPoints()
        thumb:SetPoint("TOP", track, "TOP", 0, -(height - size) * odds.offset / maxOffset)
        track:Show()
        thumb:Show()
    end
end

list:SetScript("OnMouseWheel", function(_, delta)
    odds.offset = odds.offset - delta * 3
    odds.Refresh()
end)

-- Asks for the odds now, or (soon) once a burst of changes settles.
function odds.Ask(soon)
    if soon then
        odds.askAt = GetTime() + 0.6
        return
    end
    odds.askAt = nil
    odds.waiting = true
    UI.Send("ODDS")
    if not odds.summary then
        odds.Refresh()
    end
end

panel:SetScript("OnShow", function()
    odds.Ask()
end)
panel:SetScript("OnUpdate", function()
    if odds.askAt and GetTime() >= odds.askAt then
        odds.Ask()
    end
end)

function odds.OnMessage(message)
    if message:sub(1, 3) == "W0," then
        local _, role, _, healOnly, kitNeed, noCooldown, offRole = strsplit(",", message)
        odds.incoming = { list = {}, summary = { role = tonumber(role) or 0, healOnly = tonumber(healOnly) or 0,
            kitNeed = tonumber(kitNeed) or 0, noCooldown = noCooldown == "1", offRole = offRole == "1" } }
    elseif message:sub(1, 2) == "W," and odds.incoming then
        for entry in message:sub(3):gmatch("[^;]+") do
            local id, weight, chance, role, schools, bits = strsplit(".", entry)
            bits = tonumber(bits) or 0
            tinsert(odds.incoming.list, { id = tonumber(id), weight = (tonumber(weight) or 0) / 100,
                chance = (tonumber(chance) or 0) / 1000000, role = tonumber(role) or 10,
                schools = tonumber(schools) or 0, buildsOn = bits % 2 == 1, resource = bits % 4 >= 2,
                utility = bits % 8 >= 4, cooldown = bits % 16 >= 8 })
        end
    elseif message == "WE" and odds.incoming then
        odds.list, odds.summary, odds.incoming, odds.waiting = odds.incoming.list, odds.incoming.summary, nil, false
        odds.Refresh()
    elseif panel:IsShown() and (message == "KE" or message:sub(1, 2) == "S," or message:sub(1, 2) == "G,"
        or message:sub(1, 2) == "K,") then
        odds.Ask(true)      -- what you know, your role or a roll changed
    end
end

-- The window's "Roll odds" button: shows or hides the panel (kept per character; on until hidden).
local toggle = CreateFrame("Button", "EmberforgeClasslessOddsToggle", window)
toggle:SetWidth(96)
toggle:SetHeight(22)
toggle:SetPoint("TOPLEFT", 16, -16)
UI.Box(toggle, UI.PANEL_FILL, UI.PANEL_EDGE, true)
toggle.label = toggle:CreateFontString(nil, "ARTWORK", "GameFontNormalSmall")
toggle.label:SetPoint("CENTER")
toggle:SetHighlightTexture("Interface\\QuestFrame\\UI-QuestTitleHighlight", "ADD")
local function Shown()
    return not (EmberforgeClasslessDB and EmberforgeClasslessDB.hideOdds)
end
function odds.Update()
    -- The window stays on screen with the panel beside it.
    if Shown() then
        panel:Show()
        toggle.label:SetText("Hide odds")
        window:SetClampRectInsets(-(WIDTH + 8), 0, 0, 0)
    else
        panel:Hide()
        toggle.label:SetText("Roll odds")
        window:SetClampRectInsets(0, 0, 0, 0)
    end
end
toggle:SetScript("OnClick", function()
    EmberforgeClasslessDB = EmberforgeClasslessDB or {}
    EmberforgeClasslessDB.hideOdds = Shown() or nil
    odds.Update()
end)
toggle:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_BOTTOMRIGHT")
    GameTooltip:AddLine("Roll odds")
    GameTooltip:AddLine("Every ability your next Wildcard ability roll can give, with its exact chance and weight.",
        1, 1, 1, true)
    GameTooltip:AddLine("Not shown: a slotted Skill Card (it comes instead of the roll), the level 60 capstone roll"
        .. " and rerolls (the ability rerolled away counts as gone).", 0.7, 0.7, 0.7, true)
    GameTooltip:Show()
end)
toggle:SetScript("OnLeave", function() GameTooltip:Hide() end)

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_LEVEL_UP")
events:RegisterEvent("PLAYER_EQUIPMENT_CHANGED")
events:RegisterEvent("PLAYER_LOGIN")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and sender == UnitName("player") then
            odds.OnMessage(message)
        end
    elseif event == "PLAYER_LOGIN" then
        odds.Update()
    elseif panel:IsShown() then
        odds.Ask(true)      -- a new level, or a weapon (some abilities need one)
    end
end)
odds.panel, odds.toggle = panel, toggle
