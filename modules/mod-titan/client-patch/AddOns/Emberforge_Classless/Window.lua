-- Emberforge Classless: the window's contents, all on one screen. The header carries the Hero's role and Eyes of
-- Unlearning as chips, one search for everything, and the options (the gear). Under it, on the left, the Hero's
-- build: a tab per specialization (a click switches; Rename and Protect at the end), then their abilities (two to a
-- line, by class or A-Z) and talents (with rank and tree). On the right, the Codex: the twelve classes in a row, and
-- the class picked: its abilities by tree with Known / Learnable / Later, or its talent trees. Searching filters all
-- three: your abilities, your talents, and every class's matches in the Codex.
--
-- Click any ability or talent of yours to select it (several for several); the bar along the bottom then rerolls the
-- selection (an Eye of Unlearning each, one confirmation), opens a targeted reroll on one ability (rerolled again and
-- again, an Eye a try, until the ability you searched for comes or the Eyes you allowed are spent; src/specs.cpp
-- MREROLL, TREROLL) or protects it. Selecting one also opens the Codex where it comes from. Each row still has the
-- die (reroll; before your kit locks, unlearn, free) and the shield (protect) for one at a time.
--
-- Escape closes the top layer only: a menu or dialog first, then the selection, then the window. The window moves
-- (drag its header), scales (the grip, bottom right) and keeps both per character. With ElvUI loaded it takes
-- ElvUI's flat look unless "ElvUI look" is turned off under the gear.
local UI = EmberforgeClasslessUI
local frame, data, view = UI.frame, UI.data, UI.view
local WIDTH, HEIGHT = UI.WIDTH, UI.HEIGHT
local Box, BoxColor, ART, GOLD, SUBTEXT = UI.Box, UI.BoxColor, UI.ART, UI.GOLD, UI.SUBTEXT
local CELL_FILL, CELL_EDGE, PANEL_FILL, PANEL_EDGE = UI.CELL_FILL, UI.CELL_EDGE, UI.PANEL_FILL, UI.PANEL_EDGE
local TAB_ON_FILL, TAB_ON_EDGE, KNOWN_EDGE = UI.TAB_ON_FILL, UI.TAB_ON_EDGE, UI.KNOWN_EDGE
local SpellName, SpellIcon = UI.SpellName, UI.SpellIcon
local GENERAL, EMBER = UI.GENERAL, UI.EMBER

local HEADER_TOP, BODY_TOP = -14, -62
-- Your build on the left (the specialization tabs, then abilities and talents side by side), the Codex on the right.
local BUILD_X, BUILD_W, STRIP_H = 16, 790, 34
local PANES_Y = BODY_TOP - STRIP_H - 8
local PANE_H = HEIGHT + PANES_Y - 16
local ABILITIES_W = 470
local TALENTS_X, TALENTS_W = BUILD_X + ABILITIES_W + 8, BUILD_W - ABILITIES_W - 8
local CODEX_X = BUILD_X + BUILD_W + 12
local CODEX_W, CODEX_H = WIDTH - CODEX_X - 16, HEIGHT + BODY_TOP - 16
-- The line icons (build_classless_icons.py): white, tinted here.
local DIE_ICON, SHIELD_ICON, GEAR_ICON = ART .. "Reroll", ART .. "Shield", ART .. "Gear"
local UNLEARN_ICON, EYE_ICON = "Interface\\Buttons\\UI-GroupLoot-Pass-Up", "Interface\\Icons\\Spell_Shadow_EvilEye"
local PROTECTED_COLOR = { 0.61, 0.78, 1, 1 }
local GREEN, GREY, RED = { 0.55, 0.95, 0.45 }, { 0.62, 0.58, 0.52 }, { 1, 0.35, 0.3 }
local MAX_PER_MESSAGE = 25                  -- ids in one MREROLL (an addon message holds 255 characters)
local TARGETED_COST = 1                     -- src/specs.cpp TARGETED_EYE_COST: Eyes a targeted try costs
local MAX_TARGETED = 300 * TARGETED_COST    -- src/specs.cpp MAX_TARGETED_EYES (Wildcard::HUNT_GUARANTEE tries)
local TRY_COST = TARGETED_COST == 1 and "an Eye" or (TARGETED_COST .. " Eyes")     -- "an Eye a try"

local W = {}                                -- the window's parts, shared between the blocks below
UI.W = W
view.selected = {}                          -- "<kind>.<id>" -> true: selected (the bar)

-- Small helpers ------------------------------------------------------------------------------------------------------

local function Tip(owner, title, text, anchor)
    GameTooltip:SetOwner(owner, anchor or "ANCHOR_RIGHT")
    GameTooltip:AddLine(title, 1, 0.82, 0)
    if text then
        GameTooltip:AddLine(text, 1, 1, 1, true)
    end
    GameTooltip:Show()
end

local function HideTip()
    GameTooltip:Hide()
end

local function Text(parent, font, size, color)
    local text = parent:CreateFontString(nil, "ARTWORK", font or "GameFontHighlight")
    if size then
        text:SetFont("Fonts\\FRIZQT__.TTF", size)
    end
    if color then
        text:SetTextColor(unpack(color))
    end
    text:SetJustifyH("LEFT")
    return text
end

-- A rounded button with a label: "hot" (ember, the main action), "tab" (selectable) or plain.
local function Button(parent, width, height, label, onClick, style)
    local button = CreateFrame("Button", nil, parent)
    button:SetWidth(width)
    button:SetHeight(height)
    Box(button, style == "hot" and TAB_ON_FILL or CELL_FILL, style == "hot" and TAB_ON_EDGE or CELL_EDGE, true)
    UI.RowHover(button)
    button.label = Text(button, "GameFontNormal")
    button.label:SetPoint("CENTER")
    button.label:SetJustifyH("CENTER")
    button.label:SetText(label or "")
    if style == "hot" then
        button.label:SetTextColor(1, 1, 1)
    end
    button.style = style
    button:SetScript("OnClick", onClick)
    return button
end

local function SetLabel(button, label)
    button.label:SetText(label)
end

-- A tab's look: ember when selected.
local function Select(button, selected)
    if selected then
        BoxColor(button, TAB_ON_FILL, TAB_ON_EDGE)
        button.label:SetTextColor(1, 1, 1)
    else
        BoxColor(button, CELL_FILL, CELL_EDGE)
        button.label:SetTextColor(unpack(GOLD))
    end
end

local function Enable(button, enabled)
    button.disabled = not enabled
    button:SetAlpha(enabled and 1 or 0.45)
end

local function Pane(parent, x, y, width, height, title)
    local pane = CreateFrame("Frame", nil, parent)
    pane:SetWidth(width)
    pane:SetHeight(height)
    pane:SetPoint("TOPLEFT", x, y)
    Box(pane, PANEL_FILL, PANEL_EDGE)
    if title then
        pane.title = Text(pane, "GameFontNormal", 13, GOLD)
        pane.title:SetText(title)
        pane.title:SetPoint("TOPLEFT", 14, -12)
        pane.count = Text(pane, "GameFontHighlightSmall", nil, SUBTEXT)
        pane.count:SetPoint("LEFT", pane.title, "RIGHT", 8, 0)
    end
    return pane
end

-- An empty state in the middle of a pane: a big line and a smaller one under it.
local function EmptyState(parent, yOffset)
    local state = CreateFrame("Frame", nil, parent)
    state:SetAllPoints()
    state.big = Text(state, "GameFontNormalHuge", nil, GOLD)
    state.big:SetFont("Fonts\\MORPHEUS.TTF", 24)
    state.big:SetPoint("CENTER", 0, (yOffset or 0) + 30)
    state.big:SetJustifyH("CENTER")
    state.line = Text(state, "GameFontHighlight")
    state.line:SetPoint("TOP", state.big, "BOTTOM", 0, -6)
    state.line:SetWidth((parent:GetWidth() or 300) - 40)
    state.line:SetJustifyH("CENTER")
    state.small = Text(state, "GameFontHighlightSmall", nil, GREY)
    state.small:SetPoint("TOP", state.line, "BOTTOM", 0, -6)
    state.small:SetWidth((parent:GetWidth() or 300) - 40)
    state.small:SetJustifyH("CENTER")
    function state.Set(big, line, small)
        state.big:SetText(big or "")
        state.line:SetText(line or "")
        state.small:SetText(small or "")
        state:Show()
    end
    state:Hide()
    return state
end

-- Scrolling: lines of their own heights, scrolled a line at a time by the mouse wheel (view.offsets[key]); a thin
-- gold thumb shows where you are. Gives the first line to show.
local function Scroller(pane, key, top, bottom)
    local bar = { key = key }
    bar.track = pane:CreateTexture(nil, "ARTWORK")
    bar.track:SetTexture(0, 0, 0, 0.5)
    bar.track:SetWidth(4)
    bar.track:SetPoint("TOPRIGHT", -7, top)
    bar.track:SetPoint("BOTTOMRIGHT", -7, bottom)
    bar.thumb = pane:CreateTexture(nil, "OVERLAY")
    bar.thumb:SetTexture(0.86, 0.64, 0.32, 0.9)
    bar.thumb:SetWidth(4)
    pane:EnableMouseWheel(true)
    pane:SetScript("OnMouseWheel", function(_, delta)
        local offset = math.max(0, math.min((view.offsets[key] or 0) - delta, bar.max or 0))
        if offset ~= (view.offsets[key] or 0) then
            view.offsets[key] = offset
            UI.Refresh()
        end
    end)
    -- heights: each line's; room: the height they share.
    function bar.Update(heights, room)
        local used, last = 0, #heights + 1
        for index = #heights, 1, -1 do
            used = used + heights[index]
            if used > room then
                break
            end
            last = index
        end
        bar.max = math.max(0, last - 1)
        local offset = math.min(view.offsets[key] or 0, bar.max)
        view.offsets[key] = offset
        local height = (pane:GetHeight() or room) + top - bottom
        if bar.max == 0 then
            bar.track:Hide()
            bar.thumb:Hide()
        else
            local size = math.max(24, height * (#heights - bar.max) / #heights)
            bar.thumb:SetHeight(size)
            bar.thumb:ClearAllPoints()
            bar.thumb:SetPoint("TOP", bar.track, "TOP", 0, -(height - size) * offset / bar.max)
            bar.track:Show()
            bar.thumb:Show()
        end
        return offset
    end
    return bar
end

-- Pools: widgets made as they are first needed, then reused; Begin hides them all, Next gives the next one.
local function Pool(make)
    local pool = { used = 0 }
    function pool.Begin()
        for index = 1, pool.used do
            pool[index]:Hide()
        end
        pool.used = 0
    end
    function pool.Next()
        pool.used = pool.used + 1
        local widget = pool[pool.used]
        if not widget then
            widget = make(pool.used)
            pool[pool.used] = widget
        end
        widget:ClearAllPoints()
        widget:Show()
        return widget
    end
    return pool
end

-- The Hero's state --------------------------------------------------------------------------------------------------

local function ActiveSpec()
    return data.specs[data.specs.active]
end

local function Protected(kind, id)
    return data.locks[kind .. "." .. id] and true or false
end

local function SpecProtected()
    local spec = ActiveSpec()
    return spec and spec.locked
end

local function TalentName(talent)
    return SpellName(talent.ranks[1])
end

local function EntryName(kind, id)
    if kind == 1 then
        local talent = data.talentById[id]
        return talent and TalentName(talent) or ("Talent " .. id)
    end
    return SpellName(id)
end

local function Notice(text)
    UIErrorsFrame:AddMessage(text, 1, 0.82, 0)
end

local function NoEyes()
    UIErrorsFrame:AddMessage(UI.NO_EYES, 1, 0.1, 0.1)
    DEFAULT_CHAT_FRAME:AddMessage("|cffff2020" .. UI.NO_EYES .. "|r")
end

local function Eyes()
    return data.specs.eyes or 0
end

local function EyesText(count)
    return count .. (count == 1 and " Eye of Unlearning" or " Eyes of Unlearning")
end

-- Rerolls are open once the starting kit locks (before that, abilities are unlearned for free instead).
local function RerollsOpen()
    return data.locked
end

-- The die on one of yours: unlearn (before the kit locks), else reroll for an Eye.
local function AskReroll(kind, id)
    local name = EntryName(kind, id)
    if kind == 0 and not RerollsOpen() then
        StaticPopup_Show("EMBERFORGE_CLASSLESS_UNLEARN", name, data.lockLevel, id)
        return
    end
    if SpecProtected() then
        Notice("Your specialization is protected: unprotect it first (the shield at the end of the specialization "
            .. "tabs).")
        return
    elseif Protected(kind, id) then
        Notice("Unprotect it first: rerolls skip protected abilities and talents.")
        return
    elseif Eyes() < 1 then
        NoEyes()
        return
    end
    StaticPopup_Show(kind == 0 and "EMBERFORGE_CLASSLESS_REROLL" or "EMBERFORGE_CLASSLESS_REROLL_TALENT", name, Eyes(),
        { kind = kind, id = id })
end

local function ToggleProtect(kind, id)
    UI.SpecUI.Send("LOCKENTRY," .. kind .. "," .. id .. "," .. (Protected(kind, id) and 0 or 1))
end

-- Selecting: click any of yours (an ability known, a talent held); the bar along the bottom rerolls the selection
-- (an Eye each, one confirmation; protected ones are skipped), opens a targeted reroll on one ability, or protects it.
local function Selectable(kind, id)
    return RerollsOpen() and not Protected(kind, id) and not SpecProtected()
end

local function SelectedCount()
    local count = 0
    for _ in pairs(view.selected) do
        count = count + 1
    end
    return count
end

local function SelectedKeys()
    local list = {}
    for key in pairs(view.selected) do
        local kind, id = key:match("^(%d)%.(%d+)$")
        kind, id = tonumber(kind), tonumber(id)
        if kind and id then
            list[#list + 1] = { kind = kind, id = id }
        end
    end
    return list
end

local function RerollableCount()
    local count = 0
    for _, entry in ipairs(SelectedKeys()) do
        count = count + (Selectable(entry.kind, entry.id) and 1 or 0)
    end
    return count
end

-- All of the selection protected already: the bar's button unprotects instead.
local function SelectedProtected()
    local any = false
    for _, entry in ipairs(SelectedKeys()) do
        if not Protected(entry.kind, entry.id) then
            return false
        end
        any = true
    end
    return any
end

local function ProtectSelected()
    local on = not SelectedProtected()
    for _, entry in ipairs(SelectedKeys()) do
        if Protected(entry.kind, entry.id) ~= on then
            UI.SpecUI.Send("LOCKENTRY," .. entry.kind .. "," .. entry.id .. "," .. (on and 1 or 0))
        end
    end
end

-- inPlace: from a talent tree in the Codex (it stays where it is).
local function ToggleSelected(kind, id, inPlace)
    local key = kind .. "." .. id
    if view.selected[key] then
        view.selected[key] = nil
    else
        view.selected[key] = true
        if not inPlace and W.PointCodex then
            W.PointCodex(kind, id)
        end
    end
    UI.Refresh()
end

function UI.SelectionSent()
    wipe(view.selected)
    UI.Refresh()
end

-- Drops what is no longer yours (rerolled away, another specialization) from the selection.
local function PruneSelection()
    for _, entry in ipairs(SelectedKeys()) do
        local own = entry.kind == 1 and (data.talentRanks[entry.id] or 0) > 0 and not data.talentAbilities[entry.id]
            or entry.kind == 0 and data.known[entry.id]
        if not own then
            view.selected[entry.kind .. "." .. entry.id] = nil
        end
    end
end

-- The selection's MREROLL messages (abilities, then talents; at most MAX_PER_MESSAGE ids each) and their names:
-- the ones a reroll can replace (not protected).
local function SelectionBatch()
    local byKind, names = { [0] = {}, [1] = {} }, {}
    for _, entry in ipairs(SelectedKeys()) do
        if Selectable(entry.kind, entry.id) then
            tinsert(byKind[entry.kind], entry.id)
            names[#names + 1] = EntryName(entry.kind, entry.id)
        end
    end
    local batch = {}
    for kind = 0, 1 do
        local ids = byKind[kind]
        table.sort(ids)
        for first = 1, #ids, MAX_PER_MESSAGE do
            local part = {}
            for index = first, math.min(#ids, first + MAX_PER_MESSAGE - 1) do
                part[#part + 1] = ids[index]
            end
            batch[#batch + 1] = "MREROLL," .. kind .. "," .. table.concat(part, ".")
        end
    end
    table.sort(names)
    return batch, names
end

local function RerollSelected()
    if not RerollsOpen() then
        Notice("Rerolls open once your abilities lock at level " .. data.lockLevel .. ".")
        return
    elseif SpecProtected() then
        Notice("Your specialization is protected: unprotect it first (the shield at the end of the specialization "
            .. "tabs).")
        return
    end
    local count = RerollableCount()
    if count == 0 then
        Notice("Everything selected is protected: rerolls skip it.")
        return
    end
    if Eyes() < count then
        if Eyes() < 1 then
            NoEyes()
        else
            Notice("Rerolling " .. count .. " needs " .. EyesText(count) .. "; you have " .. Eyes() .. ".")
        end
        return
    end
    local batch, names = SelectionBatch()
    local shown = {}
    for index = 1, math.min(6, #names) do
        shown[index] = names[index]
    end
    local list = table.concat(shown, ", ")
    if #names > #shown then
        list = list .. " and " .. (#names - #shown) .. " more"
    end
    StaticPopup_Show("EMBERFORGE_CLASSLESS_MULTI", EyesText(count), list, batch)
end

-- Tooltips -----------------------------------------------------------------------------------------------------------

local function Hint(text)
    GameTooltip:AddLine(text, 0.6, 0.6, 0.6, true)
end

local function AbilityTooltip(owner, ability)
    GameTooltip:SetOwner(owner, "ANCHOR_RIGHT")
    -- The rank the Hero knows (its highest, by name: the spellbook's), else the first rank.
    local link = data.known[ability.id] and GetSpellLink(SpellName(ability.id))
    local known = link and link:match("spell:(%d+)")
    GameTooltip:SetHyperlink("spell:" .. (known or ability.id))
    GameTooltip:AddLine((UI.CLASS_NAMES[ability.class] or "") .. " - level " .. ability.level, 0.7, 0.7, 0.7)
    if data.capstones[ability.id] then
        GameTooltip:AddLine("Capstone: rolled at level 60 only, for " .. UI.CapstoneRoles(ability.id) .. ".",
            1, 0.5, 0.1, true)
    end
    for _, givers in ipairs(ability.requires or {}) do
        local names, met, combo = {}, false, false
        for _, giver in ipairs(givers) do
            if giver == 0 then
                combo = true     -- a finisher's: any ability awarding combo points (the server lists them all)
            else
                names[#names + 1] = SpellName(giver)
                met = met or UI.Knows(giver)
            end
        end
        local text = #names > 0 and ("Requires " .. table.concat(names, " or ")) or "Requires a form no ability gives"
        if combo then
            text = "Requires an ability that awards combo points"
        elseif givers.class then
            local class = UI.CLASS_NAMES[givers.class] or "class"
            text = "Requires " .. (class:find("^[AEIOU]") and "an " or "a ") .. class .. " ability"
            met = UI.NeedMet(givers, ability)
        end
        if met then
            GameTooltip:AddLine(text, 0.7, 0.7, 0.7, true)
        else
            GameTooltip:AddLine(text, 1, 0.3, 0.3, true)
        end
    end
    if data.known[ability.id] then
        if Protected(0, ability.id) then
            GameTooltip:AddLine("Protected: rerolls skip it.", unpack(PROTECTED_COLOR))
        end
    elseif UI.CanPick(ability) then
        GameTooltip:AddLine("Click to choose this ability.", 0.3, 1, 0.3)
    end
    UI.DragHint(ability.id)
    GameTooltip:Show()
end

local function TalentTooltip(owner, talent)
    local rank = data.talentRanks[talent.id] or 0
    GameTooltip:SetOwner(owner, "ANCHOR_RIGHT")
    GameTooltip:SetHyperlink("spell:" .. talent.ranks[math.max(math.min(rank, #talent.ranks), 1)])
    local ability = data.talentAbilities[talent.id]
    if ability then
        -- Learned as an ability: rolled with the abilities (a capstone at level 60 only), never as a talent.
        local entry = data.abilities[ability]
        GameTooltip:AddLine(rank > 0 and "Known" or "Not known", 1, 0.82, 0)
        if data.capstones[ability] then
            GameTooltip:AddLine("Capstone: learned as an ability, rolled at level 60 only, for "
                .. UI.CapstoneRoles(ability) .. ".", 1, 0.5, 0.1, true)
        else
            GameTooltip:AddLine("Learned as an ability: Wildcard ability rolls from level "
                .. (entry and entry.level or 10) .. ", not talent rolls.", 0.6, 0.6, 0.6, true)
        end
    else
        GameTooltip:AddLine("Rank " .. rank .. "/" .. #talent.ranks, 1, 0.82, 0)
        if rank < #talent.ranks then
            GameTooltip:AddLine("Wildcard grants talents at random from level 10.", 0.6, 0.6, 0.6)
        end
        if rank > 0 and Protected(1, talent.id) then
            GameTooltip:AddLine("Protected: rerolls skip it.", unpack(PROTECTED_COLOR))
        end
    end
    UI.DragHint(rank > 0 and talent.ranks[1] or nil)
    GameTooltip:Show()
end
W.AbilityTooltip, W.TalentTooltip = AbilityTooltip, TalentTooltip

-- Rows: an ability or talent on one line (its icon, name and a short note on the right). Yours carry the die and the
-- shield, and a click selects them for the bar along the bottom ---------------------------------------------------

local CLEAR = { 0, 0, 0, 0 }

local function ActionButton(row, texture, size)
    local button = CreateFrame("Button", nil, row)
    button:SetWidth(size)
    button:SetHeight(size)
    button.icon = button:CreateTexture(nil, "ARTWORK")
    button.icon:SetAllPoints()
    button.icon:SetTexture(texture)
    button.icon:SetVertexColor(unpack(GOLD))
    -- Hovered: the icon lights up (a square highlight sat badly on a line icon).
    button.glow = button:CreateTexture(nil, "HIGHLIGHT")
    button.glow:SetAllPoints()
    button.glow:SetTexture(texture)
    button.glow:SetBlendMode("ADD")
    button.glow:SetVertexColor(1, 0.85, 0.4, 0.6)
    button:SetScript("OnLeave", function()
        HideTip()
        row:GetScript("OnLeave")(row)
    end)
    return button
end

local function RowEnter(row)
    if row.kind then
        row.die:SetAlpha(1)
        row.shield:SetAlpha(1)
    end
    if row.ability then
        AbilityTooltip(row, row.ability)
    elseif row.talent then
        TalentTooltip(row, row.talent)
    end
    if row.kind and not row.noActions then
        Hint(view.selected[row.kind .. "." .. row.id] and "Click to unselect." or "Click to select: the bar below "
            .. "rerolls or protects everything selected.")
        GameTooltip:Show()
    end
end

local function RowLeave(row)
    if row.kind then
        row.die:SetAlpha(0.45)
        row.shield:SetAlpha(row.protected and 1 or 0.45)
    end
    HideTip()
end

local function RowClick(row)
    if IsModifiedClick("CHATLINK") then
        if row.talent then
            UI.InsertLink(UI.TalentChatLink(row.talent))
        elseif row.ability then
            UI.InsertLink(UI.SpellChatLink(row.ability.id))
        end
        return
    end
    if row.kind and not row.noActions then
        ToggleSelected(row.kind, row.id)
    elseif row.ability and not data.known[row.ability.id] and UI.CanPick(row.ability) then
        StaticPopup_Show("EMBERFORGE_CLASSLESS_PICK", SpellName(row.ability.id), nil, row.ability.id)
    end
end

local function RowDrag(row)
    if row.talent then
        if (data.talentRanks[row.talent.id] or 0) > 0 then
            UI.DragSpell(row.talent.ranks[1])
        end
    elseif row.ability then
        UI.DragSpell(row.ability.id)
    end
end

local function MakeRow(parent, height)
    local row = CreateFrame("Button", nil, parent)
    row:SetHeight(height)
    Box(row, CLEAR, CLEAR, true)
    UI.RowHover(row)
    row.icon = UI.FramedIcon(row, height - 6)
    row.icon:SetPoint("LEFT", 5, 0)
    -- Your own: the shield and the die at the right end, dim until the row is hovered.
    row.shield = ActionButton(row, SHIELD_ICON, 16)
    row.shield:SetPoint("RIGHT", -5, 0)
    row.shield:SetScript("OnClick", function()
        ToggleProtect(row.kind, row.id)
    end)
    row.shield:SetScript("OnEnter", function(self)
        RowEnter(row)
        if row.protected then
            Tip(self, "Unprotect", "Rerolls can replace it again.")
        else
            Tip(self, "Protect", "Rerolls skip it (one at a time, several at once and targeted).")
        end
    end)
    row.die = ActionButton(row, DIE_ICON, 16)
    row.die:SetPoint("RIGHT", row.shield, "LEFT", -4, 0)
    row.die:SetScript("OnClick", function()
        AskReroll(row.kind, row.id)
    end)
    row.die:SetScript("OnEnter", function(self)
        RowEnter(row)
        if row.kind == 0 and not RerollsOpen() then
            Tip(self, "Unlearn", "Free until level " .. data.lockLevel .. ": your Tome of Selection pick comes back.")
        else
            Tip(self, "Reroll", "Replace it with a random " .. (row.kind == 1 and "talent" or "ability")
                .. " for an Eye of Unlearning (you have " .. Eyes() .. ")."
                .. " Or a targeted reroll, until the one you want comes.")
        end
    end)
    row.meta = Text(row, "GameFontHighlightSmall", nil, SUBTEXT)
    row.meta:SetJustifyH("RIGHT")
    row.name = Text(row, "GameFontHighlight", 11)
    row.name:SetPoint("LEFT", row.icon, "RIGHT", 7, 0)
    row.name:SetPoint("RIGHT", row.meta, "LEFT", -6, 0)
    row.name:SetHeight(13)
    -- The shield badge on a protected one's icon: a dark shield behind a gold one, so it reads over any icon.
    row.badge = CreateFrame("Frame", nil, row)
    row.badge:SetWidth(12)
    row.badge:SetHeight(12)
    row.badge:SetPoint("BOTTOMRIGHT", row.icon, "BOTTOMRIGHT", 4, -4)
    row.badge:SetFrameLevel(row:GetFrameLevel() + 3)
    local shade = row.badge:CreateTexture(nil, "BACKGROUND")
    shade:SetTexture(SHIELD_ICON)
    shade:SetVertexColor(0, 0, 0, 0.9)
    shade:SetPoint("TOPLEFT", -2, 1)
    shade:SetPoint("BOTTOMRIGHT", 2, -3)
    local shield = row.badge:CreateTexture(nil, "ARTWORK")
    shield:SetTexture(SHIELD_ICON)
    shield:SetVertexColor(unpack(GOLD))
    shield:SetAllPoints()
    row.badge:Hide()
    row:SetScript("OnEnter", RowEnter)
    row:SetScript("OnLeave", RowLeave)
    row:SetScript("OnClick", RowClick)
    row:RegisterForDrag("LeftButton")
    row:SetScript("OnDragStart", RowDrag)
    return row
end

-- Fills a row. Yours (an ability known, a talent held) get the die and the shield unless noActions (the Codex: a
-- pill says Known there); meta: the note on the right.
local function FillRow(row, entry, isTalent, meta, metaColor, noActions)
    row.ability, row.talent = nil, nil
    local id, icon, name
    if isTalent then
        row.talent = entry
        id, icon, name = entry.id, SpellIcon(entry.ranks[1]), TalentName(entry)
    else
        row.ability = entry
        id, icon, name = entry.id, SpellIcon(entry.id), SpellName(entry.id)
    end
    row.icon:SetTexture(icon)
    row.name:SetText(name)
    row.meta:SetText(meta or "")
    row.meta:SetTextColor(unpack(metaColor or SUBTEXT))
    local own = isTalent and (data.talentRanks[id] or 0) > 0 or (not isTalent and data.known[id])
    row.kind, row.id, row.noActions = nil, nil, noActions
    row.protected = false
    if own then
        row.kind, row.id = isTalent and 1 or 0, id
        row.protected = Protected(row.kind, id)
    end
    UI.LightIcon(row.icon, own and true or false)
    if row.protected then
        row.badge:Show()
    else
        row.badge:Hide()
    end
    local actions = own and not noActions
    row.meta:ClearAllPoints()
    if actions then
        row.die:Show()
        row.shield:Show()
        row.meta:SetPoint("RIGHT", row.die, "LEFT", -6, 0)
        local unlearn = row.kind == 0 and not RerollsOpen()
        local texture = unlearn and UNLEARN_ICON or DIE_ICON
        row.die.icon:SetTexture(texture)
        row.die.glow:SetTexture(texture)
        if unlearn then
            row.die.icon:SetVertexColor(1, 1, 1)
        else
            row.die.icon:SetVertexColor(unpack(GOLD))
        end
        row.die:SetAlpha(0.45)
        row.shield:SetAlpha(row.protected and 1 or 0.45)
        row.shield.icon:SetDesaturated(not row.protected)
    else
        row.die:Hide()
        row.shield:Hide()
        row.meta:SetPoint("RIGHT", -8, 0)
    end
    local selected = row.kind and not noActions and view.selected[row.kind .. "." .. id]
    row.selected = selected and true or false
    if selected then
        BoxColor(row, TAB_ON_FILL, TAB_ON_EDGE)
    else
        BoxColor(row, CLEAR, CLEAR)
    end
    row:SetAlpha(1)
end
W.MakeRow, W.FillRow = MakeRow, FillRow

-- The frame: header art, title, close, the size grip, moving and the kept layout -------------------------------------

frame:SetMovable(true)
frame:SetClampedToScreen(true)
frame:RegisterForDrag()                     -- moved by its header (below), not by any click in it
frame:SetScript("OnDragStart", nil)
frame:SetScript("OnDragStop", nil)

local function SaveLayout()
    if not EmberforgeClasslessDB then
        return
    end
    local point, _, relative, x, y = frame:GetPoint()
    EmberforgeClasslessDB.position = point and { point, relative, x, y } or nil
    EmberforgeClasslessDB.scale = frame:GetScale()
end

-- The window's size: smaller than its art by default; the grip scales it. Never wider or taller than the screen
-- (the scale chosen is kept: a smaller screen only shows it smaller for now).
local SCALE_MIN, SCALE_MAX, SCALE_DEFAULT = 0.5, 1.15, 0.78
local function FitScale(scale)
    local width, height = UIParent:GetWidth(), UIParent:GetHeight()
    scale = math.max(SCALE_MIN, math.min(SCALE_MAX, scale or SCALE_DEFAULT))
    if width and height and width > 0 and height > 0 then
        scale = math.min(scale, (width - 20) / WIDTH, (height - 20) / HEIGHT)
    end
    return scale
end

local function SetWindowScale(scale)
    local old, left, top = frame:GetScale(), frame:GetLeft(), frame:GetTop()
    scale = FitScale(scale)
    frame:SetScale(scale)
    if left and top then
        frame:ClearAllPoints()
        frame:SetPoint("TOPLEFT", UIParent, "BOTTOMLEFT", left * old / scale, top * old / scale)
    end
end

function UI.RestoreLayout()
    local db = EmberforgeClasslessDB or {}
    frame:SetScale(FitScale(db.scale))
    if db.position then
        frame:ClearAllPoints()
        frame:SetPoint(db.position[1], UIParent, db.position[2], db.position[3], db.position[4])
    end
end

local function ResetLayout()
    if EmberforgeClasslessDB then
        EmberforgeClasslessDB.scale, EmberforgeClasslessDB.position = nil, nil
    end
    frame:ClearAllPoints()
    frame:SetPoint("CENTER")
    frame:SetScale(FitScale(SCALE_DEFAULT))
end

do
    local drag = CreateFrame("Frame", nil, frame)
    drag:SetPoint("TOPLEFT", 0, 0)
    drag:SetPoint("TOPRIGHT", 0, 0)
    drag:SetHeight(58)
    drag:EnableMouse(true)
    drag:RegisterForDrag("LeftButton")
    drag:SetScript("OnDragStart", function() frame:StartMoving() end)
    drag:SetScript("OnDragStop", function()
        frame:StopMovingOrSizing()
        SaveLayout()
    end)
    W.drag = drag

    local glow = frame:CreateTexture(nil, "BORDER")
    glow:SetTexture(ART .. "HeaderGlow")
    glow:SetBlendMode("ADD")
    glow:SetWidth(760)
    glow:SetHeight(110)
    glow:SetPoint("TOP", 0, -1)
    tinsert(UI.theme, function(flat)
        if flat then
            glow:Hide()
        else
            glow:Show()
        end
    end)

    local title = Text(drag, "GameFontNormalHuge", nil, GOLD)
    title:SetFont("Fonts\\MORPHEUS.TTF", 22)
    title:SetShadowOffset(1, -1)
    title:SetPoint("TOPLEFT", frame, "TOPLEFT", 20, -18)
    title:SetText("Classless")

    local rule = frame:CreateTexture(nil, "ARTWORK")
    rule:SetTexture(0.86, 0.64, 0.32, 0.35)
    rule:SetHeight(1)
    rule:SetPoint("TOPLEFT", 14, -54)
    rule:SetPoint("TOPRIGHT", -14, -54)

    local close = CreateFrame("Button", nil, frame)
    close:SetWidth(26)
    close:SetHeight(26)
    close:SetPoint("TOPRIGHT", -12, HEADER_TOP - 2)
    close:SetNormalTexture(ART .. "Close")
    close:SetHighlightTexture(ART .. "RingHover", "ADD")
    close:SetScript("OnClick", function() frame:Hide() end)
    close:SetFrameLevel(drag:GetFrameLevel() + 2)
    W.close = close

    local grip = CreateFrame("Button", nil, frame)
    grip:SetWidth(18)
    grip:SetHeight(18)
    grip:SetPoint("BOTTOMRIGHT", -4, 4)
    grip:SetFrameLevel(frame:GetFrameLevel() + 30)
    grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
    grip:SetHighlightTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Highlight")
    grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
    grip:SetScript("OnMouseDown", function(self)
        self.from, self.scale = GetCursorPosition(), frame:GetScale()
    end)
    grip:SetScript("OnMouseUp", function(self)
        self.from = nil
        SaveLayout()
    end)
    grip:SetScript("OnUpdate", function(self)
        if not self.from then
            return
        end
        local x = GetCursorPosition()
        local moved = (x - self.from) / UIParent:GetEffectiveScale()
        SetWindowScale(self.scale * (1 + moved / (WIDTH * self.scale)))
    end)
    grip:SetScript("OnEnter", function(self)
        Tip(self, "Window size", "Drag to make the window larger or smaller. Drag the header to move it. "
            .. "Both are kept; the gear resets them.")
    end)
    grip:SetScript("OnLeave", HideTip)
    W.grip = grip
end

-- Layers and Escape: a menu or dialog open over the window is closed by Escape first; the window only once none is.
-- The window leaves UISpecialFrames while a layer is open and comes back a frame after the last one closes (not at
-- once: the same Escape, still going through UISpecialFrames, would close it too).
local layers = {}
local escapeLater = CreateFrame("Frame")
escapeLater:Hide()
local function Listed()
    for index = #UISpecialFrames, 1, -1 do
        if UISpecialFrames[index] == "EmberforgeClassless" then
            return index
        end
    end
end
local function UpdateEscape()
    local open = false
    for _, layer in ipairs(layers) do
        open = open or layer:IsShown()
    end
    if open then
        escapeLater:Hide()
        local index = Listed()
        while index do
            tremove(UISpecialFrames, index)
            index = Listed()
        end
    elseif not Listed() then
        escapeLater:Show()
    end
end
escapeLater:SetScript("OnUpdate", function(self)
    self:Hide()
    local open = false
    for _, layer in ipairs(layers) do
        open = open or layer:IsShown()
    end
    if not open and not Listed() then
        tinsert(UISpecialFrames, "EmberforgeClassless")
    end
end)
W.escapeLater = escapeLater
local function Layer(layer)
    layers[#layers + 1] = layer
    local name = layer:GetName()
    local listed = false
    for _, special in ipairs(UISpecialFrames) do
        listed = listed or special == name
    end
    if name and not listed then
        tinsert(UISpecialFrames, name)
    end
    layer:HookScript("OnShow", UpdateEscape)
    layer:HookScript("OnHide", UpdateEscape)
end
if not Listed() then
    tinsert(UISpecialFrames, "EmberforgeClassless")
end
W.Layer, W.UpdateEscape = Layer, UpdateEscape

-- Menus: dropdowns under the header chips. A click anywhere else in the window closes them. ------------------------

local menus = {}
local catcher = CreateFrame("Button", nil, frame)
catcher:SetAllPoints()
catcher:SetFrameLevel(frame:GetFrameLevel() + 40)
catcher:Hide()
local function CloseMenus(except)
    for _, menu in ipairs(menus) do
        if menu ~= except then
            menu:Hide()
        end
    end
end
catcher:SetScript("OnClick", function() CloseMenus() end)

local function Menu(name, width)
    local menu = CreateFrame("Frame", name, frame)
    menu:SetWidth(width)
    menu:SetFrameLevel(frame:GetFrameLevel() + 50)
    menu:EnableMouse(true)
    Box(menu, UI.WINDOW_FILL, UI.WINDOW_EDGE, true)
    menu:Hide()
    menu.items = Pool(function()
        local item = CreateFrame("Button", nil, menu)
        item:SetHeight(26)
        UI.RowHover(item)
        item.icon = item:CreateTexture(nil, "ARTWORK")
        item.icon:SetWidth(18)
        item.icon:SetHeight(18)
        item.icon:SetPoint("LEFT", 8, 0)
        item.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        item.label = Text(item, "GameFontHighlight")
        item.label:SetPoint("LEFT", 32, 0)
        item.right = Text(item, "GameFontHighlightSmall", nil, GREY)
        item.right:SetPoint("RIGHT", -10, 0)
        item.right:SetJustifyH("RIGHT")
        item:SetScript("OnClick", function(self)
            if self.disabled then
                return
            end
            if not self.keepOpen then
                menu:Hide()
            end
            if self.action then
                self.action()
            end
            if self.keepOpen then
                menu.Build()
            end
        end)
        item:SetScript("OnEnter", function(self)
            if self.tip then
                self.tip(self)
            end
        end)
        item:SetScript("OnLeave", HideTip)
        return item
    end)
    menu.notes = Pool(function()
        local note = Text(menu, "GameFontHighlightSmall", nil, GREY)
        note:SetWidth(width - 24)
        return note
    end)
    -- items: { label, action, icon, right, checked, disabled, note, tip, keepOpen }
    function menu.Fill(items)
        menu.items.Begin()
        menu.notes.Begin()
        local y = -8
        for _, entry in ipairs(items) do
            if entry.label then
                local item = menu.items.Next()
                item:SetPoint("TOPLEFT", 6, y)
                item:SetPoint("RIGHT", -6, 0)
                item.label:SetText(entry.label)
                item.label:SetTextColor(unpack(entry.disabled and GREY or entry.color or { 1, 1, 1 }))
                if entry.icon then
                    item.icon:SetTexture(entry.icon)
                    item.icon:Show()
                elseif entry.checked ~= nil then
                    item.icon:SetTexture(entry.checked and "Interface\\Buttons\\UI-CheckBox-Check" or nil)
                    item.icon:Show()
                else
                    item.icon:Hide()
                end
                item.right:SetText(entry.right or "")
                item.action, item.disabled, item.tip, item.keepOpen = entry.action, entry.disabled, entry.tip,
                    entry.keepOpen
                y = y - 27
            end
            if entry.note then
                local note = menu.notes.Next()
                note:SetPoint("TOPLEFT", 14, y - 1)
                note:SetText(entry.note)
                y = y - (note:GetStringHeight() or 12) - 8
            end
        end
        menu:SetHeight(-y + 6)
    end
    function menu.Open(anchor)
        CloseMenus(menu)
        menu:ClearAllPoints()
        menu:SetPoint("TOPLEFT", anchor, "BOTTOMLEFT", 0, -4)
        if menu.Build then
            menu.Build()
        end
        menu:Show()
    end
    function menu.Toggle(anchor)
        if menu:IsShown() then
            menu:Hide()
        else
            menu.Open(anchor)
        end
    end
    menu:HookScript("OnShow", function() catcher:Show() end)
    menu:HookScript("OnHide", function()
        local open = false
        for _, other in ipairs(menus) do
            open = open or other:IsShown()
        end
        if not open then
            catcher:Hide()
        end
    end)
    menus[#menus + 1] = menu
    Layer(menu)
    return menu
end
W.Menu, W.CloseMenus = Menu, CloseMenus
frame:HookScript("OnHide", function() CloseMenus() end)

-- The header: the role and the Eyes as chips, the search and the gear ----------------------------------------------

local function Chip(x, width, caption, onClick)
    local chip = CreateFrame("Button", nil, W.drag)
    chip:SetWidth(width)
    chip:SetHeight(32)
    chip:SetPoint("TOPLEFT", frame, "TOPLEFT", x, HEADER_TOP)
    chip:SetFrameLevel(W.drag:GetFrameLevel() + 2)
    Box(chip, CELL_FILL, CELL_EDGE, true)
    UI.RowHover(chip)
    chip.icon = chip:CreateTexture(nil, "ARTWORK")
    chip.icon:SetWidth(22)
    chip.icon:SetHeight(22)
    chip.icon:SetPoint("LEFT", 6, 0)
    chip.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
    chip.caption = Text(chip, "GameFontHighlightSmall", nil, SUBTEXT)
    chip.caption:SetPoint("TOPLEFT", 34, -4)
    chip.caption:SetText(caption)
    chip.value = Text(chip, "GameFontHighlight")
    chip.value:SetPoint("BOTTOMLEFT", 34, 4)
    chip.value:SetPoint("RIGHT", onClick and -18 or -6, 0)
    chip.value:SetHeight(14)
    if onClick then
        chip.caret = Text(chip, "GameFontNormalSmall", nil, SUBTEXT)
        chip.caret:SetPoint("RIGHT", -7, 0)
        chip.caret:SetText("v")
        chip:SetScript("OnClick", onClick)
    end
    chip:SetScript("OnLeave", HideTip)
    return chip
end

do
    local roleMenu = Menu("EmberforgeClasslessRoleMenu", 240)
    local gearMenu = Menu("EmberforgeClasslessGearMenu", 300)
    W.roleMenu, W.gearMenu = roleMenu, gearMenu

    local role = Chip(142, 150, "Role", function(self) roleMenu.Toggle(self) end)
    role:SetScript("OnEnter", function(self)
        local info = UI.ROLE_INFO[data.role]
        if info then
            UI.RoleTooltip(self, info, "ANCHOR_BOTTOM")
            GameTooltip:AddLine("Click to change.", 0.3, 1, 0.3)
            GameTooltip:Show()
        else
            Tip(self, "Role", "Changes what Wildcard rolls for you. Click to choose one.", "ANCHOR_BOTTOM")
        end
    end)
    local eyes = Chip(298, 150, "Eyes of Unlearning")
    eyes.icon:SetTexture(EYE_ICON)
    eyes:SetScript("OnEnter", function(self)
        Tip(self, "Eyes of Unlearning", "Each reroll spends one (once or several at once), each targeted try "
            .. (TARGETED_COST == 1 and "one too" or TARGETED_COST) .. ". Silas Darkmoon in any of the Main Cities has more.", "ANCHOR_BOTTOM")
    end)
    W.chips = { role = role, eyes = eyes }

    function roleMenu.Build()
        local items = {}
        for _, info in ipairs(UI.ROLE_INFO) do
            items[#items + 1] = { label = info.name, icon = "Interface\\Icons\\" .. info.icon,
                right = info.id == data.role and "Current" or nil,
                color = info.id == data.role and GOLD or nil,
                action = function()
                    if data.role ~= info.id then
                        UI.Send("ROLE," .. info.id)
                    end
                end,
                tip = function(item) UI.RoleTooltip(item, info, "ANCHOR_RIGHT") end }
        end
        items[#items + 1] = { note = "Your role changes what Wildcard rolls next, not what you already have. "
            .. "Not in combat." }
        roleMenu.Fill(items)
    end

    function gearMenu.Build()
        local db = EmberforgeClasslessDB or {}
        local items = {
            { label = "Hide protected", checked = db.hideLocked and true or false, keepOpen = true,
                action = function()
                    db.hideLocked = not db.hideLocked or nil
                    UI.Refresh()
                end,
                note = "Leave your protected abilities and talents out of your lists." },
            { label = "Instant rolls", checked = db.instantRolls and true or false, keepOpen = true,
                action = function() db.instantRolls = not db.instantRolls or nil end,
                note = "Wildcard rolls open straight on what you got." },
            { label = "Show roll odds", checked = db.showOdds and true or false, keepOpen = true,
                action = function()
                    db.showOdds = not db.showOdds or nil
                    if EmberforgeClasslessOdds then
                        EmberforgeClasslessOdds.Update()
                    end
                end,
                note = "A panel beside the window: the chance of each ability or talent on your next roll." },
        }
        if UI.ElvUIEngine() then
            items[#items + 1] = { label = "ElvUI look", checked = not db.ownLook, keepOpen = true,
                action = function()
                    db.ownLook = not db.ownLook or nil
                    UI.ApplyTheme()
                    UI.Refresh()
                end,
                note = "Flat panels in ElvUI's colors. Off: the Classless window's own look." }
        end
        items[#items + 1] = { label = "Reset size and position", action = ResetLayout }
        gearMenu.Fill(items)
    end

    local gear = CreateFrame("Button", nil, W.drag)
    gear:SetWidth(32)
    gear:SetHeight(32)
    gear:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -46, HEADER_TOP)
    gear:SetFrameLevel(W.drag:GetFrameLevel() + 2)
    Box(gear, CELL_FILL, CELL_EDGE, true)
    UI.RowHover(gear)
    local cog = gear:CreateTexture(nil, "ARTWORK")
    cog:SetTexture(GEAR_ICON)
    cog:SetVertexColor(unpack(GOLD))
    cog:SetWidth(18)
    cog:SetHeight(18)
    cog:SetPoint("CENTER")
    gear:SetScript("OnClick", function(self)
        gearMenu.Toggle(self)
        if gearMenu:IsShown() then
            gearMenu:ClearAllPoints()
            gearMenu:SetPoint("TOPRIGHT", self, "BOTTOMRIGHT", 0, -4)
        end
    end)
    gear:SetScript("OnEnter", function(self) Tip(self, "Options", nil, "ANCHOR_BOTTOM") end)
    gear:SetScript("OnLeave", HideTip)
    W.gear = gear

    -- The search: one box for all three columns (your abilities, your talents, every class in the Codex). Picking a
    -- class in the Codex clears it.
    local box = CreateFrame("Frame", nil, W.drag)
    box:SetHeight(32)
    box:SetWidth(340)
    box:SetPoint("TOPRIGHT", frame, "TOPRIGHT", -84, HEADER_TOP)
    box:SetFrameLevel(W.drag:GetFrameLevel() + 2)
    Box(box, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    local magnifier = box:CreateTexture(nil, "ARTWORK")
    magnifier:SetTexture(ART .. "Search")
    magnifier:SetVertexColor(unpack(SUBTEXT))
    magnifier:SetWidth(14)
    magnifier:SetHeight(14)
    magnifier:SetPoint("LEFT", 9, 0)
    local search = CreateFrame("EditBox", "EmberforgeClasslessSearch", box)
    search:SetPoint("TOPLEFT", 28, 0)
    search:SetPoint("BOTTOMRIGHT", -26, 0)
    search:SetFontObject(GameFontHighlight)
    search:SetAutoFocus(false)
    local hint = Text(search, "GameFontDisable")
    hint:SetPoint("LEFT", 0, 0)
    hint:SetText("Search your build and every class")
    local clear = CreateFrame("Button", nil, box)
    clear:SetWidth(18)
    clear:SetHeight(18)
    clear:SetPoint("RIGHT", -6, 0)
    clear:SetNormalTexture("Interface\\FriendsFrame\\ClearBroadcastIcon")
    clear:SetScript("OnClick", function()
        search:SetText("")
        search:ClearFocus()
    end)
    clear:SetScript("OnEnter", function(self) Tip(self, "Clear the search") end)
    clear:SetScript("OnLeave", HideTip)
    search:SetScript("OnTextChanged", function(self)
        local text = self:GetText() or ""
        if text ~= view.search then
            view.search = text
            wipe(view.offsets)
            UI.Refresh()
        end
        if text == "" then
            hint:Show()
            clear:Hide()
        else
            hint:Hide()
            clear:Show()
        end
    end)
    search:SetScript("OnEscapePressed", search.ClearFocus)
    search:SetScript("OnEnterPressed", search.ClearFocus)
    clear:Hide()
    W.search = search

    function W.RefreshHeader()
        local info = UI.ROLE_INFO[data.role]
        role.icon:SetTexture(info and ("Interface\\Icons\\" .. info.icon) or "Interface\\Icons\\INV_Misc_QuestionMark")
        role.value:SetText(info and info.name or (EMBER .. "Choose one|r"))
        local count = Eyes()
        eyes.value:SetText(count > 0 and tostring(count) or "|cffff5a4anone|r")
    end
end

-- Specializations: a tab each along the top of your build (a click switches), Rename and Protect for the active one,
-- and "+" for the empty ones and the next to buy ----------------------------------------------------------------

local function ActivateSpec(spec)
    if spec.index ~= data.specs.active then
        UI.SpecUI.Send("ACTIVATE," .. spec.index)
    end
end

local function SpecBlocked(spec)
    return spec.index ~= data.specs.active and spec.index > 0 and not data.specs.capped
end

do
    local strip = CreateFrame("Frame", nil, frame)
    strip:SetWidth(BUILD_W)
    strip:SetHeight(STRIP_H)
    strip:SetPoint("TOPLEFT", BUILD_X, BODY_TOP)
    local tabs = Pool(function()
        local tab = CreateFrame("Button", nil, strip)
        tab:SetHeight(STRIP_H)
        Box(tab, CELL_FILL, CELL_EDGE, true)
        UI.RowHover(tab)
        tab.icon = UI.FramedIcon(tab, 22)
        tab.icon:SetPoint("LEFT", 8, 0)
        tab.numeral = Text(tab, "GameFontNormalSmall", nil, GREY)
        tab.numeral:SetPoint("LEFT", tab.icon, "RIGHT", 7, 0)
        tab.name = Text(tab, "GameFontHighlight", 11)
        tab.name:SetPoint("LEFT", tab.numeral, "RIGHT", 5, 0)
        tab.name:SetPoint("RIGHT", -6, 0)
        tab.name:SetHeight(13)
        tab:SetScript("OnClick", function(self)
            if self.spec and not SpecBlocked(self.spec) then
                ActivateSpec(self.spec)
            end
        end)
        tab:SetScript("OnEnter", function(self)
            local spec = self.spec
            if spec.index == data.specs.active then
                Tip(self, spec.name, "Active." .. (spec.locked and " Protected: nothing of it can be rerolled." or ""),
                    "ANCHOR_BOTTOM")
            elseif SpecBlocked(spec) then
                Tip(self, spec.name, "Every specialization but the first opens at level 60.", "ANCHOR_BOTTOM")
            else
                Tip(self, spec.name, "Click to switch to its abilities and talents (not in combat)."
                    .. (spec.locked and " Protected." or ""), "ANCHOR_BOTTOM")
            end
        end)
        tab:SetScript("OnLeave", HideTip)
        return tab
    end)
    local specMenu = Menu("EmberforgeClasslessSpecMenu", 280)
    W.specMenu, W.specTabs = specMenu, tabs

    local more = Button(strip, 30, STRIP_H, "+", function(self) specMenu.Toggle(self) end)
    more:SetScript("OnEnter", function(self)
        Tip(self, "More specializations", "The empty ones, and the next one to buy.", "ANCHOR_BOTTOM")
    end)
    more:SetScript("OnLeave", HideTip)
    local protect = CreateFrame("Button", nil, strip)
    protect:SetWidth(36)
    protect:SetHeight(STRIP_H)
    protect:SetPoint("TOPRIGHT", 0, 0)
    Box(protect, CELL_FILL, CELL_EDGE, true)
    UI.RowHover(protect)
    protect.icon = protect:CreateTexture(nil, "ARTWORK")
    protect.icon:SetTexture(SHIELD_ICON)
    protect.icon:SetVertexColor(unpack(GOLD))
    protect.icon:SetWidth(18)
    protect.icon:SetHeight(18)
    protect.icon:SetPoint("CENTER")
    protect:SetScript("OnClick", function()
        local spec = ActiveSpec()
        if spec then
            UI.SpecUI.Send("LOCK," .. spec.index .. "," .. (spec.locked and 0 or 1))
        end
    end)
    protect:SetScript("OnEnter", function(self)
        local spec = ActiveSpec()
        if spec and spec.locked then
            Tip(self, "Unprotect " .. spec.name, "Its abilities and talents can be rerolled again, and you can "
                .. "prestige.", "ANCHOR_BOTTOM")
        else
            Tip(self, "Protect " .. (spec and spec.name or "it"), "Nothing of the active specialization can be "
                .. "rerolled; you can't prestige until you unprotect it.", "ANCHOR_BOTTOM")
        end
    end)
    protect:SetScript("OnLeave", HideTip)
    local rename = Button(strip, 70, STRIP_H, "Rename", function() UI.SpecUI.Picker(data.specs.active) end)
    rename:SetPoint("RIGHT", protect, "LEFT", -4, 0)
    rename:SetScript("OnEnter", function(self)
        Tip(self, "Rename", "A name and an icon for the active specialization.", "ANCHOR_BOTTOM")
    end)
    rename:SetScript("OnLeave", HideTip)
    W.strip = { more = more, protect = protect, rename = rename }

    local function Lists()
        local ready, empty, toBuy = {}, {}, {}
        for index = 0, 13 do
            local spec = data.specs[index]
            if spec then
                if not spec.owned then
                    toBuy[#toBuy + 1] = spec
                elseif spec.used or index == data.specs.active then
                    ready[#ready + 1] = spec
                else
                    empty[#empty + 1] = spec
                end
            end
        end
        return ready, empty, toBuy
    end

    function specMenu.Build()
        local _, empty, toBuy = Lists()
        local items = {}
        for _, spec in ipairs(empty) do
            local blocked = SpecBlocked(spec)
            items[#items + 1] = { label = spec.name, icon = UI.SpecUI.Icon(spec),
                right = UI.SPEC_NUMERALS[spec.index] .. "  empty", disabled = blocked,
                action = function() ActivateSpec(spec) end,
                tip = function(item)
                    Tip(item, spec.name, blocked and "Every specialization but the first opens at level 60."
                        or "Empty: activate it, then prestige while it's active to build it.")
                end }
        end
        if #toBuy > 0 then
            items[#items + 1] = { note = "Silas Darkmoon sells specialization " .. UI.SPEC_NUMERALS[toBuy[1].index]
                .. " for " .. UI.SpecUI.Thousands(toBuy[1].price) .. " Emberspark." }
        end
        if #items == 0 then
            items[1] = { note = "Every specialization you have is in the tabs." }
        end
        specMenu.Fill(items)
        specMenu:ClearAllPoints()
        specMenu:SetPoint("TOPLEFT", more, "BOTTOMLEFT", 0, -4)
    end

    function W.RefreshStrip()
        tabs.Begin()
        if not data.specs.loaded then
            more:Hide()
            return
        end
        local ready, empty, toBuy = Lists()
        local right = 36 + 4 + 70 + 4
        if #empty + #toBuy > 0 then
            right = right + 30 + 4
            more:ClearAllPoints()
            more:SetPoint("RIGHT", rename, "LEFT", -4, 0)
            more:Show()
        else
            more:Hide()
        end
        local count = math.max(1, #ready)
        local width = (BUILD_W - right - (count - 1) * 4) / count
        for position, spec in ipairs(ready) do
            local tab = tabs.Next()
            tab.spec = spec
            tab:SetWidth(width)
            tab:SetPoint("TOPLEFT", (position - 1) * (width + 4), 0)
            tab.icon:SetTexture(UI.SpecUI.Icon(spec))
            local active = spec.index == data.specs.active
            UI.LightIcon(tab.icon, active or not SpecBlocked(spec))
            tab.numeral:SetText(UI.SPEC_NUMERALS[spec.index])
            tab.name:SetText(spec.name)
            if width >= 84 then
                tab.name:Show()
            else
                tab.name:Hide()
            end
            if width >= 52 then
                tab.numeral:Show()
            else
                tab.numeral:Hide()
            end
            BoxColor(tab, active and TAB_ON_FILL or CELL_FILL, active and TAB_ON_EDGE or CELL_EDGE)
            tab.name:SetTextColor(unpack(active and { 1, 1, 1 } or { 0.85, 0.8, 0.72 }))
            tab.numeral:SetTextColor(unpack(active and GOLD or GREY))
            tab:SetAlpha(SpecBlocked(spec) and 0.5 or 1)
        end
        local spec = ActiveSpec()
        protect.icon:SetDesaturated(not (spec and spec.locked))
        protect.icon:SetAlpha(spec and spec.locked and 1 or 0.6)
        BoxColor(protect, CELL_FILL, spec and spec.locked and TAB_ON_EDGE or CELL_EDGE)
    end
end

-- Your build: your abilities (two to a line, by class or A-Z) and your talents (with rank and tree) -------------

-- The tree a talent is on: its class and order, and the tree's name.
local function TalentTree(talent)
    for class, trees in pairs(data.trees) do
        for order, tab in pairs(trees) do
            if tab == talent.tab then
                local info = UI.TREES[class] and UI.TREES[class][order]
                return class, order, info and info[1] or ""
            end
        end
    end
end

local function Matches(text, search)
    return search == "" or (text or ""):lower():find(search, 1, true) ~= nil
end

do
    local abilities = Pane(frame, BUILD_X, PANES_Y, ABILITIES_W, PANE_H, "Abilities")
    local LIST_TOP, LINE, HEADER_LINE, COLUMNS = -36, 27, 21, 2
    local ROW_WIDTH = (ABILITIES_W - 26 - (COLUMNS - 1) * 6) / COLUMNS
    local rows = Pool(function() return MakeRow(abilities, 26) end)
    local groups = Pool(function()
        local group = CreateFrame("Frame", nil, abilities)
        group:SetHeight(18)
        group.icon = group:CreateTexture(nil, "ARTWORK")
        group.icon:SetWidth(15)
        group.icon:SetHeight(15)
        group.icon:SetPoint("LEFT", 2, 0)
        group.label = Text(group, "GameFontNormalSmall", nil, SUBTEXT)
        group.label:SetPoint("LEFT", 22, 0)
        group.rule = group:CreateTexture(nil, "ARTWORK")
        group.rule:SetTexture(0.86, 0.64, 0.32, 0.2)
        group.rule:SetHeight(1)
        group.rule:SetPoint("LEFT", group.label, "RIGHT", 8, 0)
        group.rule:SetPoint("RIGHT", 0, 0)
        return group
    end)
    local scroller = Scroller(abilities, "build", LIST_TOP, 10)
    local emptyAbilities = EmptyState(abilities)
    local byClass = Button(abilities, 70, 22, "By class", function()
        view.sort = "class"
        view.offsets.build = 0
        UI.Refresh()
    end)
    local byName = Button(abilities, 50, 22, "A-Z", function()
        view.sort = "az"
        view.offsets.build = 0
        UI.Refresh()
    end)
    byName:SetPoint("TOPRIGHT", -10, -7)
    byClass:SetPoint("RIGHT", byName, "LEFT", -4, 0)
    byClass:SetScript("OnEnter", function(self) Tip(self, "By class", "Grouped by the class each comes from.") end)
    byClass:SetScript("OnLeave", HideTip)

    local talents = Pane(frame, TALENTS_X, PANES_Y, TALENTS_W, PANE_H, "Talents")
    local TALENT_LINE = 25
    local talentRows = Pool(function() return MakeRow(talents, 24) end)
    local talentScroller = Scroller(talents, "buildTalents", LIST_TOP, 10)
    local emptyTalents = EmptyState(talents)
    local meter = CreateFrame("Frame", nil, emptyTalents)
    meter:SetWidth(200)
    meter:SetHeight(8)
    meter:SetPoint("TOP", emptyTalents.small, "BOTTOM", 0, -8)
    Box(meter, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    meter.fill = meter:CreateTexture(nil, "ARTWORK")
    meter.fill:SetTexture(1, 0.55, 0.12, 0.9)
    meter.fill:SetPoint("TOPLEFT", 1, -1)
    meter.fill:SetPoint("BOTTOMLEFT", 1, 1)

    -- The selection bar covers the panes' last lines while it shows.
    local function Room()
        return PANE_H + LIST_TOP - 10 - (next(view.selected) and 48 or 0)
    end

    local function MyAbilities(search)
        local list = {}
        for _, ability in ipairs(UI.KnownAbilities()) do
            if Matches(SpellName(ability.id), search) or Matches(UI.CLASS_NAMES[ability.class], search) then
                list[#list + 1] = ability
            end
        end
        return list
    end

    local CAPSTONE, ALL = "capstone", "all"
    local function Lines(list)
        local lines = {}
        local function Pairs(members, withClass)
            for first = 1, #members, COLUMNS do
                lines[#lines + 1] = { height = LINE, rows = { unpack(members, first,
                    math.min(#members, first + COLUMNS - 1)) }, withClass = withClass }
            end
        end
        -- Your capstones first, above everything, in either view.
        local capstones, rest = {}, {}
        for _, ability in ipairs(list) do
            tinsert(data.capstones[ability.id] and capstones or rest, ability)
        end
        if #capstones > 0 then
            lines[#lines + 1] = { header = CAPSTONE, count = #capstones, height = HEADER_LINE }
            Pairs(capstones, true)
        end
        if view.sort == "class" then
            local byClassId, order = {}, {}
            for _, ability in ipairs(rest) do
                if not byClassId[ability.class] then
                    byClassId[ability.class] = {}
                    order[#order + 1] = ability.class
                end
                tinsert(byClassId[ability.class], ability)
            end
            -- A-Z by the class's name: a new roll never moves the classes around.
            table.sort(order, function(a, b)
                return (UI.CLASS_NAMES[a] or "") < (UI.CLASS_NAMES[b] or "")
            end)
            for _, class in ipairs(order) do
                lines[#lines + 1] = { header = class, count = #byClassId[class], height = HEADER_LINE }
                Pairs(byClassId[class])
            end
        else
            if #capstones > 0 and #rest > 0 then
                lines[#lines + 1] = { header = ALL, count = #rest, height = HEADER_LINE }
            end
            Pairs(rest, true)
        end
        return lines
    end

    local function RefreshAbilities(search)
        local list = MyAbilities(search)
        local total = 0
        for id in pairs(data.known) do
            total = total + (data.abilities[id] and 1 or 0)
        end
        abilities.count:SetText(#list == total and tostring(total) or (#list .. " of " .. total))
        Select(byClass, view.sort == "class")
        Select(byName, view.sort == "az")
        rows.Begin()
        groups.Begin()
        local lines = Lines(list)
        local heights = {}
        for index, line in ipairs(lines) do
            heights[index] = line.height
        end
        local room = Room()
        local offset = scroller.Update(heights, room)
        local y = LIST_TOP - 2
        for index = offset + 1, #lines do
            local line = lines[index]
            if (LIST_TOP - 2 - y) + line.height > room then
                break
            end
            if line.header then
                local group = groups.Next()
                group:SetPoint("TOPLEFT", 12, y - 1)
                group:SetPoint("RIGHT", -16, 0)
                local name
                if line.header == CAPSTONE then
                    group.icon:SetTexture("Interface\\Icons\\Achievement_Level_60")
                    group.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                    name = "|cffff8000Capstone|r"
                elseif line.header == ALL then
                    group.icon:SetTexture("Interface\\Icons\\INV_Misc_Book_09")
                    group.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
                    name = "Abilities"
                else
                    UI.SetClassPortrait(group.icon, line.header, 0.015)
                    name = UI.CLASS_NAMES[line.header] or ""
                end
                group.label:SetText(name .. "  |cff9a8a78" .. line.count .. "|r")
            else
                for column, ability in ipairs(line.rows) do
                    local row = rows.Next()
                    row:SetWidth(ROW_WIDTH)
                    row:SetPoint("TOPLEFT", 8 + (column - 1) * (ROW_WIDTH + 6), y)
                    FillRow(row, ability, false, line.withClass and (UI.CLASS_NAMES[ability.class] or "") or nil,
                        GREY)
                end
            end
            y = y - line.height
        end
        if not data.loaded then
            emptyAbilities.Set("", "Loading your abilities...")
        elseif #list == 0 and search ~= "" then
            emptyAbilities.Set("", "No ability of yours matches \"" .. view.search .. "\".",
                "The Codex on the right shows every class's.")
        elseif #list == 0 then
            emptyAbilities.Set("", "You know no abilities yet.", UI.Picking()
                and "Choose your starting abilities in the Codex on the right." or nil)
        else
            emptyAbilities:Hide()
        end
    end

    local function RefreshTalents(search)
        local list = {}
        for _, talent in ipairs(UI.OwnedTalents()) do
            local _, _, treeName = TalentTree(talent)
            talent.treeName = treeName or ""
            if Matches(TalentName(talent), search) or Matches(talent.treeName, search) then
                list[#list + 1] = talent
            end
        end
        table.sort(list, function(a, b)
            if a.treeName ~= b.treeName then
                return a.treeName < b.treeName
            end
            return TalentName(a) < TalentName(b)
        end)
        local total = #UI.OwnedTalents()
        talents.count:SetText(#list == total and tostring(total) or (#list .. " of " .. total))
        talentRows.Begin()
        local heights = {}
        for index = 1, #list do
            heights[index] = TALENT_LINE
        end
        local room = Room()
        local offset = talentScroller.Update(heights, room)
        local y = LIST_TOP - 2
        for index = offset + 1, math.min(#list, offset + math.floor(room / TALENT_LINE)) do
            local talent = list[index]
            local row = talentRows.Next()
            row:SetPoint("TOPLEFT", 8, y)
            row:SetPoint("RIGHT", -16, 0)
            local rank = data.talentRanks[talent.id] or 0
            local full = rank >= #talent.ranks
            FillRow(row, talent, true, (full and "|cffffd100" or "|cff8cf273") .. rank .. "/" .. #talent.ranks
                .. "|r  " .. talent.treeName, GREY)
            y = y - TALENT_LINE
        end
        meter:Hide()
        if #list > 0 then
            emptyTalents:Hide()
        elseif search ~= "" and total > 0 then
            emptyTalents.Set("", "No talent of yours matches your search.")
        elseif UnitLevel("player") < 10 then
            emptyTalents.Set("Lv 10", "Wildcard rolls your first talent at level 10.",
                "Level " .. UnitLevel("player") .. " of 10")
            meter:Show()
            meter.fill:SetWidth(math.max(1, 198 * UnitLevel("player") / 10))
        else
            emptyTalents.Set("", "No talents yet.", "Wildcard rolls one at each level from 10.")
        end
    end

    W.build = { abilities = abilities, rows = rows, groups = groups, byClass = byClass, byName = byName,
        talents = talents, talentRows = talentRows, emptyAbilities = emptyAbilities, emptyTalents = emptyTalents,
        meter = meter }

    function W.RefreshBuild()
        local search = view.search:lower()
        RefreshAbilities(search)
        RefreshTalents(search)
    end
end

-- The Codex: every class, one at a time (its abilities by tree, or its talent trees), or the search's matches in
-- every class ---------------------------------------------------------------------------------------------------

-- Talent trees: a tree's talents on its art with the prerequisite arrows. The rows close up to fit the tree's
-- height (a tree of eleven rows in the Codex's column).
local TALENT_SIZE, TALENT_STEP_Y, TALENT_TOP = 34, 49, 12
local LIT, UNLIT = { 1, 0.74, 0.3, 1 }, { 0.5, 0.48, 0.45, 0.9 }

local function TreeView(parent, width, height)
    local tree = CreateFrame("Frame", nil, parent)
    tree:SetWidth(width)
    tree:SetHeight(height)
    local stepX = math.min(96, (width - 30 - TALENT_SIZE) / 3)
    local left = (width - 3 * stepX - TALENT_SIZE) / 2
    local stepY = TALENT_STEP_Y
    -- The tree's art: Blizzard's four pieces (256 and 64 wide, 256 and 128 tall) show only their top-left 296 by 332
    -- in the talent frame; below and right of that they are empty dark. That part is stretched over the whole tree.
    local ART_W, ART_H = 296, 332
    tree.backgrounds = {}
    for index, part in ipairs({ { "TopLeft", 256, 256 }, { "TopRight", ART_W - 256, 256 },
        { "BottomLeft", 256, ART_H - 256 }, { "BottomRight", ART_W - 256, ART_H - 256 } }) do
        local texture = tree:CreateTexture(nil, "BACKGROUND")
        texture:SetWidth(width * part[2] / ART_W)
        texture:SetHeight(height * part[3] / ART_H)
        texture:SetTexCoord(0, part[2] < 256 and part[2] / 64 or 1, 0, part[3] < 256 and part[3] / 128 or 1)
        texture.part = part[1]
        tree.backgrounds[index] = texture
    end
    tree.backgrounds[1]:SetPoint("TOPLEFT")
    tree.backgrounds[2]:SetPoint("TOPLEFT", tree.backgrounds[1], "TOPRIGHT")
    tree.backgrounds[3]:SetPoint("TOPLEFT", tree.backgrounds[1], "BOTTOMLEFT")
    tree.backgrounds[4]:SetPoint("TOPLEFT", tree.backgrounds[1], "BOTTOMRIGHT")
    local shade = tree:CreateTexture(nil, "BORDER")
    shade:SetTexture(ART .. "Shade")
    shade:SetAllPoints()
    tree.note = Text(tree, "GameFontDisable")
    tree.note:SetPoint("CENTER", 0, 20)
    tree.note:SetJustifyH("CENTER")
    tree.note:SetText("No talent tree yet")
    local function X(col) return left + col * stepX end
    local function Y(row) return -(TALENT_TOP + row * stepY) end

    tree.buttons = Pool(function()
        local button = CreateFrame("Button", nil, tree)
        button:SetWidth(TALENT_SIZE)
        button:SetHeight(TALENT_SIZE)
        button:SetFrameLevel(tree:GetFrameLevel() + 3)
        button.icon = UI.FramedIcon(button, TALENT_SIZE)
        button.icon:SetPoint("CENTER")
        button.badge = button:CreateTexture(nil, "OVERLAY")
        button.badge:SetTexture(0.02, 0.015, 0.01, 0.9)
        button.badge:SetWidth(16)
        button.badge:SetHeight(13)
        button.badge:SetPoint("BOTTOMRIGHT", 5, -4)
        button.rank = button:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
        button.rank:SetPoint("CENTER", button.badge, "CENTER", 0, 0)
        button.rank:SetJustifyH("CENTER")
        local hover = button:CreateTexture(nil, "HIGHLIGHT")
        hover:SetTexture(ART .. "IconGlow")
        hover:SetBlendMode("ADD")
        hover:SetWidth(TALENT_SIZE * 1.9)
        hover:SetHeight(TALENT_SIZE * 1.9)
        hover:SetPoint("CENTER")
        button.mark = button:CreateTexture(nil, "OVERLAY")
        button.mark:SetTexture(ART .. "RingSelected")
        button.mark:SetBlendMode("ADD")
        button.mark:SetWidth(TALENT_SIZE * 1.6)
        button.mark:SetHeight(TALENT_SIZE * 1.6)
        button.mark:SetPoint("CENTER")
        button.mark:Hide()
        button:SetScript("OnEnter", function(self)
            TalentTooltip(self, self.talent)
            if (data.talentRanks[self.talent.id] or 0) > 0 and not data.talentAbilities[self.talent.id] then
                Hint(view.selected["1." .. self.talent.id] and "Click to unselect." or "Click to select.")
                GameTooltip:Show()
            end
        end)
        button:SetScript("OnLeave", HideTip)
        button:SetScript("OnClick", function(self)
            if IsModifiedClick("CHATLINK") then
                UI.InsertLink(UI.TalentChatLink(self.talent))
            elseif (data.talentRanks[self.talent.id] or 0) > 0 and not data.talentAbilities[self.talent.id] then
                ToggleSelected(1, self.talent.id, true)
            end
        end)
        button:RegisterForDrag("LeftButton")
        button:SetScript("OnDragStart", function(self)
            if (data.talentRanks[self.talent.id] or 0) > 0 then
                UI.DragSpell(self.talent.ranks[1])
            end
        end)
        return button
    end)
    local lines = Pool(function() return tree:CreateTexture(nil, "ARTWORK") end)
    local heads = Pool(function() return tree:CreateTexture(nil, "ARTWORK") end)
    tree.lines, tree.heads = lines, heads

    local function Branch(x1, y1, x2, y2, lit)
        local line = lines.Next()
        line:SetTexture(unpack(lit and LIT or UNLIT))
        if x1 == x2 then
            line:SetWidth(3)
            line:SetHeight(math.abs(y1 - y2))
            line:SetPoint("TOPLEFT", x1 - 1.5, math.max(y1, y2))
        else
            line:SetWidth(math.abs(x1 - x2))
            line:SetHeight(3)
            line:SetPoint("TOPLEFT", math.min(x1, x2), y1 + 1.5)
        end
    end
    local function Arrowhead(direction, x, y, lit)
        local arrow = heads.Next()
        arrow:SetTexture(ART .. (direction == "down" and "ArrowDown" or "ArrowRight"))
        if direction == "left" then
            arrow:SetTexCoord(1, 0, 0, 1)
        else
            arrow:SetTexCoord(0, 1, 0, 1)
        end
        arrow:SetVertexColor(unpack(lit and LIT or UNLIT))
        arrow:SetWidth(14)
        arrow:SetHeight(14)
        arrow:SetPoint("CENTER", tree, "TOPLEFT", x, y)
    end
    local function Arrow(from, to)
        local lit = (data.talentRanks[from.id] or 0) >= to.requiresRank
        local half = TALENT_SIZE / 2
        local fromX, fromY = X(from.col) + half, Y(from.row) - half
        local toX, toY = X(to.col) + half, Y(to.row) - half
        if from.row == to.row then
            local side = to.col > from.col and 1 or -1
            Branch(fromX + side * (half + 3), fromY, toX - side * (half + 8), toY, lit)
            Arrowhead(side > 0 and "right" or "left", toX - side * (half + 7), toY, lit)
        else
            if from.col ~= to.col then
                local side = to.col > from.col and 1 or -1
                Branch(fromX + side * (half + 3), fromY, toX + 1.5 * side, fromY, lit)
                Branch(toX, fromY, toX, toY + half + 8, lit)
            else
                Branch(fromX, fromY - half - 3, toX, toY + half + 8, lit)
            end
            Arrowhead("down", toX, toY + half + 7, lit)
        end
    end

    -- Shows a class's tree (1-3); gives its talents held.
    function tree.Display(class, order)
        tree.buttons.Begin()
        lines.Begin()
        heads.Begin()
        local info = UI.TREES[class] and UI.TREES[class][order]
        local tab = data.trees[class] and data.trees[class][order]
        for _, texture in ipairs(tree.backgrounds) do
            texture:SetTexture(info and info[2] and ("Interface\\TalentFrame\\" .. info[2] .. "-" .. texture.part)
                or nil)
        end
        local talents = tab and data.talents[tab] or {}
        local lastRow = 1
        for _, talent in ipairs(talents) do
            lastRow = math.max(lastRow, talent.row)
        end
        stepY = math.min(TALENT_STEP_Y, (height - TALENT_TOP - TALENT_SIZE - 8) / lastRow)
        local byId = {}
        for _, talent in ipairs(talents) do
            byId[talent.id] = talent
            local rank = data.talentRanks[talent.id] or 0
            local button = tree.buttons.Next()
            button:SetPoint("TOPLEFT", X(talent.col), Y(talent.row))
            button.talent = talent
            button.icon:SetTexture(SpellIcon(talent.ranks[math.max(math.min(rank, #talent.ranks), 1)]))
            UI.LightIcon(button.icon, rank > 0)
            -- Talents not held are dimmed with no rank badge.
            if rank > 0 then
                button.rank:SetText(rank)
                button.rank:SetTextColor(unpack(rank == #talent.ranks and GOLD or GREEN))
                button.badge:Show()
                button.rank:Show()
            else
                button.badge:Hide()
                button.rank:Hide()
            end
            if rank > 0 and Protected(1, talent.id) then
                button.icon.frame:SetVertexColor(unpack(PROTECTED_COLOR))
            end
            if view.selected["1." .. talent.id] then
                button.mark:Show()
            else
                button.mark:Hide()
            end
        end
        for _, talent in pairs(byId) do
            if byId[talent.requires] then
                Arrow(byId[talent.requires], talent)
            end
        end
        if info and not info[2] and not tab then
            tree.note:Show()
        else
            tree.note:Hide()
        end
        tree:Show()
        return UI.TreePoints(tab)
    end
    return tree
end

-- An ability's state for the Codex: known, learnable now (level and needs met), or later.
local function AbilityState(ability)
    if data.known[ability.id] then
        return "known"
    elseif ability.level <= UnitLevel("player") and not UI.MissingNeed(ability) then
        return "learnable"
    end
    return "later"
end
local STATE_ORDER = { known = 1, learnable = 2, later = 3 }

-- The trees of a class shown as tabs: each with a talent tree or its art.
local function ClassTrees(class)
    local list = {}
    for order, info in ipairs(UI.TREES[class] or {}) do
        if data.trees[class] and data.trees[class][order] or info[2] and UI.SpecHasContent(class, order) then
            list[#list + 1] = order
        end
    end
    return list
end

-- Opens a class in the Codex: its abilities, or (talents) its trees on the given one.
function UI.ShowClass(class, mode, order)
    view.class = class
    view.codexMode = mode or view.codexMode or "abilities"
    if order then
        view.spec = order
    elseif view.codexMode == "trees" then
        view.spec = ClassTrees(class)[1] or 1
    end
    view.offsets.codex = 0
    if view.search ~= "" then
        view.search = ""
        W.search:SetText("")
    end
    CloseMenus()
    UI.Refresh()
end

-- Selecting one of yours points the Codex at where it comes from (not while searching: the matches stay).
local function PointCodex(kind, id)
    if view.search ~= "" then
        return
    end
    if kind == 0 then
        local ability = data.abilities[id]
        if ability then
            view.class, view.codexMode = ability.class, "abilities"
            view.offsets.codex = 0
        end
    else
        local talent = data.talentById[id]
        local class, order
        if talent then
            class, order = TalentTree(talent)
        end
        if class then
            view.class, view.codexMode, view.spec = class, "trees", order
        end
    end
end
W.PointCodex = PointCodex

do
    local pane = Pane(frame, CODEX_X, BODY_TOP, CODEX_W, CODEX_H, "Codex")
    pane.count:SetText("every class's abilities and trees")

    -- The twelve classes in one row: lit where something of yours comes from.
    local classes = {}
    local SIZE, GAP = 26, 4
    local left = (CODEX_W - #UI.CLASSES * SIZE - (#UI.CLASSES - 1) * GAP) / 2
    for index, class in ipairs(UI.CLASSES) do
        local button = CreateFrame("Button", nil, pane)
        button:SetWidth(SIZE)
        button:SetHeight(SIZE)
        button:SetPoint("TOPLEFT", left + (index - 1) * (SIZE + GAP), -36)
        button.portrait = button:CreateTexture(nil, "ARTWORK")
        button.portrait:SetAllPoints()
        UI.SetClassPortrait(button.portrait, class.id, 0.015)
        button.ring = button:CreateTexture(nil, "OVERLAY")
        button.ring:SetTexture(ART .. "RingSelected")
        button.ring:SetBlendMode("ADD")
        button.ring:SetWidth(SIZE + 8)
        button.ring:SetHeight(SIZE + 8)
        button.ring:SetPoint("CENTER")
        button:SetHighlightTexture(ART .. "RingHover", "ADD")
        button.class = class.id
        button:SetScript("OnClick", function(self) UI.ShowClass(self.class) end)
        button:SetScript("OnEnter", function(self)
            local mine = self.mine or 0
            Tip(self, class.name, mine > 0 and (mine .. " of your abilities and talents come from it.")
                or "Nothing of yours comes from it yet.", "ANCHOR_BOTTOM")
        end)
        button:SetScript("OnLeave", HideTip)
        classes[index] = button
    end

    local name = Text(pane, "GameFontNormalHuge", nil, GOLD)
    name:SetFont("Fonts\\MORPHEUS.TTF", 18)
    name:SetPoint("TOPLEFT", 14, -74)
    local summary = Text(pane, "GameFontHighlightSmall", nil, GREY)
    summary:SetPoint("TOPLEFT", name, "BOTTOMLEFT", 0, -3)

    local function Mode(label, mode, width)
        local button = Button(pane, width, 22, label, function()
            view.codexMode = mode
            if mode == "trees" then
                local trees = ClassTrees(view.class)
                local has = false
                for _, order in ipairs(trees) do
                    has = has or order == view.spec
                end
                if not has then
                    view.spec = trees[1] or 1
                end
            end
            view.offsets.codex = 0
            UI.Refresh()
        end)
        button.mode = mode
        return button
    end
    local treesButton = Mode("Talents", "trees", 66)
    treesButton:SetPoint("TOPRIGHT", -12, -74)
    local abilitiesButton = Mode("Abilities", "abilities", 72)
    abilitiesButton:SetPoint("RIGHT", treesButton, "LEFT", -4, 0)

    -- Abilities: the filters. Talents: the tree tabs.
    local SUB_Y = -112
    local filters = {}
    for index, filter in ipairs({ { "all", "All" }, { "known", "Known" }, { "learnable", "Learnable" },
        { "later", "Later" } }) do
        local button = Button(pane, filter[1] == "learnable" and 76 or 54, 22, filter[2], function()
            view.filter = filter[1]
            view.offsets.codex = 0
            UI.Refresh()
        end)
        button.filter = filter[1]
        if index == 1 then
            button:SetPoint("TOPLEFT", 12, SUB_Y)
        else
            button:SetPoint("LEFT", filters[index - 1], "RIGHT", 4, 0)
        end
        filters[index] = button
    end
    filters[3]:SetScript("OnEnter", function(self)
        Tip(self, "Learnable now", "Your level, and what each needs, known: you can choose it now with a Titan Tome "
            .. "of Selection, or Wildcard can roll it.")
    end)
    filters[3]:SetScript("OnLeave", HideTip)
    local treeTabs = {}
    for index = 1, 3 do
        local tab = Button(pane, 110, 22, "", function(self)
            view.spec = self.order
            UI.Refresh()
        end)
        if index == 1 then
            tab:SetPoint("TOPLEFT", 12, SUB_Y)
        else
            tab:SetPoint("LEFT", treeTabs[index - 1], "RIGHT", 4, 0)
        end
        treeTabs[index] = tab
    end
    local points = Text(pane, "GameFontHighlightSmall", nil, GREY)
    points:SetPoint("TOPRIGHT", -14, SUB_Y - 5)
    points:SetJustifyH("RIGHT")

    local LIST_TOP, STATUS_ROOM = -142, 34
    local rows = Pool(function() return MakeRow(pane, 26) end)
    local groups = Pool(function()
        local group = Text(pane, "GameFontNormalSmall", nil, SUBTEXT)
        group:SetHeight(16)
        return group
    end)
    local scroller = Scroller(pane, "codex", LIST_TOP, STATUS_ROOM)
    local emptyList = EmptyState(pane, -40)
    local tree = TreeView(pane, CODEX_W - 16, CODEX_H + LIST_TOP - STATUS_ROOM + 2)
    tree:SetPoint("TOPLEFT", 8, LIST_TOP + 2)

    -- The tome's state (choosing the starting kit), else the Escape hint.
    local status = Text(pane, "GameFontHighlightSmall", nil, GREY)
    status:SetPoint("BOTTOMLEFT", 14, 10)
    status:SetWidth(CODEX_W - 28)
    W.status = status

    local function Pill(ability)
        local state = AbilityState(ability)
        if state == "known" then
            local protected = Protected(0, ability.id)
            return protected and "Protected" or "Known", protected and PROTECTED_COLOR or GOLD
        elseif state == "learnable" then
            return UI.CanPick(ability) and "Choose" or "Learnable", GREEN
        end
        local missing = UI.MissingNeed(ability)
        return ability.level > UnitLevel("player") and ("Lv " .. ability.level) or "Needs more",
            missing and ability.level <= UnitLevel("player") and RED or GREY
    end

    -- The lines to show: group captions and rows (abilities, or the search's abilities and talents).
    local function ClassLines(class)
        local byTree = {}
        for _, ability in pairs(data.abilities) do
            if ability.class == class and (view.filter == "all" or AbilityState(ability) == view.filter) then
                local order = UI.AbilityTree(ability)
                byTree[order] = byTree[order] or {}
                tinsert(byTree[order], ability)
            end
        end
        local lines = {}
        local trees = UI.TREES[class] or {}
        for order = 1, GENERAL do
            local list = byTree[order]
            if list then
                table.sort(list, function(a, b)
                    local stateA, stateB = STATE_ORDER[AbilityState(a)], STATE_ORDER[AbilityState(b)]
                    if stateA ~= stateB then
                        return stateA < stateB
                    end
                    return UI.ByLevelThenName(a, b)
                end)
                local known = 0
                for _, ability in ipairs(list) do
                    known = known + (data.known[ability.id] and 1 or 0)
                end
                lines[#lines + 1] = { caption = (order == GENERAL and "General" or (trees[order] and trees[order][1]
                    or "Other")) .. "  |cff9a8a78" .. #list .. (known > 0 and (", " .. known .. " known") or "")
                    .. "|r" }
                for _, ability in ipairs(list) do
                    lines[#lines + 1] = { ability = ability }
                end
            end
        end
        return lines
    end

    local function SearchLines(search)
        local abilities = {}
        for id, ability in pairs(data.abilities) do
            if SpellName(id):lower():find(search, 1, true) then
                abilities[#abilities + 1] = ability
            end
        end
        table.sort(abilities, UI.ByName)
        local talents = UI.SearchTalents(search)
        local lines = {}
        if #abilities > 0 then
            lines[#lines + 1] = { caption = "Abilities  |cff9a8a78" .. #abilities .. "|r" }
            for _, ability in ipairs(abilities) do
                lines[#lines + 1] = { ability = ability, withClass = true }
            end
        end
        if #talents > 0 then
            lines[#lines + 1] = { caption = "Talents  |cff9a8a78" .. #talents .. "|r" }
            for _, talent in ipairs(talents) do
                lines[#lines + 1] = { talent = talent }
            end
        end
        return lines, #abilities, #talents
    end

    local function ShowLines(lines)
        rows.Begin()
        groups.Begin()
        local heights = {}
        for index, line in ipairs(lines) do
            heights[index] = line.caption and 22 or 27
        end
        local room = CODEX_H + LIST_TOP - STATUS_ROOM
        local offset = scroller.Update(heights, room)
        local y = LIST_TOP
        for index = offset + 1, #lines do
            local line = lines[index]
            if (LIST_TOP - y) + heights[index] > room then
                break
            end
            if line.caption then
                local group = groups.Next()
                group:SetPoint("TOPLEFT", 14, y - 5)
                group:SetText(line.caption)
            else
                local row = rows.Next()
                row:SetPoint("TOPLEFT", 8, y)
                row:SetPoint("RIGHT", -16, 0)
                if line.talent then
                    local rank = data.talentRanks[line.talent.id] or 0
                    local _, _, treeName = TalentTree(line.talent)
                    FillRow(row, line.talent, true, (rank > 0 and (rank .. "/" .. #line.talent.ranks .. "  ") or "")
                        .. (treeName or ""), rank > 0 and GOLD or GREY, true)
                else
                    local text, color = Pill(line.ability)
                    if line.withClass then
                        text = (UI.CLASS_NAMES[line.ability.class] or "") .. "  " .. text
                    end
                    FillRow(row, line.ability, false, text, color, true)
                    if AbilityState(line.ability) == "later" then
                        row:SetAlpha(0.75)
                    end
                end
            end
            y = y - heights[index]
        end
    end

    W.codex = { pane = pane, classes = classes, name = name, summary = summary, filters = filters,
        treeTabs = treeTabs, abilitiesButton = abilitiesButton, treesButton = treesButton, rows = rows,
        groups = groups, tree = tree, emptyList = emptyList, points = points }

    function W.RefreshCodex()
        local search = view.search:lower()
        local class = view.class
        local fromClass = {}
        for id in pairs(data.known) do
            local ability = data.abilities[id]
            if ability then
                fromClass[ability.class] = (fromClass[ability.class] or 0) + 1
            end
        end
        for _, talent in ipairs(UI.OwnedTalents()) do
            local owner = TalentTree(talent)
            if owner then
                fromClass[owner] = (fromClass[owner] or 0) + 1
            end
        end
        for _, button in ipairs(classes) do
            button.mine = fromClass[button.class]
            local on = search == "" and button.class == class
            if on then
                button.ring:Show()
            else
                button.ring:Hide()
            end
            button:SetAlpha((on or button.mine) and 1 or 0.55)
        end

        local searching = search ~= ""
        local trees = searching and {} or ClassTrees(class)
        local treeMode = not searching and view.codexMode == "trees"
        for _, button in ipairs(filters) do
            Select(button, view.filter == button.filter)
            if searching or treeMode then
                button:Hide()
            else
                button:Show()
            end
        end
        Select(abilitiesButton, not treeMode)
        Select(treesButton, treeMode)
        if searching then
            abilitiesButton:Hide()
            treesButton:Hide()
        else
            abilitiesButton:Show()
            treesButton:Show()
        end
        for index, tab in ipairs(treeTabs) do
            local order = trees[index]
            if treeMode and order then
                tab.order = order
                local info = UI.TREES[class][order]
                SetLabel(tab, info[1])
                Select(tab, view.spec == order)
                tab:Show()
            else
                tab:Hide()
            end
        end

        if searching then
            name:SetText("Every class")
            local lines, abilities, talents = SearchLines(search)
            summary:SetText(abilities .. (abilities == 1 and " ability, " or " abilities, ") .. talents
                .. (talents == 1 and " talent" or " talents") .. " matching \"" .. view.search .. "\"")
            points:SetText("")
            tree:Hide()
            ShowLines(lines)
            if #lines == 0 then
                emptyList.Set("", "No class has an ability or talent like \"" .. view.search .. "\".")
            else
                emptyList:Hide()
            end
        else
            name:SetText(UI.CLASS_NAMES[class] or "")
            local known, total, held = 0, 0, 0
            for id, ability in pairs(data.abilities) do
                if ability.class == class then
                    total = total + 1
                    known = known + (data.known[id] and 1 or 0)
                end
            end
            for order in ipairs(UI.TREES[class] or {}) do
                held = held + UI.TreePoints(data.trees[class] and data.trees[class][order])
            end
            summary:SetText("You know " .. known .. " of its " .. total .. " abilities  -  " .. held
                .. (held == 1 and " talent" or " talents"))
            if treeMode then
                rows.Begin()
                groups.Begin()
                scroller.Update({}, 1)
                emptyList:Hide()
                local order = view.spec
                local has = false
                for _, each in ipairs(trees) do
                    has = has or each == order
                end
                if not has then
                    order = trees[1] or 1
                    view.spec = order
                end
                local count = tree.Display(class, order)
                points:SetText(count .. (count == 1 and " talent of yours" or " talents of yours"))
            else
                tree:Hide()
                points:SetText("")
                local lines = ClassLines(class)
                ShowLines(lines)
                if not data.loaded then
                    emptyList.Set("", "Loading abilities...")
                elseif #lines == 0 then
                    emptyList.Set("", view.filter == "all" and "No abilities here yet."
                        or "Nothing here with this filter.")
                else
                    emptyList:Hide()
                end
            end
        end

        if UI.Picking() then
            status:SetText(EMBER .. "Titan Tome of Selection:|r choose " .. data.picks .. " more "
                .. (data.picks == 1 and "ability" or "abilities") .. " here (Learnable). Your abilities lock at "
                .. "level " .. data.lockLevel .. ".")
        elseif not data.locked then
            status:SetText("Until level " .. data.lockLevel .. " your abilities can be unlearned for free (the X on "
                .. "each), rerolled with the Tome of Randomization or chosen with the Tome of Selection.")
        elseif data.role == 0 then
            status:SetText(EMBER .. "Choose your role|r with the Role chip at the top.")
        else
            status:SetText("Click yours to select them. Escape closes menus first, then the window.")
        end
    end
end

-- The selection bar: what is selected, and Reroll, Targeted, Protect and Clear for it ---------------------------

do
    local bar = CreateFrame("Frame", "EmberforgeClasslessSelection", frame)
    bar:SetWidth(BUILD_W)
    bar:SetHeight(42)
    bar:SetPoint("BOTTOMLEFT", BUILD_X, 18)
    bar:SetFrameLevel(frame:GetFrameLevel() + 20)
    bar:EnableMouse(true)
    Box(bar, UI.WINDOW_FILL, TAB_ON_EDGE)
    bar.text = Text(bar, "GameFontHighlight")
    bar.text:SetPoint("LEFT", 14, 0)
    local clear = Button(bar, 66, 28, "Clear", function()
        wipe(view.selected)
        UI.Refresh()
    end)
    clear:SetPoint("RIGHT", -8, 0)
    clear:SetScript("OnEnter", function(self) Tip(self, "Clear", "Or press Escape.") end)
    clear:SetScript("OnLeave", HideTip)
    local protect = Button(bar, 100, 28, "Protect", function()
        ProtectSelected()
    end)
    protect:SetPoint("RIGHT", clear, "LEFT", -6, 0)
    protect:SetScript("OnEnter", function(self)
        Tip(self, SelectedProtected() and "Unprotect" or "Protect", SelectedProtected()
            and "Rerolls can replace them again." or "Rerolls skip them (one at a time, several at once and "
            .. "targeted).")
    end)
    protect:SetScript("OnLeave", HideTip)
    local targeted = Button(bar, 98, 28, "Targeted...", function(self)
        if self.disabled then
            return
        end
        local key = next(view.selected)
        if key then
            local kind, id = key:match("^(%d)%.(%d+)$")
            UI.OpenTargeted(tonumber(id), tonumber(kind))
        end
    end)
    targeted:SetPoint("RIGHT", protect, "LEFT", -6, 0)
    targeted:SetScript("OnEnter", function(self)
        Tip(self, "Targeted reroll", "Select one ability or talent: it is rerolled again and again, "
            .. TRY_COST .. " a try, until the one you search for comes or the Eyes you allow are spent.")
    end)
    targeted:SetScript("OnLeave", HideTip)
    local reroll = Button(bar, 170, 28, "", function(self)
        if not self.disabled then
            RerollSelected()
        end
    end, "hot")
    reroll:SetPoint("RIGHT", targeted, "LEFT", -6, 0)
    reroll:SetScript("OnEnter", function(self)
        if not RerollsOpen() then
            Tip(self, "Reroll", "Rerolls open once your abilities lock at level " .. data.lockLevel .. ".")
        elseif SpecProtected() then
            Tip(self, "Reroll", "Your specialization is protected: unprotect it first (the shield at the end of "
                .. "the specialization tabs).")
        else
            Tip(self, "Reroll", "Each is replaced at random, an Eye of Unlearning each, with one confirmation. "
                .. "Protected ones are skipped.")
        end
    end)
    reroll:SetScript("OnLeave", HideTip)
    bar:Hide()
    Layer(bar)
    -- Escape (or the window closing) clears the selection.
    bar:HookScript("OnHide", function()
        if next(view.selected) then
            wipe(view.selected)
            UI.Refresh()
        end
    end)
    W.bar = { frame = bar, reroll = reroll, targeted = targeted, protect = protect, clear = clear }

    function W.RefreshBar()
        local abilities, talents = 0, 0
        for key in pairs(view.selected) do
            if key:sub(1, 1) == "0" then
                abilities = abilities + 1
            else
                talents = talents + 1
            end
        end
        if abilities + talents == 0 then
            bar:Hide()
            return
        end
        local count = SelectedCount()
        local rerollable = RerollableCount()
        local parts = {}
        if abilities > 0 then
            parts[#parts + 1] = abilities .. (abilities == 1 and " ability" or " abilities")
        end
        if talents > 0 then
            parts[#parts + 1] = talents .. (talents == 1 and " talent" or " talents")
        end
        bar.text:SetText(count .. " selected  |cff9a8a78" .. table.concat(parts, ", ") .. "|r")
        SetLabel(reroll, rerollable > 0 and ("Reroll  -  " .. EyesText(rerollable)) or "Reroll")
        Enable(reroll, rerollable > 0)
        Enable(targeted, abilities + talents == 1 and rerollable == 1)
        SetLabel(protect, SelectedProtected() and "Unprotect" or "Protect")
        bar:Show()
    end
end

-- Targeted reroll: pick one of yours, search for the ability you want, set how many Eyes it may spend ------------

do
    local DIALOG_WIDTH, DIALOG_HEIGHT, COLUMN = 660, 500, 308
    local dialog = CreateFrame("Frame", "EmberforgeClasslessTargeted", UIParent)
    dialog:SetWidth(DIALOG_WIDTH)
    dialog:SetHeight(DIALOG_HEIGHT)
    dialog:SetPoint("CENTER")
    dialog:SetFrameStrata("DIALOG")
    dialog:SetToplevel(true)
    dialog:EnableMouse(true)
    dialog:SetMovable(true)
    dialog:SetClampedToScreen(true)
    dialog:RegisterForDrag("LeftButton")
    dialog:SetScript("OnDragStart", dialog.StartMoving)
    dialog:SetScript("OnDragStop", dialog.StopMovingOrSizing)
    Box(dialog, UI.WINDOW_FILL, UI.WINDOW_EDGE)
    dialog:Hide()
    Layer(dialog)
    frame:HookScript("OnHide", function() dialog:Hide() end)
    local state = { slot = nil, target = nil, max = 10, kind = 0 }      -- kind 0 abilities, 1 talents
    W.targeted = dialog
    W.targetedState = state
    dialog.state = state

    local title = Text(dialog, "GameFontNormalHuge", nil, GOLD)
    title:SetFont("Fonts\\MORPHEUS.TTF", 20)
    title:SetPoint("TOP", 0, -14)
    title:SetJustifyH("CENTER")
    title:SetText("Targeted Reroll")
    local intro = Text(dialog, "GameFontHighlightSmall", nil, GREY)
    intro:SetPoint("TOP", 0, -42)
    intro:SetWidth(DIALOG_WIDTH - 40)
    intro:SetJustifyH("CENTER")
    local function IntroText()
        local what = state.kind == 1 and "talent" or "ability"
        return "One of your " .. (state.kind == 1 and "talents" or "abilities") .. " is rerolled again and again, an "
            .. "Eye of Unlearning each time, until the " .. what .. " you chose comes or the Eyes you allow are spent. "
            .. "Only the last roll is shown."
    end
    intro:SetText(IntroText())

    local function Column(x, caption)
        local pane = CreateFrame("Frame", nil, dialog)
        pane:SetWidth(COLUMN)
        pane:SetHeight(300)
        pane:SetPoint("TOPLEFT", x, -82)
        Box(pane, PANEL_FILL, PANEL_EDGE)
        pane.caption = Text(pane, "GameFontNormal", nil, GOLD)
        pane.caption:SetPoint("TOPLEFT", 12, -10)
        pane.caption:SetText(caption)
        pane.choice = Text(pane, "GameFontHighlightSmall", nil, SUBTEXT)
        pane.choice:SetPoint("TOPRIGHT", -12, -11)
        pane.choice:SetJustifyH("RIGHT")
        return pane
    end
    local slots = Column(16, "1. Replace")
    local targets = Column(DIALOG_WIDTH - 16 - COLUMN, "2. Until this comes")

    local function Row(parent)
        local row = CreateFrame("Button", nil, parent)
        row:SetHeight(28)
        Box(row, CELL_FILL, CELL_EDGE, true)
        UI.RowHover(row)
        row.icon = row:CreateTexture(nil, "ARTWORK")
        row.icon:SetWidth(22)
        row.icon:SetHeight(22)
        row.icon:SetPoint("LEFT", 4, 0)
        row.icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
        row.name = Text(row, "GameFontHighlightSmall")
        row.name:SetPoint("LEFT", 32, 0)
        row.name:SetPoint("RIGHT", -56, 0)
        row.right = Text(row, "GameFontHighlightSmall", nil, SUBTEXT)
        row.right:SetPoint("RIGHT", -8, 0)
        row.right:SetJustifyH("RIGHT")
        row:SetScript("OnEnter", function(self)
            if self.ability then
                AbilityTooltip(self, self.ability)
            elseif self.spell then
                GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
                GameTooltip:SetHyperlink("spell:" .. self.spell)
                GameTooltip:Show()
            end
        end)
        row:SetScript("OnLeave", HideTip)
        return row
    end
    local slotRows = Pool(function() return Row(slots) end)
    local targetRows = Pool(function() return Row(targets) end)
    local slotScroll = Scroller(slots, "targetSlots", -36, 10)
    local targetScroll = Scroller(targets, "targetList", -64, 10)
    local slotEmpty = EmptyState(slots, -20)
    local targetEmpty = EmptyState(targets, -20)

    local searchBox = CreateFrame("Frame", nil, targets)
    searchBox:SetHeight(24)
    searchBox:SetPoint("TOPLEFT", 10, -32)
    searchBox:SetPoint("TOPRIGHT", -10, -32)
    Box(searchBox, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    local find = CreateFrame("EditBox", "EmberforgeClasslessTargetSearch", searchBox)
    find:SetPoint("TOPLEFT", 8, 0)
    find:SetPoint("BOTTOMRIGHT", -8, 0)
    find:SetFontObject(GameFontHighlightSmall)
    find:SetAutoFocus(false)
    local findHint = Text(find, "GameFontDisableSmall")
    findHint:SetPoint("LEFT")
    findHint:SetText("Search the abilities a reroll can give")
    find:SetScript("OnEscapePressed", find.ClearFocus)
    find:SetScript("OnEnterPressed", find.ClearFocus)

    -- Bottom: how many Eyes it may spend, the chances, Start.
    local maxLabel = Text(dialog, "GameFontHighlight")
    maxLabel:SetPoint("TOPLEFT", 20, -400)
    maxLabel:SetText("Spend at most")
    local maxBox = CreateFrame("Frame", nil, dialog)
    maxBox:SetWidth(54)
    maxBox:SetHeight(24)
    maxBox:SetPoint("LEFT", maxLabel, "RIGHT", 8, 0)
    Box(maxBox, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    local maxEdit = CreateFrame("EditBox", "EmberforgeClasslessTargetMax", maxBox)
    maxEdit:SetPoint("TOPLEFT", 6, 0)
    maxEdit:SetPoint("BOTTOMRIGHT", -6, 0)
    maxEdit:SetFontObject(GameFontHighlight)
    maxEdit:SetAutoFocus(false)
    maxEdit:SetNumeric(true)
    maxEdit:SetMaxLetters(4)
    maxEdit:SetJustifyH("CENTER")
    maxEdit:SetScript("OnEscapePressed", maxEdit.ClearFocus)
    maxEdit:SetScript("OnEnterPressed", maxEdit.ClearFocus)
    local eyesLabel = Text(dialog, "GameFontHighlight")
    eyesLabel:SetPoint("LEFT", maxBox, "RIGHT", 8, 0)
    local chance = Text(dialog, "GameFontHighlightSmall", nil, SUBTEXT)
    chance:SetPoint("TOPLEFT", 20, -432)
    chance:SetWidth(DIALOG_WIDTH - 40)

    local start = Button(dialog, 220, 30, "Start", function(self)
        if self.disabled or not state.slot or not state.target then
            return
        end
        local max = math.max(1, math.min(state.max, MAX_TARGETED, Eyes()))
        StaticPopup_Show("EMBERFORGE_CLASSLESS_TARGETED", EntryName(state.kind, state.slot), SpellName(state.target),
            { slot = state.slot, target = state.target, max = max, kind = state.kind })
    end, "hot")
    start:SetPoint("BOTTOMRIGHT", -16, 14)
    local close = Button(dialog, 100, 30, CLOSE or "Close", function() dialog:Hide() end)
    close:SetPoint("RIGHT", start, "LEFT", -8, 0)

    -- What a reroll can give now: the next roll's odds (ODDS for abilities, TODDS for talents; Odds.lua reads
    -- them). A talent's by its first rank.
    local function Candidates()
        local odds = EmberforgeClasslessOdds
        return odds and (state.kind == 1 and odds.talents or odds.abilities)
    end

    -- Talents held, by first rank (the talent odds name them so).
    local function HeldTalent(firstRank)
        for _, talent in pairs(data.talentById) do
            if talent.ranks[1] == firstRank then
                return (data.talentRanks[talent.id] or 0) > 0
            end
        end
    end

    local function Known(id)
        if state.kind == 1 then
            return HeldTalent(id)
        end
        return data.known[id]
    end

    -- Everything a targeted reroll can aim at: what the next roll can give, at its odds, then every other one not
    -- known (a talent of any tree, an ability the level allows) at HUNT_OUTSIDE_SHARE of an average entry's chance
    -- (src/wildcard.h; the server forces it in at that chance each try, the pity on top). nil: odds not read yet.
    local OUTSIDE_SHARE = 0.5
    local function Targets()
        local candidates = Candidates()
        if not candidates then
            return nil
        end
        local list, seen, possible = {}, {}, 0
        for _, entry in ipairs(candidates) do
            if entry.chance > 0 then
                possible = possible + 1
                seen[entry.id] = true
                if not data.capstones[entry.id] and not Known(entry.id) then
                    list[#list + 1] = entry
                end
            end
        end
        local outside, others = OUTSIDE_SHARE / math.max(1, possible), {}
        if state.kind == 1 then
            for id, talent in pairs(data.talentById) do
                local first = talent.ranks[1]
                if first and not seen[first] and not data.talentAbilities[id] and not Known(first) then
                    seen[first] = true
                    others[#others + 1] = { id = first, chance = outside, outside = true }
                end
            end
        else
            local level = UnitLevel("player")
            for id, ability in pairs(data.abilities) do
                if not seen[id] and not data.capstones[id] and not Known(id) and (ability.level or 0) <= level then
                    others[#others + 1] = { id = id, chance = outside, outside = true }
                end
            end
        end
        table.sort(others, function(a, b) return (SpellName(a.id) or "") < (SpellName(b.id) or "") end)
        for _, entry in ipairs(others) do
            list[#list + 1] = entry
        end
        return list
    end

    local function ChanceOf(id)
        for _, entry in ipairs(Targets() or {}) do
            if entry.id == id then
                return entry.chance, entry.outside
            end
        end
    end

    local function FillLists()
        local slotList = {}
        if state.kind == 1 then
            for _, talent in ipairs(UI.OwnedTalents()) do
                if not Protected(1, talent.id) then
                    slotList[#slotList + 1] = { id = talent.id, spell = talent.ranks[1], talent = true }
                end
            end
        else
            for _, ability in ipairs(UI.KnownAbilities()) do
                if not Protected(0, ability.id) and not data.capstones[ability.id] then
                    slotList[#slotList + 1] = ability
                end
            end
        end
        slotRows.Begin()
        local heights = {}
        for index = 1, #slotList do
            heights[index] = 31
        end
        local offset = slotScroll.Update(heights, 300 - 46)
        local y = -36
        for index = offset + 1, math.min(#slotList, offset + 8) do
            local ability = slotList[index]
            local row = slotRows.Next()
            row:SetPoint("TOPLEFT", 10, y)
            row:SetPoint("RIGHT", -16, 0)
            row.ability = not ability.talent and ability or nil
            row.spell = ability.spell
            row.icon:SetTexture(SpellIcon(ability.spell or ability.id))
            row.name:SetText(SpellName(ability.spell or ability.id))
            row.right:SetText(ability.talent and "Talent" or UI.CLASS_NAMES[ability.class] or "")
            BoxColor(row, state.slot == ability.id and TAB_ON_FILL or CELL_FILL,
                state.slot == ability.id and TAB_ON_EDGE or CELL_EDGE)
            row:SetScript("OnClick", function()
                state.slot = ability.id
                dialog.Refresh()
            end)
            y = y - 31
        end
        if #slotList == 0 then
            slotEmpty.Set("", "Nothing to reroll.", state.kind == 1 and "Your talents are all protected."
                or "Your abilities are all protected or capstones.")
        else
            slotEmpty:Hide()
        end
        slots.choice:SetText(state.slot and EntryName(state.kind, state.slot) or "")

        local list, search = {}, (find:GetText() or ""):lower()
        local candidates = Targets()
        for _, entry in ipairs(candidates or {}) do
            if search == "" or (SpellName(entry.id) or ""):lower():find(search, 1, true) then
                list[#list + 1] = entry
            end
        end
        if search ~= "" then
            findHint:Hide()
        else
            findHint:Show()
        end
        targetRows.Begin()
        heights = {}
        for index = 1, #list do
            heights[index] = 31
        end
        offset = targetScroll.Update(heights, 300 - 74)
        y = -64
        for index = offset + 1, math.min(#list, offset + 7) do
            local entry = list[index]
            local row = targetRows.Next()
            row:SetPoint("TOPLEFT", 10, y)
            row:SetPoint("RIGHT", -16, 0)
            row.ability = state.kind == 0 and data.abilities[entry.id] or nil
            row.spell = state.kind == 1 and entry.id or nil
            row.icon:SetTexture(SpellIcon(entry.id))
            row.name:SetText(SpellName(entry.id))
            -- One the next roll can't give (what it needs is missing): its lower targeted chance, greyed.
            row.right:SetText(string.format(entry.outside and "|cff9a8a78%.2f%%|r" or "%.1f%%", entry.chance * 100))
            BoxColor(row, state.target == entry.id and TAB_ON_FILL or CELL_FILL,
                state.target == entry.id and TAB_ON_EDGE or CELL_EDGE)
            row:SetScript("OnClick", function()
                state.target = entry.id
                dialog.Refresh()
            end)
            y = y - 31
        end
        if not candidates then
            targetEmpty.Set("", "Reading your roll odds...")
        elseif #list == 0 then
            targetEmpty.Set("", search ~= "" and ("No " .. (state.kind == 1 and "talent" or "ability")
                .. " matches.") or "A reroll can't give you anything right now.", search ~= "" and "Only one "
                .. "you don't know yet, for your level." or nil)
        else
            targetEmpty:Hide()
        end
        targets.choice:SetText(state.target and SpellName(state.target) or "")
    end

    local function RefreshBottom()
        local eyes = Eyes()
        local max = math.max(1, math.min(state.max, MAX_TARGETED))
        eyesLabel:SetText((max == 1 and "Eye" or "Eyes") .. "  |cff9a8a78(you have " .. eyes .. "; "
            .. TARGETED_COST .. " a try)|r")
        local p, outside
        if state.target then
            p, outside = ChanceOf(state.target)
        end
        local spend = math.floor(math.min(max, eyes) / TARGETED_COST)        -- tries
        if not state.slot or not state.target then
            chance:SetText("Pick one of yours on the left and the " .. (state.kind == 1 and "talent" or "ability")
                .. " you want on the right.")
        elseif not p then
            chance:SetText("")
        else
            -- Each try: its own odds, or forced in with chance (spent / guarantee) squared (src/specs.cpp).
            local tables = EmberforgeClasslessOdds
            local hunt = tables and tables.hunt or { guarantee = 300 }
            local guarantee = hunt.guarantee or 300
            local spent = tables and tables.HuntSpent(state.kind == 1, state.target) or 0
            local miss = 1
            for try = 1, spend do
                local share = math.min(1, (spent + try) / guarantee)
                miss = miss * (1 - p) * (1 - share * share)
            end
            local sure = math.max(1, guarantee - spent)
            chance:SetText(string.format((outside and "Your abilities don't call for it, so it comes less often: "
                or "") .. "About %.2f%% a try, rising with each try on it: it is sure to come "
                .. "within %d more %s (%d Eyes). Within %d %s: about %.0f%%.", p * 100, sure,
                sure == 1 and "try" or "tries", sure * TARGETED_COST, spend, spend == 1 and "try" or "tries",
                (1 - miss) * 100))
        end
        local ready = state.slot and state.target and spend > 0
        SetLabel(start, "Start  (up to " .. spend .. " " .. (spend == 1 and "try" or "tries") .. ", "
            .. spend * TARGETED_COST .. " Eyes)")
        Enable(start, ready and true or false)
    end

    function dialog.Refresh()
        if not dialog:IsShown() then
            return
        end
        local held
        if state.kind == 1 then
            held = (data.talentRanks[state.slot or 0] or 0) > 0
        else
            held = data.known[state.slot or 0]
        end
        if state.slot and (not held or Protected(state.kind, state.slot)) then
            state.slot = nil
        end
        if state.target and Known(state.target) then
            state.target = nil
        end
        FillLists()
        RefreshBottom()
    end

    dialog.slotRows, dialog.targetRows, dialog.find, dialog.maxEdit, dialog.start, dialog.chance = slotRows,
        targetRows, find, maxEdit, start, chance
    dialog.targetEmpty = targetEmpty

    find:SetScript("OnTextChanged", function()
        view.offsets.targetList = 0
        dialog.Refresh()
    end)
    maxEdit:SetScript("OnTextChanged", function(self)
        state.max = tonumber(self:GetText()) or 1
        RefreshBottom()
    end)

    -- slot: an ability of yours to reroll (first rank) or a talent (talent id; kind 1), or nil to choose in the
    -- dialog.
    function UI.OpenTargeted(slot, kind)
        if not RerollsOpen() then
            Notice("Rerolls open once your abilities lock at level " .. data.lockLevel .. ".")
            return
        elseif SpecProtected() then
            Notice("Your specialization is protected: unprotect it first (the shield at the end of the specialization "
            .. "tabs).")
            return
        elseif Eyes() < 1 then
            NoEyes()
            return
        end
        state.kind = kind == 1 and 1 or 0
        state.slot = slot
        state.target = nil
        intro:SetText(IntroText())
        findHint:SetText(state.kind == 1 and "Search the talents a reroll can give"
            or "Search the abilities a reroll can give")
        view.offsets.targetSlots, view.offsets.targetList = 0, 0
        find:SetText("")
        maxEdit:SetText(tostring(math.min(10 * TARGETED_COST, Eyes())))
        state.max = math.min(10 * TARGETED_COST, Eyes())
        dialog:Show()
        UI.Send(state.kind == 1 and "TODDS" or "ODDS")
        dialog.Refresh()
    end

    function UI.TargetedSent()
        dialog:Hide()
        UI.SelectionSent()
    end

    -- The odds came (Odds.lua).
    function UI.OnAbilityOdds()
        dialog.Refresh()
    end
    UI.OnTalentOdds = UI.OnAbilityOdds
end

-- Refresh and showing ------------------------------------------------------------------------------------------------

function UI.Refresh()
    if not frame:IsShown() then
        if W.targeted:IsShown() then
            W.targeted.Refresh()
        end
        return
    end
    if view.class == nil then
        view.class = UI.CLASSES[1].id
        view.codexMode = "abilities"
    end
    PruneSelection()
    W.RefreshHeader()
    W.RefreshStrip()
    W.RefreshBuild()
    W.RefreshCodex()
    W.RefreshBar()
    for _, menu in ipairs(menus) do
        if menu:IsShown() and menu.Build then
            menu.Build()
        end
    end
    W.targeted.Refresh()
end

frame:HookScript("OnShow", function(self)
    UI.ApplyTheme()
    self:SetScale(FitScale(EmberforgeClasslessDB and EmberforgeClasslessDB.scale))
    UI.SpecUI.Send("LIST")
    if not data.loaded and not data.loading then
        data.loading = true
        UI.Send("LIST")
    end
    UpdateEscape()
    UI.Refresh()
    PlaySound("igCharacterInfoOpen")
end)
frame:HookScript("OnHide", function()
    PlaySound("igCharacterInfoClose")
end)

-- The specialization icon picker (the main file's) is a layer too.
if EmberforgeClasslessSpecIcon then
    Layer(EmberforgeClasslessSpecIcon)
end
