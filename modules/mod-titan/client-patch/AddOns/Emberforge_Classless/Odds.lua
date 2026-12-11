-- Emberforge Classless: the roll odds panel, to the left of the Classless window. Every ability the Hero's next
-- ability roll can give (Wildcard, src/wildcard.cpp NextAbilityOdds), or (its Talents tab) every talent their next
-- talent roll can give (NextTalentOdds), likeliest first, with its exact chance and weight; hovering one shows how
-- its weight is made. For tuning the Wildcard rolls: off until "Show roll odds" under the window's gear turns it on
-- (kept per character). The odds also feed the targeted reroll's lists (Window.lua): odds.abilities, odds.talents.
--
-- Prefix EFCL (src/classless.cpp):
--   to server     ODDS, TODDS
--   from server   W0,<role>,<candidates>,<heal-only %>,<kit need>,<no cooldown>,<off role>
--                 W,<first rank id>.<weight x100>.<chance per million>.<role factor x10>.<school matches>.<bits>;...
--                 WE    (bits: 1 builds on what you know, 2 resource match, 4 utility, 8 cooldown)
--                 WT0,<role>,<linked>,<for the role>,<heals>,<heal %>,<bear %>,<linked %>
--                 WT,<first rank id>.<rank>.<weight x100>.<chance per million>.<kind>.<bits>;...
--                 WTE   (kind: 3 improves an ability you know, 2 its class's, 1 for your role; bits: 1 quickens
--                        casts, 2 a Healer's healing one, 4 a bear tank's)
-- Asked for when the panel shows or the tab changes, and again (a moment later) when what you know, your role or a
-- roll changes.
local UI = EmberforgeClasslessUI
local window = EmberforgeClassless
local PREFIX = "EFCL"
local WIDTH, ROW_HEIGHT, NOTES_TOP, LIST_BOTTOM = 330, 28, 94, 30
-- The list starts under the notes (however many lines they take), so the rows shown are as many as fit.
local MAX_ROWS = 23
local visibleRows = MAX_ROWS
local TAGS = { [2] = "Melee", [4] = "Ranged", [8] = "Healer", [16] = "Tank" }

local odds = { list = {}, incoming = nil, summary = nil, offset = 0, asked = 0, waiting = false, mode = "spells" }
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

-- Abilities or talents, and a close button.
local modeTabs = {}
for index, mode in ipairs({ { "spells", "Abilities" }, { "talents", "Talents" } }) do
    local tab = CreateFrame("Button", nil, panel)
    tab:SetWidth(100)
    tab:SetHeight(24)
    tab:SetPoint("TOP", (index - 1.5) * 106, -58)
    UI.Box(tab, UI.CELL_FILL, UI.CELL_EDGE, true)
    tab.label = tab:CreateFontString(nil, "ARTWORK", "GameFontNormal")
    tab.label:SetPoint("CENTER")
    tab.label:SetText(mode[2])
    tab.mode = mode[1]
    tab:SetScript("OnClick", function(self)
        odds.SetMode(self.mode)
    end)
    modeTabs[index] = tab
end
local closeOdds = CreateFrame("Button", nil, panel)
closeOdds:SetWidth(22)
closeOdds:SetHeight(22)
closeOdds:SetPoint("TOPRIGHT", -10, -10)
closeOdds:SetNormalTexture(UI.ART .. "Close")
closeOdds:SetHighlightTexture(UI.ART .. "RingHover", "ADD")
closeOdds:SetScript("OnClick", function()
    if EmberforgeClasslessDB then
        EmberforgeClasslessDB.showOdds = nil
    end
    odds.Update()
end)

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

-- A talent's class and tree, by its first rank (data.talents: tab -> talents; data.trees: class -> order -> tab).
local talentHomes = {}
local function TalentHome(id)
    if talentHomes[id] == nil then
        talentHomes[id] = false
        for class, trees in pairs(UI.data.trees) do
            for order, tab in pairs(trees) do
                for _, talent in ipairs(UI.data.talents[tab] or {}) do
                    if talent.ranks and talent.ranks[1] == id then
                        local tree = UI.TREES[class] and UI.TREES[class][order]
                        talentHomes[id] = { class = class, tree = tree and tree[1] }
                    end
                end
            end
        end
    end
    return talentHomes[id] or nil
end

local function ClassOf(id)
    local ability = UI.data.abilities[id]
    local class = ability and ability.class
    local home = not class and odds.mode == "talents" and TalentHome(id)
    class = class or (home and home.class)
    local info = class and UI.CLASS_INFO[class]
    if not info then
        return "", 0.8, 0.8, 0.8
    end
    local color = info.color or (RAID_CLASS_COLORS and RAID_CLASS_COLORS[info.token])
    local name = home and home.tree and (home.tree .. " " .. info.name) or info.name
    if color and color.r then
        return name, color.r, color.g, color.b
    elseif color then
        return name, color[1], color[2], color[3]
    end
    return name, 0.8, 0.8, 0.8
end

-- How an ability's weight is made, factor by factor (src/wildcard.cpp: Weight, RoleWeight, UTILITY_WEIGHT).
function odds.Factors(entry)
    local lines = {}
    if entry.kind then          -- a talent (src/wildcard.cpp: TalentWeight, SPECIFIC_WEIGHT, SPEED_WEIGHT)
        if entry.kind == 3 then
            lines[#lines + 1] = { "Improves an ability you know", "x4" }
        elseif entry.kind == 2 then
            lines[#lines + 1] = { "Its class's (you have one of its abilities)", "x1" }
        else
            lines[#lines + 1] = { "For everyone, suits your role", "x1" }
        end
        if entry.speed and entry.kind == 3 then
            lines[#lines + 1] = { "Quickens casts", "x3" }
        end
        return lines
    end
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
        lines[#lines + 1] = { "Utility (teleport, portal, conjure)", "x0.25" }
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
        local on = entry.kind and "Chance on your next talent roll" or "Chance on your next ability roll"
        GameTooltip:AddDoubleLine(on, Percent(entry.chance), 1, 0.82, 0, 1, 1, 1)
        GameTooltip:AddDoubleLine(entry.kind and "Weight in its pool" or "Weight", string.format("%.2f", entry.weight),
            1, 0.82, 0, 1, 1, 1)
        for _, line in ipairs(odds.Factors(entry)) do
            GameTooltip:AddDoubleLine("  " .. line[1], line[2], 0.8, 0.8, 0.8, 0.8, 0.8, 0.8)
        end
        if entry.kind then
            local summary = odds.summary or {}
            if entry.rank and entry.rank > 1 then
                GameTooltip:AddLine(string.format("Comes at rank %d (its top)", entry.rank), 0.6, 0.6, 0.6)
            end
            if entry.healing then
                GameTooltip:AddLine(string.format("In the Healer's healing pool (%d%% of your rolls): the chance adds"
                    .. " both.", summary.healPct or 0), 0.6, 0.6, 0.6, true)
            end
            if entry.bear then
                GameTooltip:AddLine(string.format("A bear tank's own (%d%% of your rolls): the chance adds both.",
                    summary.bearPct or 0), 0.6, 0.6, 0.6, true)
            end
        elseif entry.cooldown then
            GameTooltip:AddLine("A cooldown (10 sec or more)", 0.6, 0.6, 0.6)
        end
        if not entry.kind and odds.summary and (odds.summary.healOnly or 0) > 0 then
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

local function TalentNotes(summary)
    local text = {}
    local role = UI.ROLE_NAMES[summary.role]
    text[#text + 1] = role and ("Role: |cffffffff" .. role .. "|r") or "Role: |cffffffffnone chosen|r"
    if summary.healPct > 0 then
        text[#text + 1] = string.format("Healer: %d%% of rolls are a healing talent (%d of them), the rest as below.",
            summary.healPct, summary.heals)
    end
    if summary.bearPct > 0 then
        text[#text + 1] = string.format("Bear Form: %d%% of rolls are a bear tank's own.", summary.bearPct)
    end
    text[#text + 1] = string.format("%d%% improve what you know (%d), %d%% suit your role (%d).", summary.linkedPct,
        summary.linked, summary.forRole > 0 and 100 - summary.linkedPct or 0, summary.forRole)
    return text
end

function odds.Refresh()
    local talents = odds.mode == "talents"
    for _, tab in ipairs(modeTabs) do
        if tab.mode == odds.mode then
            UI.BoxColor(tab, UI.TAB_ON_FILL, UI.TAB_ON_EDGE)
            tab.label:SetTextColor(1, 1, 1)
        else
            UI.BoxColor(tab, UI.CELL_FILL, UI.CELL_EDGE)
            tab.label:SetTextColor(unpack(UI.GOLD))
        end
    end
    subtitle:SetText(talents and "Your next talent roll" or "Your next ability roll")
    local summary = odds.summary
    if not summary then
        notes:SetText("")
        footer:SetText("")
        empty:SetText(odds.waiting and "Asking the server..." or "")
    elseif talents then
        notes:SetText(table.concat(TalentNotes(summary), "\n"))
        footer:SetText(string.format("%d talents can come", #odds.list))
        empty:SetText(#odds.list == 0 and "No talent can come on your next roll." or "")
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
            local kind = entry.kind and ({ "your role's", "its class's", "yours" })[entry.kind]
            row.info:SetText(string.format("%s%s%sweight %.2f", class, class ~= "" and " · " or "",
                kind and (kind .. " · ") or "", entry.weight))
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
    UI.Send(odds.mode == "talents" and "TODDS" or "ODDS")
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

-- The panel's tab: abilities ("spells") or talents.
function odds.SetMode(mode)
    if mode == odds.mode then
        return
    end
    odds.mode, odds.list, odds.summary, odds.incoming, odds.offset = mode, {}, nil, nil, 0
    if panel:IsShown() then
        odds.Ask()
    end
    odds.Refresh()
end

-- A targeted reroll's bad-luck protection (src/classless.cpp SendHunt): the target hunted (talent or ability, its
-- first rank), the Eyes spent on it, the Eyes it is sure to come by.
odds.hunt = { talent = false, id = 0, spent = 0, guarantee = 300 }

-- The Eyes spent hunting a target so far (0 if another is hunted).
function odds.HuntSpent(talent, id)
    local hunt = odds.hunt
    return (hunt.id == id and hunt.talent == (talent and true or false)) and hunt.spent or 0
end

function odds.OnMessage(message)
    if message:sub(1, 3) == "WH," then
        local _, talent, id, spent, guarantee = strsplit(",", message)
        odds.hunt = { talent = talent == "1", id = tonumber(id) or 0, spent = tonumber(spent) or 0,
            guarantee = tonumber(guarantee) or 300 }
    elseif message:sub(1, 4) == "WT0," then
        local _, role, linked, forRole, heals, healPct, bearPct, linkedPct = strsplit(",", message)
        odds.incoming = { talents = true, list = {}, summary = { role = tonumber(role) or 0,
            linked = tonumber(linked) or 0, forRole = tonumber(forRole) or 0, heals = tonumber(heals) or 0,
            healPct = tonumber(healPct) or 0, bearPct = tonumber(bearPct) or 0, linkedPct = tonumber(linkedPct) or 0 } }
    elseif message:sub(1, 3) == "WT," and odds.incoming and odds.incoming.talents then
        for entry in message:sub(4):gmatch("[^;]+") do
            local id, rank, weight, chance, kind, bits = strsplit(".", entry)
            bits = tonumber(bits) or 0
            tinsert(odds.incoming.list, { id = tonumber(id), rank = tonumber(rank) or 1,
                weight = (tonumber(weight) or 0) / 100, chance = (tonumber(chance) or 0) / 1000000,
                kind = tonumber(kind) or 1, speed = bits % 2 == 1, healing = bits % 4 >= 2, bear = bits % 8 >= 4 })
        end
    elseif message == "WTE" and odds.incoming and odds.incoming.talents then
        odds.talents = odds.incoming.list           -- the targeted talent reroll's list (Window.lua)
        if UI.OnTalentOdds then
            UI.OnTalentOdds()
        end
        if odds.mode == "talents" then
            odds.list, odds.summary, odds.waiting = odds.incoming.list, odds.incoming.summary, false
            odds.Refresh()
        end
        odds.incoming = nil
    elseif message:sub(1, 3) == "W0," then
        local _, role, _, healOnly, kitNeed, noCooldown, offRole = strsplit(",", message)
        odds.incoming = { list = {}, summary = { role = tonumber(role) or 0, healOnly = tonumber(healOnly) or 0,
            kitNeed = tonumber(kitNeed) or 0, noCooldown = noCooldown == "1", offRole = offRole == "1" } }
    elseif message:sub(1, 2) == "W," and odds.incoming and not odds.incoming.talents then
        for entry in message:sub(3):gmatch("[^;]+") do
            local id, weight, chance, role, schools, bits = strsplit(".", entry)
            bits = tonumber(bits) or 0
            tinsert(odds.incoming.list, { id = tonumber(id), weight = (tonumber(weight) or 0) / 100,
                chance = (tonumber(chance) or 0) / 1000000, role = tonumber(role) or 10,
                schools = tonumber(schools) or 0, buildsOn = bits % 2 == 1, resource = bits % 4 >= 2,
                utility = bits % 8 >= 4, cooldown = bits % 16 >= 8 })
        end
    elseif message == "WE" and odds.incoming and not odds.incoming.talents then
        odds.abilities = odds.incoming.list         -- the targeted reroll's list (Window.lua)
        if UI.OnAbilityOdds then
            UI.OnAbilityOdds()
        end
        if odds.mode == "spells" then
            odds.list, odds.summary, odds.waiting = odds.incoming.list, odds.incoming.summary, false
            odds.Refresh()
        end
        odds.incoming = nil
    elseif panel:IsShown() and (message == "KE" or message == "RE" or message:sub(1, 2) == "S,"
        or message:sub(1, 2) == "G," or message:sub(1, 2) == "H," or message:sub(1, 2) == "K,"
        or message:sub(1, 2) == "R,") then
        odds.Ask(true)      -- what you know, your role or a roll changed
    end
end

-- Shown while "Show roll odds" (the window's gear) is on; kept per character, off by default.
local function Shown()
    return EmberforgeClasslessDB and EmberforgeClasslessDB.showOdds
end
function odds.Update()
    -- The window stays on screen with the panel beside it.
    if Shown() then
        panel:Show()
        window:SetClampRectInsets(-(WIDTH + 8), 0, 0, 0)
    else
        panel:Hide()
        window:SetClampRectInsets(0, 0, 0, 0)
    end
end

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
odds.panel = panel
