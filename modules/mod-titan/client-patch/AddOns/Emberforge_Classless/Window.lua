-- Emberforge Classless: the window's contents. The header carries the Hero's role, active specialization, Eyes of
-- Unlearning and talents as chips, one search for everything, and the options (the gear). A rail on the left opens
-- the pages: My Build (your abilities by class or A-Z, your talents, your active specialization), Specializations
-- (one card each) and the Codex (one class: its abilities by tree with Known / Learnable / Later, and its talent
-- tree, or all of its trees side by side).
--
-- Every ability and talent of yours has two buttons on its card: the die rerolls it (an Eye of Unlearning; before
-- your kit locks it unlearns it, free) and the shield protects it from rerolls. Select (My Build) picks several to
-- reroll at once; Targeted (My Build, or a reroll's third button) rerolls one ability again and again, an Eye each
-- time, until the ability you searched for comes or the Eyes you allowed are spent (src/specs.cpp MREROLL, TREROLL).
--
-- Escape closes the top layer only: a menu or dialog first, then the window. The window moves (drag its header),
-- scales (the grip, bottom right) and keeps both per character. With ElvUI loaded it takes ElvUI's flat look unless
-- "ElvUI look" is turned off under the gear.
local UI = EmberforgeClasslessUI
local frame, data, view = UI.frame, UI.data, UI.view
local WIDTH, HEIGHT = UI.WIDTH, UI.HEIGHT
local Box, BoxColor, ART, GOLD, SUBTEXT = UI.Box, UI.BoxColor, UI.ART, UI.GOLD, UI.SUBTEXT
local CELL_FILL, CELL_EDGE, PANEL_FILL, PANEL_EDGE = UI.CELL_FILL, UI.CELL_EDGE, UI.PANEL_FILL, UI.PANEL_EDGE
local TAB_ON_FILL, TAB_ON_EDGE, KNOWN_EDGE = UI.TAB_ON_FILL, UI.TAB_ON_EDGE, UI.KNOWN_EDGE
local SpellName, SpellIcon = UI.SpellName, UI.SpellIcon
local GENERAL, EMBER = UI.GENERAL, UI.EMBER

local HEADER_TOP, BODY_TOP, RAIL_X, RAIL_WIDTH, MAIN_X = -14, -62, 16, 196, 224
local MAIN_WIDTH, BODY_HEIGHT = WIDTH - MAIN_X - 16, HEIGHT - 62 - 16
-- The line icons (build_classless_icons.py): white, tinted here.
local DIE_ICON, SHIELD_ICON, GEAR_ICON = ART .. "Reroll", ART .. "Shield", ART .. "Gear"
local UNLEARN_ICON, EYE_ICON = "Interface\\Buttons\\UI-GroupLoot-Pass-Up", "Interface\\Icons\\Spell_Shadow_EvilEye"
local PROTECTED_COLOR = { 0.61, 0.78, 1, 1 }
local GREEN, GREY, RED = { 0.55, 0.95, 0.45 }, { 0.62, 0.58, 0.52 }, { 1, 0.35, 0.3 }
local MAX_PER_MESSAGE = 25                  -- ids in one MREROLL (an addon message holds 255 characters)
local MAX_TARGETED = 100                    -- src/specs.cpp MAX_TARGETED_EYES

local W = {}                                -- the window's parts, shared between the blocks below
UI.W = W
view.selected = {}                          -- "<kind>.<id>" -> true: picked for a multi-reroll
view.selecting = false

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
        Notice("Your specialization is protected: unprotect it first (Specializations).")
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

-- Selecting for a multi-reroll.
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

local function ToggleSelected(kind, id)
    local key = kind .. "." .. id
    if view.selected[key] then
        view.selected[key] = nil
    elseif Selectable(kind, id) then
        view.selected[key] = true
    end
    UI.Refresh()
end

local function SetSelecting(on)
    view.selecting = on and true or false
    wipe(view.selected)
    UI.Refresh()
end

function UI.SelectionSent()
    SetSelecting(false)
end

-- The selection's MREROLL messages (abilities, then talents; at most MAX_PER_MESSAGE ids each) and their names.
local function SelectionBatch()
    local byKind, names = { [0] = {}, [1] = {} }, {}
    for key in pairs(view.selected) do
        local kind, id = key:match("^(%d)%.(%d+)$")
        kind, id = tonumber(kind), tonumber(id)
        if kind and id then
            tinsert(byKind[kind], id)
            names[#names + 1] = EntryName(kind, id)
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
    local count = SelectedCount()
    if count == 0 then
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

-- Cards: an ability or talent with its icon, name and a line under it; yours carry the die and the shield ----------

local function ActionButton(card, texture, size)
    local button = CreateFrame("Button", nil, card)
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
        card:GetScript("OnLeave")(card)
    end)
    return button
end

local function CardEnter(card)
    card.die:SetAlpha(1)
    card.shield:SetAlpha(1)
    if card.ability then
        AbilityTooltip(card, card.ability)
    elseif card.talent then
        TalentTooltip(card, card.talent)
    end
end

local function CardLeave(card)
    card.die:SetAlpha(0.4)
    card.shield:SetAlpha(card.protected and 1 or 0.4)
    HideTip()
end

local function CardClick(card)
    if IsModifiedClick("CHATLINK") then
        if card.talent then
            UI.InsertLink(UI.TalentChatLink(card.talent))
        elseif card.ability then
            UI.InsertLink(UI.SpellChatLink(card.ability.id))
        end
        return
    end
    if card.kind and view.selecting then
        ToggleSelected(card.kind, card.id)
    elseif card.ability and not data.known[card.ability.id] and UI.CanPick(card.ability) then
        StaticPopup_Show("EMBERFORGE_CLASSLESS_PICK", SpellName(card.ability.id), nil, card.ability.id)
    end
end

local function CardDrag(card)
    if card.talent then
        if (data.talentRanks[card.talent.id] or 0) > 0 then
            UI.DragSpell(card.talent.ranks[1])
        end
    elseif card.ability then
        UI.DragSpell(card.ability.id)
    end
end

local function MakeCard(parent)
    local card = CreateFrame("Button", nil, parent)
    card:SetHeight(42)
    Box(card, CELL_FILL, CELL_EDGE, true)
    UI.RowHover(card)
    card.icon = UI.FramedIcon(card, 30)
    card.icon:SetPoint("LEFT", 7, 0)
    card.name = Text(card, "GameFontHighlight")
    card.name:SetPoint("TOPLEFT", card.icon, "TOPRIGHT", 9, -1)
    card.name:SetPoint("RIGHT", -52, 0)
    card.name:SetHeight(14)
    card.sub = Text(card, "GameFontHighlightSmall", nil, SUBTEXT)
    card.sub:SetPoint("BOTTOMLEFT", card.icon, "BOTTOMRIGHT", 9, 0)
    card.sub:SetPoint("RIGHT", -52, 0)
    card.sub:SetHeight(12)
    -- A pill at the right end (the Codex: Known / Learnable / Lv N).
    card.pill = CreateFrame("Frame", nil, card)
    card.pill:SetHeight(18)
    card.pill:SetPoint("RIGHT", -10, 0)
    Box(card.pill, CELL_FILL, CELL_EDGE, true)
    card.pill.text = Text(card.pill, "GameFontHighlightSmall")
    card.pill.text:SetPoint("CENTER")
    card.pill.text:SetJustifyH("CENTER")
    card.pill:Hide()
    -- The shield badge on a protected one's icon.
    -- (A frame of its own over the icon: a dark shield behind a gold one, so it reads over any icon.)
    card.badge = CreateFrame("Frame", nil, card)
    card.badge:SetWidth(16)
    card.badge:SetHeight(16)
    card.badge:SetPoint("BOTTOMRIGHT", card.icon, "BOTTOMRIGHT", 5, -5)
    card.badge:SetFrameLevel(card:GetFrameLevel() + 3)
    local shade = card.badge:CreateTexture(nil, "BACKGROUND")
    shade:SetTexture(SHIELD_ICON)
    shade:SetVertexColor(0, 0, 0, 0.9)
    shade:SetPoint("TOPLEFT", -2, 1)
    shade:SetPoint("BOTTOMRIGHT", 2, -3)
    local shield = card.badge:CreateTexture(nil, "ARTWORK")
    shield:SetTexture(SHIELD_ICON)
    shield:SetVertexColor(unpack(GOLD))
    shield:SetAllPoints()
    card.badge:Hide()
    -- Your own: the die and the shield, dim until the card is hovered.
    card.shield = ActionButton(card, SHIELD_ICON, 18)
    card.shield:SetPoint("RIGHT", -7, 0)
    card.shield:SetScript("OnClick", function()
        ToggleProtect(card.kind, card.id)
    end)
    card.shield:SetScript("OnEnter", function(self)
        CardEnter(card)
        if card.protected then
            Tip(self, "Unprotect", "Rerolls can replace it again.")
        else
            Tip(self, "Protect", "Rerolls skip it (one at a time, several at once and targeted).")
        end
    end)
    card.die = ActionButton(card, DIE_ICON, 18)
    card.die:SetPoint("RIGHT", card.shield, "LEFT", -5, 0)
    card.die:SetScript("OnClick", function()
        AskReroll(card.kind, card.id)
    end)
    card.die:SetScript("OnEnter", function(self)
        CardEnter(card)
        if card.kind == 0 and not RerollsOpen() then
            Tip(self, "Unlearn", "Free until level " .. data.lockLevel .. ": your Tome of Selection pick comes back.")
        else
            Tip(self, "Reroll", "Replace it with a random " .. (card.kind == 1 and "talent" or "ability")
                .. " for an Eye of Unlearning (you have " .. Eyes() .. ")."
                .. (card.kind == 0 and " Or a targeted reroll, until the one you want comes." or ""))
        end
    end)
    -- Select mode: a check box over the icon.
    card.check = card:CreateTexture(nil, "OVERLAY")
    card.check:SetTexture("Interface\\Buttons\\UI-CheckBox-Check")
    card.check:SetWidth(26)
    card.check:SetHeight(26)
    card.check:SetPoint("CENTER", card.icon, "CENTER")
    card.check:Hide()
    card.checkBack = card:CreateTexture(nil, "OVERLAY")
    card.checkBack:SetTexture(0, 0, 0, 0.55)
    card.checkBack:SetAllPoints(card.icon)
    card.checkBack:Hide()
    card:SetScript("OnEnter", CardEnter)
    card:SetScript("OnLeave", CardLeave)
    card:SetScript("OnClick", CardClick)
    card:RegisterForDrag("LeftButton")
    card:SetScript("OnDragStart", CardDrag)
    return card
end

-- Fills a card. kind/id: one of yours (0 an ability by first rank, 1 a talent), with the die and the shield.
local function FillCard(card, entry, isTalent, sub, subColor)
    card.ability, card.talent = nil, nil
    local id, icon, name
    if isTalent then
        card.talent = entry
        id, icon, name = entry.id, SpellIcon(entry.ranks[1]), TalentName(entry)
    else
        card.ability = entry
        id, icon, name = entry.id, SpellIcon(entry.id), SpellName(entry.id)
    end
    card.icon:SetTexture(icon)
    card.name:SetText(name)
    card.sub:SetText(sub or "")
    card.sub:SetTextColor(unpack(subColor or SUBTEXT))
    card.pill:Hide()
    local own = isTalent and (data.talentRanks[id] or 0) > 0 or (not isTalent and data.known[id])
    card.kind, card.id = nil, nil
    card.protected = false
    if own then
        card.kind, card.id = isTalent and 1 or 0, id
        card.protected = Protected(card.kind, id)
    end
    UI.LightIcon(card.icon, own and true or false)
    BoxColor(card, CELL_FILL, own and KNOWN_EDGE or CELL_EDGE)
    if card.protected then
        card.badge:Show()
    else
        card.badge:Hide()
    end
    local actions = own and not view.selecting
    for _, button in ipairs({ card.die, card.shield }) do
        if actions then
            button:Show()
        else
            button:Hide()
        end
    end
    if actions then
        local icon = card.kind == 0 and not RerollsOpen() and UNLEARN_ICON or DIE_ICON
        card.die.icon:SetTexture(icon)
        card.die.glow:SetTexture(icon)
        if icon == DIE_ICON then
            card.die.icon:SetVertexColor(unpack(GOLD))
        else
            card.die.icon:SetVertexColor(1, 1, 1)
        end
        card.die:SetAlpha(0.4)
        card.shield:SetAlpha(card.protected and 1 or 0.4)
        card.shield.icon:SetDesaturated(not card.protected)
    end
    local selecting = own and view.selecting
    if selecting then
        card.checkBack:Show()
        if view.selected[card.kind .. "." .. id] then
            card.check:Show()
            BoxColor(card, TAB_ON_FILL, TAB_ON_EDGE)
        else
            card.check:Hide()
        end
        card:SetAlpha(Selectable(card.kind, id) and 1 or 0.45)
    else
        card.check:Hide()
        card.checkBack:Hide()
        card:SetAlpha(1)
    end
end

local function SetPill(card, text, color)
    card.pill.text:SetText(text)
    card.pill.text:SetTextColor(unpack(color))
    card.pill:SetWidth(math.max(44, (card.pill.text:GetStringWidth() or 40) + 16))
    BoxColor(card.pill, CELL_FILL, { color[1], color[2], color[3], 0.8 })
    card.pill:Show()
end
W.MakeCard, W.FillCard, W.SetPill = MakeCard, FillCard, SetPill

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

-- The header: chips (role, specialization, Eyes, talents), the search and the gear -----------------------------------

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
    local specMenu = Menu("EmberforgeClasslessSpecMenu", 260)
    local gearMenu = Menu("EmberforgeClasslessGearMenu", 300)
    W.roleMenu, W.specMenu, W.gearMenu = roleMenu, specMenu, gearMenu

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
    local spec = Chip(298, 196, "Specialization", function(self) specMenu.Toggle(self) end)
    spec:SetScript("OnEnter", function(self)
        Tip(self, "Active specialization", "Each specialization keeps its own build. Click to switch.",
            "ANCHOR_BOTTOM")
    end)
    local eyes = Chip(500, 168, "Eyes of Unlearning")
    eyes.icon:SetTexture(EYE_ICON)
    eyes:SetScript("OnEnter", function(self)
        Tip(self, "Eyes of Unlearning", "Each reroll spends one: once, several at once or targeted. Silas Darkmoon "
            .. "in any of the Main Cities has more.", "ANCHOR_BOTTOM")
    end)
    local talents = Chip(674, 150, "Talents")
    talents.icon:SetTexture("Interface\\Icons\\Ability_Marksmanship")
    talents:SetScript("OnEnter", function(self)
        Tip(self, "Talents", "Wildcard rolls your talents from level 10. They're on My Build.", "ANCHOR_BOTTOM")
    end)
    talents:SetScript("OnClick", function() UI.ShowPage("build") end)
    W.chips = { role = role, spec = spec, eyes = eyes, talents = talents }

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

    function specMenu.Build()
        local items = {}
        for index = 0, 13 do
            local entry = data.specs[index]
            if entry and entry.owned and (entry.used or index == data.specs.active) then
                local active = index == data.specs.active
                local blocked = not active and index > 0 and not data.specs.capped
                items[#items + 1] = { label = entry.name, icon = UI.SpecUI.Icon(entry),
                    right = active and "Active" or UI.SPEC_NUMERALS[index], color = active and GOLD or nil,
                    disabled = blocked,
                    action = not active and function() UI.SpecUI.Send("ACTIVATE," .. index) end or nil,
                    tip = blocked and function(item)
                        Tip(item, entry.name, "Every specialization but the first opens at level 60.")
                    end or nil }
            end
        end
        items[#items + 1] = { label = "Manage specializations...", color = SUBTEXT,
            action = function() UI.ShowPage("specs") end }
        specMenu.Fill(items)
    end

    function gearMenu.Build()
        local db = EmberforgeClasslessDB or {}
        local items = {
            { label = "Hide protected", checked = db.hideLocked and true or false, keepOpen = true,
                action = function()
                    db.hideLocked = not db.hideLocked or nil
                    UI.Refresh()
                end,
                note = "Leave your protected abilities and talents out of My Build." },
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

    -- The search: one box for everything. On My Build it narrows your abilities and talents; on the Codex it
    -- searches every class's abilities and talents; on Specializations it opens My Build. Picking a class clears it.
    local box = CreateFrame("Frame", nil, W.drag)
    box:SetHeight(32)
    box:SetWidth(UI.WIDTH - 830 - 84)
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
    hint:SetText("Search every class, ability and talent")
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
            if text ~= "" and view.page == "specs" then
                view.page = "build"
            end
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
        local active = ActiveSpec()
        spec.icon:SetTexture(active and UI.SpecUI.Icon(active) or "Interface\\Icons\\INV_Misc_Book_09")
        spec.value:SetText(active and (active.name .. "  |cff9a8a78" .. UI.SPEC_NUMERALS[active.index] .. "|r")
            or "Loading...")
        local count = Eyes()
        eyes.value:SetText(count > 0 and tostring(count) or "|cffff5a4anone|r")
        local owned = #UI.OwnedTalents()
        if owned > 0 then
            talents.value:SetText(owned .. (owned == 1 and " talent" or " talents"))
        elseif UnitLevel("player") < 10 then
            talents.value:SetText("|cff9a8a78from level 10|r")
        else
            talents.value:SetText("none yet")
        end
    end
end

-- The rail: My Build, Specializations, then the Codex's classes -----------------------------------------------------

do
    local rail = CreateFrame("Frame", nil, frame)
    rail:SetWidth(RAIL_WIDTH)
    rail:SetHeight(BODY_HEIGHT)
    rail:SetPoint("TOPLEFT", RAIL_X, BODY_TOP)
    Box(rail, PANEL_FILL, PANEL_EDGE)
    local items = {}
    local function Item(y, label, height, onClick)
        local item = CreateFrame("Button", nil, rail)
        item:SetHeight(height)
        item:SetPoint("TOPLEFT", 6, y)
        item:SetPoint("RIGHT", -6, 0)
        Box(item, CELL_FILL, CELL_FILL, true)
        UI.RowHover(item)
        item.icon = item:CreateTexture(nil, "ARTWORK")
        item.icon:SetWidth(height - 8)
        item.icon:SetHeight(height - 8)
        item.icon:SetPoint("LEFT", 6, 0)
        item.label = Text(item, height > 30 and "GameFontNormalLarge" or "GameFontHighlight")
        item.label:SetPoint("LEFT", height + 2, 0)
        item.label:SetText(label)
        item.count = Text(item, "GameFontHighlightSmall", nil, SUBTEXT)
        item.count:SetPoint("RIGHT", -8, 0)
        item.count:SetJustifyH("RIGHT")
        item:SetScript("OnClick", onClick)
        item:SetScript("OnLeave", HideTip)
        items[#items + 1] = item
        return item
    end
    W.railItems = items
    local build = Item(-6, "My Build", 38, function() UI.ShowPage("build") end)
    build.icon:SetTexture(ART .. "HeroEmblem")
    build:SetScript("OnEnter", function(self)
        Tip(self, "My Build", "Everything you own: your abilities, talents and active specialization.")
    end)
    build.page = "build"
    local specs = Item(-48, "Specializations", 30, function() UI.ShowPage("specs") end)
    specs:SetScript("OnEnter", function(self)
        Tip(self, "Specializations", "Your saved builds: switch, rename, protect.")
    end)
    specs.page = "specs"
    local heading = Text(rail, "GameFontNormalSmall", nil, SUBTEXT)
    heading:SetPoint("TOPLEFT", 12, -90)
    heading:SetText("CODEX  -  browse a class")
    for index, class in ipairs(UI.CLASSES) do
        local item = Item(-106 - (index - 1) * 31, class.name, 29, function() UI.ShowClass(class.id) end)
        UI.SetClassPortrait(item.icon, class.id, 0.015)
        item.class = class.id
        item:SetScript("OnEnter", function(self)
            Tip(self, class.name, "Its abilities by tree and its talent trees. The number: your abilities from it.")
        end)
    end
    -- The tome's state (choosing the starting kit), else the Escape hint.
    local status = Text(rail, "GameFontHighlightSmall", nil, GREY)
    status:SetPoint("BOTTOMLEFT", 12, 10)
    status:SetWidth(RAIL_WIDTH - 24)
    W.status = status

    function W.RefreshRail()
        local fromClass = {}
        local mine = 0
        for id in pairs(data.known) do
            local ability = data.abilities[id]
            if ability then
                fromClass[ability.class] = (fromClass[ability.class] or 0) + 1
                mine = mine + 1
            end
        end
        local active = ActiveSpec()
        specs.icon:SetTexture(active and UI.SpecUI.Icon(active) or "Interface\\Icons\\INV_Misc_Book_09")
        local owned = 0
        for index = 0, 13 do
            owned = owned + ((data.specs[index] and data.specs[index].owned) and 1 or 0)
        end
        for _, item in ipairs(items) do
            local on
            if item.class then
                on = view.page == "codex" and view.class == item.class and view.search == ""
                item.count:SetText(fromClass[item.class] and tostring(fromClass[item.class]) or "")
            else
                on = view.page == item.page
                item.count:SetText(item == build and tostring(mine) or tostring(owned))
            end
            BoxColor(item, on and TAB_ON_FILL or CELL_FILL, on and TAB_ON_EDGE or CELL_FILL)
            item.label:SetTextColor(unpack(on and { 1, 1, 1 } or (item.class and { 0.9, 0.86, 0.8 } or GOLD)))
        end
        if UI.Picking() then
            status:SetText(EMBER .. "Titan Tome of Selection:|r choose " .. data.picks .. " more "
                .. (data.picks == 1 and "ability" or "abilities") .. " in the Codex. Your abilities lock at level "
                .. data.lockLevel .. ".")
        elseif not data.locked then
            status:SetText("Until level " .. data.lockLevel .. " your abilities can be unlearned for free (the X on "
                .. "each), rerolled with the Tome of Randomization or chosen with the Tome of Selection.")
        elseif data.role == 0 then
            status:SetText(EMBER .. "Choose your role|r with the Role chip at the top.")
        else
            status:SetText("Escape closes menus first, then the window.")
        end
    end
end

-- Pages ---------------------------------------------------------------------------------------------------------------

local pages = {}
W.pages = pages
local function Page(name)
    local page = CreateFrame("Frame", nil, frame)
    page:SetWidth(MAIN_WIDTH)
    page:SetHeight(BODY_HEIGHT)
    page:SetPoint("TOPLEFT", MAIN_X, BODY_TOP)
    page:Hide()
    pages[name] = page
    return page
end

function UI.ShowPage(name)
    view.page = name
    if name ~= "build" then
        view.selecting = false
        wipe(view.selected)
    end
    CloseMenus()
    UI.Refresh()
end

function UI.ShowClass(class)
    local first = UI.FirstSpec(class)
    view.page, view.class, view.spec, view.filter = "codex", class, first, "all"
    view.selecting = false
    wipe(view.selected)
    view.offsets.codex, view.offsets.codexTalents = 0, 0
    if view.search ~= "" then
        view.search = ""
        W.search:SetText("")
    end
    CloseMenus()
    UI.Refresh()
end

-- Talent trees: a tree's talents on its art with the prerequisite arrows; made for any width (the Codex's one tree,
-- or the three side by side).
local TALENT_SIZE, TALENT_STEP_Y, TALENT_TOP = 36, 49, 12
local LIT, UNLIT = { 1, 0.74, 0.3, 1 }, { 0.5, 0.48, 0.45, 0.9 }

local function TreeView(parent, width, height)
    local tree = CreateFrame("Frame", nil, parent)
    tree:SetWidth(width)
    tree:SetHeight(height)
    local stepX = math.min(96, (width - 30 - TALENT_SIZE) / 3)
    local left = (width - 3 * stepX - TALENT_SIZE) / 2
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
    local shade = tree:CreateTexture(nil, "BORDER")
    shade:SetTexture(ART .. "Shade")
    shade:SetAllPoints()
    tree.note = Text(tree, "GameFontDisable")
    tree.note:SetPoint("CENTER", 0, 20)
    tree.note:SetJustifyH("CENTER")
    tree.note:SetText("No talent tree yet")
    tree.caption = Text(tree, "GameFontNormal", 13, GOLD)
    tree.caption:SetPoint("BOTTOM", tree, "TOP", 0, 6)
    tree.caption:SetJustifyH("CENTER")
    local function X(col) return left + col * stepX end
    local function Y(row) return -(TALENT_TOP + row * TALENT_STEP_Y) end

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
        button:SetScript("OnEnter", function(self) TalentTooltip(self, self.talent) end)
        button:SetScript("OnLeave", HideTip)
        button:SetScript("OnClick", function(self)
            if IsModifiedClick("CHATLINK") then
                UI.InsertLink(UI.TalentChatLink(self.talent))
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
        local byId = {}
        for _, talent in ipairs(tab and data.talents[tab] or {}) do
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
        local points = UI.TreePoints(tab)
        tree.caption:SetText(info and info[1] or "")
        tree:Show()
        return points
    end
    return tree
end

-- My Build -------------------------------------------------------------------------------------------------------

do
    local page = Page("build")
    local ABILITIES_WIDTH = 600
    local abilities = Pane(page, 0, 0, ABILITIES_WIDTH, BODY_HEIGHT, "Your abilities")
    local LIST_TOP, CARD_STEP, HEADER_STEP, COLUMNS = -44, 48, 26, 3
    local CARD_WIDTH = (ABILITIES_WIDTH - 28 - (COLUMNS - 1) * 6) / COLUMNS
    local cards = Pool(function() return MakeCard(abilities) end)
    local groups = Pool(function()
        local group = CreateFrame("Frame", nil, abilities)
        group:SetHeight(22)
        group.icon = group:CreateTexture(nil, "ARTWORK")
        group.icon:SetWidth(18)
        group.icon:SetHeight(18)
        group.icon:SetPoint("LEFT", 2, 0)
        group.label = Text(group, "GameFontNormal", nil, SUBTEXT)
        group.label:SetPoint("LEFT", 26, 0)
        return group
    end)
    local scroller = Scroller(abilities, "build", LIST_TOP, 12)
    local emptyAbilities = EmptyState(abilities)

    -- The toolbar: sort by class or A-Z, Select (several at once), Targeted.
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
    local targeted = Button(abilities, 86, 22, "Targeted", function(self)
        if self.disabled then
            return
        end
        UI.OpenTargeted()
    end)
    local selectButton = Button(abilities, 70, 22, "Select", function(self)
        if self.disabled then
            return
        end
        SetSelecting(not view.selecting)
    end)
    targeted:SetPoint("TOPRIGHT", -12, -10)
    selectButton:SetPoint("RIGHT", targeted, "LEFT", -6, 0)
    byName:SetPoint("RIGHT", selectButton, "LEFT", -16, 0)
    byClass:SetPoint("RIGHT", byName, "LEFT", -4, 0)
    byClass:SetScript("OnEnter", function(self) Tip(self, "By class", "Grouped by the class each comes from.") end)
    byClass:SetScript("OnLeave", HideTip)
    selectButton:SetScript("OnEnter", function(self)
        if not RerollsOpen() then
            Tip(self, "Select", "Rerolls open once your abilities lock at level " .. data.lockLevel .. ".")
        else
            Tip(self, "Select several", "Pick abilities and talents, then reroll them all at once: one Eye each, "
                .. "one confirmation.")
        end
    end)
    selectButton:SetScript("OnLeave", HideTip)
    targeted:SetScript("OnEnter", function(self)
        if not RerollsOpen() then
            Tip(self, "Targeted reroll", "Rerolls open once your abilities lock at level " .. data.lockLevel .. ".")
        else
            Tip(self, "Targeted reroll", "Search for the ability you want: one of yours is rerolled again and "
                .. "again, an Eye each time, until it comes or the Eyes you allow are spent.")
        end
    end)
    targeted:SetScript("OnLeave", HideTip)

    -- Select mode's bar along the bottom of the page.
    local bar = CreateFrame("Frame", nil, page)
    bar:SetHeight(44)
    bar:SetPoint("BOTTOMLEFT", 0, 0)
    bar:SetPoint("BOTTOMRIGHT", 0, 0)
    bar:SetFrameLevel(page:GetFrameLevel() + 10)
    Box(bar, UI.WINDOW_FILL, TAB_ON_EDGE)
    bar.text = Text(bar, "GameFontHighlight")
    bar.text:SetPoint("LEFT", 16, 0)
    local cancel = Button(bar, 90, 28, CANCEL, function() SetSelecting(false) end)
    cancel:SetPoint("RIGHT", -10, 0)
    local go = Button(bar, 230, 28, "", function(self)
        if not self.disabled then
            RerollSelected()
        end
    end, "hot")
    go:SetPoint("RIGHT", cancel, "LEFT", -8, 0)
    bar:Hide()

    -- Your talents, and the active specialization under them.
    local right = ABILITIES_WIDTH + 12
    local talentsPane = Pane(page, right, 0, MAIN_WIDTH - right, 404, "Your talents")
    local talentCards = Pool(function() return MakeCard(talentsPane) end)
    local talentScroller = Scroller(talentsPane, "buildTalents", LIST_TOP, 12)
    local emptyTalents = EmptyState(talentsPane)
    local meter = CreateFrame("Frame", nil, emptyTalents)
    meter:SetWidth(200)
    meter:SetHeight(8)
    meter:SetPoint("TOP", emptyTalents.small, "BOTTOM", 0, -8)
    Box(meter, { 0, 0, 0, 0.7 }, CELL_EDGE, true)
    meter.fill = meter:CreateTexture(nil, "ARTWORK")
    meter.fill:SetTexture(1, 0.55, 0.12, 0.9)
    meter.fill:SetPoint("TOPLEFT", 1, -1)
    meter.fill:SetPoint("BOTTOMLEFT", 1, 1)

    local specCard = Pane(page, right, -416, MAIN_WIDTH - right, BODY_HEIGHT - 416, "Active specialization")
    local specIcon = UI.FramedIcon(specCard, 48)
    specIcon:SetPoint("TOPLEFT", 18, -44)
    local specName = Text(specCard, "GameFontNormalLarge", 16, { 1, 1, 1 })
    specName:SetPoint("TOPLEFT", specIcon, "TOPRIGHT", 14, -4)
    local specState = Text(specCard, "GameFontHighlightSmall", nil, GREEN)
    specState:SetPoint("TOPLEFT", specName, "BOTTOMLEFT", 0, -5)
    local allSpecs = Button(specCard, 140, 26, "All specializations", function() UI.ShowPage("specs") end)
    allSpecs:SetPoint("TOPLEFT", 16, -110)
    local rename = Button(specCard, 80, 26, "Rename", function()
        UI.SpecUI.Picker(data.specs.active)
    end)
    rename:SetPoint("LEFT", allSpecs, "RIGHT", 6, 0)
    rename:SetScript("OnEnter", function(self) Tip(self, "Rename", "A name and an icon for this specialization.") end)
    rename:SetScript("OnLeave", HideTip)
    local protect = Button(specCard, 90, 26, "Protect", function()
        local spec = ActiveSpec()
        if spec then
            UI.SpecUI.Send("LOCK," .. spec.index .. "," .. (spec.locked and 0 or 1))
        end
    end)
    protect:SetPoint("LEFT", rename, "RIGHT", 6, 0)
    protect:SetScript("OnEnter", function(self)
        local spec = ActiveSpec()
        if spec and spec.locked then
            Tip(self, "Unprotect", "Its abilities and talents can be rerolled again, and you can prestige.")
        else
            Tip(self, "Protect", "Nothing of this specialization can be rerolled; you can't prestige until you "
                .. "unprotect it.")
        end
    end)
    protect:SetScript("OnLeave", HideTip)
    local specNote = Text(specCard, "GameFontHighlightSmall", nil, GREY)
    specNote:SetPoint("TOPLEFT", 18, -150)
    specNote:SetWidth(MAIN_WIDTH - right - 36)

    local function MyAbilities()
        local search = view.search:lower()
        local list = {}
        for _, ability in ipairs(UI.KnownAbilities()) do
            local class = UI.CLASS_NAMES[ability.class] or ""
            if search == "" or SpellName(ability.id):lower():find(search, 1, true)
                    or class:lower():find(search, 1, true) then
                list[#list + 1] = ability
            end
        end
        return list
    end

    -- My Build's lines: group headers and rows of cards (By class), or rows of cards (A-Z).
    local function Lines(list)
        local lines = {}
        if view.sort == "class" then
            local byClassId, order = {}, {}
            for _, ability in ipairs(list) do
                if not byClassId[ability.class] then
                    byClassId[ability.class] = {}
                    order[#order + 1] = ability.class
                end
                tinsert(byClassId[ability.class], ability)
            end
            table.sort(order, function(a, b)
                if #byClassId[a] ~= #byClassId[b] then
                    return #byClassId[a] > #byClassId[b]
                end
                return (UI.CLASS_NAMES[a] or "") < (UI.CLASS_NAMES[b] or "")
            end)
            for _, class in ipairs(order) do
                lines[#lines + 1] = { header = class, count = #byClassId[class], height = HEADER_STEP }
                local members = byClassId[class]
                for first = 1, #members, COLUMNS do
                    lines[#lines + 1] = { height = CARD_STEP, cards = { unpack(members, first,
                        math.min(#members, first + COLUMNS - 1)) } }
                end
            end
        else
            for first = 1, #list, COLUMNS do
                lines[#lines + 1] = { height = CARD_STEP, cards = { unpack(list, first,
                    math.min(#list, first + COLUMNS - 1)) }, withClass = true }
            end
        end
        return lines
    end

    local function RefreshAbilities()
        local list = MyAbilities()
        local total = 0
        for id in pairs(data.known) do
            total = total + (data.abilities[id] and 1 or 0)
        end
        abilities.count:SetText(#list == total and tostring(total) or (#list .. " of " .. total))
        Select(byClass, view.sort == "class")
        Select(byName, view.sort == "az")
        Select(selectButton, view.selecting)
        Enable(selectButton, RerollsOpen())
        Enable(targeted, RerollsOpen())
        cards.Begin()
        groups.Begin()
        local lines = Lines(list)
        local heights = {}
        for index, line in ipairs(lines) do
            heights[index] = line.height
        end
        local room = BODY_HEIGHT + LIST_TOP - 12 - (view.selecting and 44 or 0)
        local offset = scroller.Update(heights, room)
        local y = LIST_TOP
        for index = offset + 1, #lines do
            local line = lines[index]
            if (LIST_TOP - y) + line.height > room then
                break
            end
            if line.header then
                local group = groups.Next()
                group:SetPoint("TOPLEFT", 14, y)
                group:SetPoint("RIGHT", -16, 0)
                UI.SetClassPortrait(group.icon, line.header, 0.015)
                group.label:SetText((UI.CLASS_NAMES[line.header] or "") .. "  |cff9a8a78" .. line.count .. "|r")
            else
                for column, ability in ipairs(line.cards) do
                    local card = cards.Next()
                    card:SetWidth(CARD_WIDTH)
                    card:SetPoint("TOPLEFT", 14 + (column - 1) * (CARD_WIDTH + 6), y)
                    local sub = line.withClass and (UI.CLASS_NAMES[ability.class] or "") or nil
                    if Protected(0, ability.id) then
                        sub = "Protected"
                    end
                    FillCard(card, ability, false, sub, Protected(0, ability.id) and PROTECTED_COLOR or SUBTEXT)
                end
            end
            y = y - line.height
        end
        if not data.loaded then
            emptyAbilities.Set("", "Loading your abilities...")
        elseif #list == 0 and view.search ~= "" then
            emptyAbilities.Set("", "No ability of yours matches \"" .. view.search .. "\".",
                "Clear the search, or look in the Codex.")
        elseif #list == 0 then
            emptyAbilities.Set("", "You know no abilities yet.", UI.Picking()
                and "Choose your starting abilities in the Codex (the classes on the left)." or nil)
        else
            emptyAbilities:Hide()
        end
    end

    local function RefreshTalents()
        local search = view.search ~= "" and view.search:lower() or nil
        local list = UI.OwnedTalents(search)
        talentsPane.count:SetText(tostring(#list))
        talentCards.Begin()
        local heights = {}
        for index = 1, #list do
            heights[index] = 40
        end
        local room = 404 + LIST_TOP - 12
        local offset = talentScroller.Update(heights, room)
        local y = LIST_TOP
        for index = offset + 1, math.min(#list, offset + math.floor(room / 40)) do
            local talent = list[index]
            local card = talentCards.Next()
            card:SetHeight(36)
            card:SetPoint("TOPLEFT", 12, y)
            card:SetPoint("RIGHT", -16, 0)
            local rank = data.talentRanks[talent.id] or 0
            local tree = talent.tab
            local treeName = ""
            for class, trees in pairs(data.trees) do
                for order, tab in pairs(trees) do
                    if tab == tree and UI.TREES[class] and UI.TREES[class][order] then
                        treeName = UI.TREES[class][order][1]
                    end
                end
            end
            FillCard(card, talent, true, "Rank " .. rank .. "/" .. #talent.ranks
                .. (treeName ~= "" and ("  -  " .. treeName) or ""),
                Protected(1, talent.id) and PROTECTED_COLOR or SUBTEXT)
            y = y - 40
        end
        meter:Hide()
        if #list > 0 then
            emptyTalents:Hide()
        elseif search then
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

    local function RefreshSpec()
        local spec = ActiveSpec()
        if not spec then
            specName:SetText("Loading...")
            specState:SetText("")
            specNote:SetText("")
            return
        end
        specIcon:SetTexture(UI.SpecUI.Icon(spec))
        UI.LightIcon(specIcon, true)
        specName:SetText(spec.name)
        specState:SetText("Active  -  " .. UI.SPEC_NUMERALS[spec.index]
            .. (spec.locked and "  -  |cff9cc7ffProtected|r" or ""))
        SetLabel(protect, spec.locked and "Unprotect" or "Protect")
        local protected = 0
        for _ in pairs(data.locks) do
            protected = protected + 1
        end
        local lines = {}
        if spec.locked then
            lines[#lines + 1] = "This specialization is protected: nothing of it can be rerolled."
        elseif protected > 0 then
            lines[#lines + 1] = protected .. (protected == 1 and " ability or talent is"
                or " abilities and talents are") .. " protected. Rerolls skip them."
        end
        lines[#lines + 1] = "Hover an ability for its die (reroll) and shield (protect). Shift-click links it; drag "
            .. "it to your action bars."
        if UI.Picking() then
            lines[#lines + 1] = EMBER .. "Titan Tome of Selection:|r choose " .. data.picks .. " more in the Codex."
        end
        specNote:SetText(table.concat(lines, "\n\n"))
    end

    page.cards, page.groups, page.talentCards, page.bar, page.go, page.cancel = cards, groups, talentCards, bar, go,
        cancel
    page.byClass, page.byName, page.selectButton, page.targeted = byClass, byName, selectButton, targeted
    page.emptyAbilities, page.emptyTalents, page.meter, page.abilities = emptyAbilities, emptyTalents, meter, abilities
    page.specName, page.specState, page.protect, page.rename, page.allSpecs = specName, specState, protect, rename,
        allSpecs

    function page.Refresh()
        -- Leaving select mode once rerolls close (a new kit) or nothing can be picked.
        if view.selecting and not RerollsOpen() then
            view.selecting = false
            wipe(view.selected)
        end
        for key in pairs(view.selected) do
            local kind, id = key:match("^(%d)%.(%d+)$")
            kind, id = tonumber(kind), tonumber(id)
            local own = kind == 1 and (data.talentRanks[id] or 0) > 0 or kind == 0 and data.known[id]
            if not own or not Selectable(kind, id) then
                view.selected[key] = nil
            end
        end
        RefreshAbilities()
        RefreshTalents()
        RefreshSpec()
        if view.selecting then
            local count = SelectedCount()
            bar.text:SetText(count == 0 and "Click abilities and talents to pick them."
                or (count .. " picked  -  you have " .. EyesText(Eyes())))
            SetLabel(go, count == 0 and "Reroll picked" or ("Reroll " .. count .. " (" .. EyesText(count) .. ")"))
            Enable(go, count > 0)
            bar:Show()
        else
            bar:Hide()
        end
    end
end

-- The Codex: one class, or search results across every class -----------------------------------------------------

do
    local page = Page("codex")
    local portrait = page:CreateTexture(nil, "ARTWORK")
    portrait:SetWidth(50)
    portrait:SetHeight(50)
    portrait:SetPoint("TOPLEFT", 4, -2)
    local name = Text(page, "GameFontNormalHuge", nil, GOLD)
    name:SetFont("Fonts\\MORPHEUS.TTF", 22)
    name:SetPoint("TOPLEFT", portrait, "TOPRIGHT", 12, -4)
    local summary = Text(page, "GameFontHighlightSmall", nil, GREY)
    summary:SetPoint("TOPLEFT", name, "BOTTOMLEFT", 0, -5)

    local tabs = {}
    local allTrees = Button(page, 90, 28, "All trees", function()
        view.allTrees = not view.allTrees
        UI.Refresh()
    end)
    allTrees:SetPoint("TOPRIGHT", 0, -14)
    allTrees:SetScript("OnEnter", function(self)
        Tip(self, "All trees", "Every talent tree of the class side by side.")
    end)
    allTrees:SetScript("OnLeave", HideTip)
    for index = GENERAL, 1, -1 do
        local tab = Button(page, 110, 28, "", function(self)
            view.spec = self.spec
            view.allTrees = false
            view.offsets.codex = 0
            UI.Refresh()
        end)
        tab.spec = index
        tabs[index] = tab
    end

    local TOP = -64
    local LIST_WIDTH = 470
    local abilities = Pane(page, 0, TOP, LIST_WIDTH, BODY_HEIGHT + TOP, "Abilities")
    local LIST_TOP = -44
    local rows = Pool(function() return MakeCard(abilities) end)
    local scroller = Scroller(abilities, "codex", LIST_TOP, 12)
    local emptyList = EmptyState(abilities)
    local filters = {}
    for index, filter in ipairs({ { "all", "All" }, { "known", "Known" }, { "learnable", "Learnable" },
        { "later", "Later" } }) do
        local button = Button(abilities, filter[1] == "learnable" and 78 or 56, 22, filter[2], function()
            view.filter = filter[1]
            view.offsets.codex = 0
            UI.Refresh()
        end)
        button.filter = filter[1]
        filters[index] = button
    end
    filters[4]:SetPoint("TOPRIGHT", -12, -10)
    for index = 3, 1, -1 do
        filters[index]:SetPoint("RIGHT", filters[index + 1], "LEFT", -4, 0)
    end
    filters[3]:SetScript("OnEnter", function(self)
        Tip(self, "Learnable now", "Your level, and what each needs, known: you can choose it now with a Titan Tome "
            .. "of Selection, or Wildcard can roll it.")
    end)
    filters[3]:SetScript("OnLeave", HideTip)

    local treePane = Pane(page, LIST_WIDTH + 12, TOP, MAIN_WIDTH - LIST_WIDTH - 12, BODY_HEIGHT + TOP, "Talents")
    local bigTree = TreeView(treePane, MAIN_WIDTH - LIST_WIDTH - 12 - 8, BODY_HEIGHT + TOP - 44)
    bigTree:SetPoint("TOPLEFT", 4, -40)
    bigTree.caption:Hide()
    -- Searching: the matching talents of every class in place of the tree.
    local talentRows = Pool(function() return MakeCard(treePane) end)
    local talentScroller = Scroller(treePane, "codexTalents", LIST_TOP, 12)
    local emptyTalents = EmptyState(treePane)

    local wide = CreateFrame("Frame", nil, page)
    wide:SetPoint("TOPLEFT", 0, TOP)
    wide:SetPoint("BOTTOMRIGHT", 0, 0)
    Box(wide, PANEL_FILL, PANEL_EDGE)
    local wideTrees = {}
    local WIDE_EACH = (MAIN_WIDTH - 16) / 3
    for index = 1, 3 do
        local tree = TreeView(wide, WIDE_EACH - 8, BODY_HEIGHT + TOP - 40)
        tree:SetPoint("TOPLEFT", 8 + (index - 1) * WIDE_EACH, -32)
        wideTrees[index] = tree
    end

    -- An ability's state for the Codex: known, learnable now (level and needs met), or later.
    local function State(ability)
        if data.known[ability.id] then
            return "known"
        elseif ability.level <= UnitLevel("player") and not UI.MissingNeed(ability) then
            return "learnable"
        end
        return "later"
    end
    local STATE_ORDER = { known = 1, learnable = 2, later = 3 }

    local function Abilities(searching)
        local list, search = {}, view.search:lower()
        for id, ability in pairs(data.abilities) do
            local show
            if searching then
                show = SpellName(id):lower():find(search, 1, true) ~= nil
            else
                show = ability.class == view.class and UI.AbilityTree(ability) == view.spec
            end
            if show and view.filter ~= "all" then
                show = State(ability) == view.filter
            end
            if show then
                list[#list + 1] = ability
            end
        end
        table.sort(list, function(a, b)
            local stateA, stateB = STATE_ORDER[State(a)], STATE_ORDER[State(b)]
            if stateA ~= stateB then
                return stateA < stateB
            end
            return UI.ByLevelThenName(a, b)
        end)
        return list
    end

    local function RefreshList(searching)
        local list = Abilities(searching)
        abilities.title:SetText(searching and "Abilities matching" or "Abilities")
        abilities.count:SetText(tostring(#list))
        for _, button in ipairs(filters) do
            Select(button, view.filter == button.filter)
        end
        rows.Begin()
        local heights = {}
        for index = 1, #list do
            heights[index] = 42
        end
        local room = BODY_HEIGHT + TOP + LIST_TOP - 12
        local offset = scroller.Update(heights, room)
        local y = LIST_TOP
        for index = offset + 1, math.min(#list, offset + math.floor(room / 42)) do
            local ability = list[index]
            local card = rows.Next()
            card:SetHeight(38)
            card:SetPoint("TOPLEFT", 12, y)
            card:SetPoint("RIGHT", -16, 0)
            local state = State(ability)
            local sub = searching and (UI.CLASS_NAMES[ability.class] or "") or ("Level " .. ability.level)
            FillCard(card, ability, false, sub)
            if state == "known" then
                if card.kind then
                    card.die:Hide()
                    card.shield:Hide()
                end
                SetPill(card, Protected(0, ability.id) and "Protected" or "Known",
                    Protected(0, ability.id) and PROTECTED_COLOR or GOLD)
            elseif state == "learnable" then
                SetPill(card, UI.CanPick(ability) and "Choose" or "Learnable", GREEN)
            else
                local missing = UI.MissingNeed(ability)
                SetPill(card, ability.level > UnitLevel("player") and ("Lv " .. ability.level) or "Needs more",
                    missing and ability.level <= UnitLevel("player") and RED or GREY)
                card:SetAlpha(0.75)
            end
            y = y - 42
        end
        if not data.loaded then
            emptyList.Set("", "Loading abilities...")
        elseif #list == 0 then
            emptyList.Set("", searching and ("No ability matches \"" .. view.search .. "\".")
                or view.filter == "all" and "No abilities here yet." or "Nothing here with this filter.")
        else
            emptyList:Hide()
        end
    end

    local function RefreshSearchTalents()
        local list = UI.SearchTalents(view.search:lower())
        treePane.title:SetText("Talents matching")
        treePane.count:SetText(tostring(#list))
        talentRows.Begin()
        local heights = {}
        for index = 1, #list do
            heights[index] = 40
        end
        local room = BODY_HEIGHT + TOP + LIST_TOP - 12
        local offset = talentScroller.Update(heights, room)
        local y = LIST_TOP
        for index = offset + 1, math.min(#list, offset + math.floor(room / 40)) do
            local talent = list[index]
            local card = talentRows.Next()
            card:SetHeight(36)
            card:SetPoint("TOPLEFT", 12, y)
            card:SetPoint("RIGHT", -16, 0)
            local rank = data.talentRanks[talent.id] or 0
            FillCard(card, talent, true, rank > 0 and ("Rank " .. rank .. "/" .. #talent.ranks) or "Not rolled")
            if card.kind then
                card.die:Hide()
                card.shield:Hide()
            end
            y = y - 40
        end
        if #list == 0 then
            emptyTalents.Set("", "No talent matches \"" .. view.search .. "\".")
        else
            emptyTalents:Hide()
        end
    end

    page.rows, page.tabs, page.filters, page.allTrees, page.bigTree, page.wideTrees = rows, tabs, filters, allTrees,
        bigTree, wideTrees
    page.talentRows, page.summary, page.name, page.emptyList, page.treePane, page.abilities = talentRows, summary, name,
        emptyList, treePane, abilities

    function page.Refresh()
        local searching = view.search ~= ""
        local class = view.class
        local trees = UI.TREES[class]
        if searching then
            portrait:SetTexture(ART .. "Search")
            portrait:SetTexCoord(0, 1, 0, 1)
            name:SetText("Search")
            summary:SetText("Every class's abilities and talents matching \"" .. view.search .. "\".")
        else
            UI.SetClassPortrait(portrait, class, 0.015)
            name:SetText(UI.CLASS_NAMES[class] or "")
            local known, total, talents = 0, 0, 0
            for id, ability in pairs(data.abilities) do
                if ability.class == class then
                    total = total + 1
                    known = known + (data.known[id] and 1 or 0)
                end
            end
            for order in ipairs(trees or {}) do
                talents = talents + UI.TreePoints(data.trees[class] and data.trees[class][order])
            end
            summary:SetText("You know " .. known .. " of its " .. total .. " abilities  -  " .. talents
                .. (talents == 1 and " talent" or " talents") .. " rolled")
        end
        local anchor = allTrees
        for index = GENERAL, 1, -1 do
            local tab = tabs[index]
            local shown = not searching and trees and ((index == GENERAL and UI.HasGeneral(class))
                or (index ~= GENERAL and trees[index] and UI.SpecHasContent(class, index)))
            if shown then
                SetLabel(tab, index == GENERAL and "General" or trees[index][1])
                Select(tab, view.spec == index and not view.allTrees)
                tab:ClearAllPoints()
                tab:SetPoint("RIGHT", anchor, "LEFT", -6, 0)
                anchor = tab
                tab:Show()
            else
                tab:Hide()
            end
        end
        Select(allTrees, view.allTrees)
        if searching then
            allTrees:Hide()
        else
            allTrees:Show()
        end

        if view.allTrees and not searching then
            abilities:Hide()
            treePane:Hide()
            wide:Show()
            for index, tree in ipairs(wideTrees) do
                if trees and trees[index] then
                    local points = tree.Display(class, index)
                    tree.caption:SetText(trees[index][1] .. "  |cffffffff" .. points .. "|r")
                else
                    tree:Hide()
                end
            end
            return
        end
        wide:Hide()
        abilities:Show()
        treePane:Show()
        RefreshList(searching)
        if searching then
            bigTree:Hide()
            RefreshSearchTalents()
            return
        end
        talentRows.Begin()
        talentScroller.Update({}, 1)
        emptyTalents:Hide()
        local order = view.spec ~= GENERAL and view.spec or 1
        if view.spec == GENERAL then
            -- General has no tree of its own: the class's first.
            order = 1
        end
        local points = bigTree.Display(class, order)
        local info = trees and trees[order]
        treePane.title:SetText(info and (info[1] .. " talents") or "Talents")
        treePane.count:SetText(points .. " rolled")
    end
end

-- Specializations: one card each; the empty ones and the ones still to buy fold into a card each -----------------

do
    local page = Page("specs")
    local pane = Pane(page, 0, 0, MAIN_WIDTH, BODY_HEIGHT, "Specializations")
    local intro = Text(pane, "GameFontHighlightSmall", nil, GREY)
    intro:SetPoint("TOPLEFT", 14, -34)
    intro:SetWidth(MAIN_WIDTH - 28)
    intro:SetText("Each one keeps its own abilities and talents. Activate switches to it; Protect keeps it from "
        .. "rerolls (and from prestige).")
    local COLUMNS, GAP, CARD_HEIGHT = 3, 10, 132
    local CARD_WIDTH = (MAIN_WIDTH - 28 - (COLUMNS - 1) * GAP) / COLUMNS
    local cards = Pool(function()
        local card = CreateFrame("Frame", nil, pane)
        card:SetWidth(CARD_WIDTH)
        card:SetHeight(CARD_HEIGHT)
        Box(card, CELL_FILL, CELL_EDGE)
        card.icon = UI.FramedIcon(card, 46)
        card.icon:SetPoint("TOPLEFT", 14, -14)
        card.name = Text(card, "GameFontNormalLarge", 15, { 1, 1, 1 })
        card.name:SetPoint("TOPLEFT", card.icon, "TOPRIGHT", 12, -2)
        card.name:SetPoint("RIGHT", -12, 0)
        card.name:SetHeight(18)
        card.state = Text(card, "GameFontHighlightSmall", nil, SUBTEXT)
        card.state:SetPoint("TOPLEFT", card.name, "BOTTOMLEFT", 0, -4)
        card.state:SetPoint("RIGHT", -12, 0)
        card.buttons = {}
        for index = 1, 3 do
            local button = Button(card, (CARD_WIDTH - 28 - 12) / 3, 26, "", function(self)
                if not self.disabled and self.action then
                    self.action()
                end
            end)
            button:SetPoint("BOTTOMLEFT", 14 + (index - 1) * ((CARD_WIDTH - 28 - 12) / 3 + 6), 12)
            button:SetScript("OnEnter", function(self)
                if self.tip then
                    Tip(self, self.tip[1], self.tip[2])
                end
            end)
            button:SetScript("OnLeave", HideTip)
            card.buttons[index] = button
        end
        return card
    end)

    local function SetAction(button, label, action, tip, style, enabled)
        SetLabel(button, label)
        button.action, button.tip = action, tip
        if style == "hot" then
            BoxColor(button, TAB_ON_FILL, TAB_ON_EDGE)
            button.label:SetTextColor(1, 1, 1)
        else
            BoxColor(button, CELL_FILL, CELL_EDGE)
            button.label:SetTextColor(unpack(GOLD))
        end
        Enable(button, enabled ~= false)
        button:Show()
    end

    local function Numerals(list)
        local names = {}
        for _, spec in ipairs(list) do
            names[#names + 1] = UI.SPEC_NUMERALS[spec.index]
        end
        return table.concat(names, ", ")
    end

    page.cards, page.pane = cards, pane

    function page.Refresh()
        cards.Begin()
        if not data.specs.loaded then
            pane.count:SetText("loading...")
            return
        end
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
        pane.count:SetText(#ready .. " ready" .. (#empty > 0 and ("  -  " .. #empty .. " empty") or "")
            .. (#toBuy > 0 and ("  -  " .. #toBuy .. " to buy") or ""))
        local slot = 0
        local function Place(card)
            card:SetPoint("TOPLEFT", 14 + (slot % COLUMNS) * (CARD_WIDTH + GAP),
                -58 - math.floor(slot / COLUMNS) * (CARD_HEIGHT + GAP))
            slot = slot + 1
        end
        for _, spec in ipairs(ready) do
            local card = cards.Next()
            Place(card)
            local active = spec.index == data.specs.active
            card.icon:SetTexture(UI.SpecUI.Icon(spec))
            UI.LightIcon(card.icon, true)
            card.name:SetText(spec.name .. "  |cff9a8a78" .. UI.SPEC_NUMERALS[spec.index] .. "|r")
            card.state:SetText((active and "|cff8dff8aActive|r" or "Ready")
                .. (spec.locked and "  -  |cff9cc7ffProtected|r" or ""))
            BoxColor(card, active and TAB_ON_FILL or CELL_FILL, active and TAB_ON_EDGE or CELL_EDGE)
            local blocked = not active and spec.index > 0 and not data.specs.capped
            if active then
                SetAction(card.buttons[1], "Active", nil, nil, nil, false)
            else
                SetAction(card.buttons[1], "Activate", function() UI.SpecUI.Send("ACTIVATE," .. spec.index) end,
                    blocked and { "Activate", "Every specialization but the first opens at level 60." }
                    or { "Activate", "Switch to its abilities and talents (not in combat)." }, "hot", not blocked)
            end
            SetAction(card.buttons[2], "Rename", function() UI.SpecUI.Picker(spec.index) end,
                { "Rename", "A name and an icon for it." })
            SetAction(card.buttons[3], spec.locked and "Unprotect" or "Protect", function()
                UI.SpecUI.Send("LOCK," .. spec.index .. "," .. (spec.locked and 0 or 1))
            end, spec.locked and { "Unprotect", "Its abilities and talents can be rerolled again, and you can "
                .. "prestige." } or { "Protect", "Nothing of it can be rerolled, and you can't prestige until you "
                .. "unprotect it." })
        end
        if #empty > 0 then
            local card = cards.Next()
            Place(card)
            card.icon:SetTexture("Interface\\Icons\\INV_Misc_Book_09")
            UI.LightIcon(card.icon, false)
            card.name:SetText(#empty == 1 and (empty[1].name .. "  |cff9a8a78" .. UI.SPEC_NUMERALS[empty[1].index]
                .. "|r") or ("Specializations " .. Numerals(empty)))
            card.state:SetText("Empty. Activate one, then prestige while it's active to build it.")
            BoxColor(card, CELL_FILL, CELL_EDGE)
            for index = 1, 3 do
                local spec = empty[index]
                if spec then
                    local blocked = spec.index > 0 and not data.specs.capped
                    SetAction(card.buttons[index], "Activate " .. UI.SPEC_NUMERALS[spec.index], function()
                        UI.SpecUI.Send("ACTIVATE," .. spec.index)
                    end, blocked and { "Activate", "Every specialization but the first opens at level 60." } or nil,
                        nil, not blocked)
                else
                    card.buttons[index]:Hide()
                end
            end
        end
        if #toBuy > 0 then
            local card = cards.Next()
            Place(card)
            card.icon:SetTexture("Interface\\Icons\\INV_Misc_Coin_02")
            UI.LightIcon(card.icon, false)
            card.name:SetText("Specialization" .. (#toBuy > 1 and "s " or " ") .. Numerals(toBuy))
            card.state:SetText("Silas Darkmoon sells the next one for "
                .. UI.SpecUI.Thousands(toBuy[1].price) .. " Emberspark.")
            BoxColor(card, CELL_FILL, CELL_EDGE)
            for index = 1, 3 do
                card.buttons[index]:Hide()
            end
        end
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
    local state = { slot = nil, target = nil, max = 10 }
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
    intro:SetText("One of your abilities is rerolled again and again, an Eye of Unlearning each time, until the "
        .. "ability you chose comes or the Eyes you allow are spent. Only the last roll is shown.")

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
    maxEdit:SetMaxLetters(3)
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
        StaticPopup_Show("EMBERFORGE_CLASSLESS_TARGETED", SpellName(state.slot), SpellName(state.target),
            { slot = state.slot, target = state.target, max = max })
    end, "hot")
    start:SetPoint("BOTTOMRIGHT", -16, 14)
    local close = Button(dialog, 100, 30, CLOSE or "Close", function() dialog:Hide() end)
    close:SetPoint("RIGHT", start, "LEFT", -8, 0)

    -- The abilities a reroll can give now: the next roll's odds (Odds.lua asks for them, ODDS).
    local function Candidates()
        local odds = EmberforgeClasslessOdds and EmberforgeClasslessOdds.abilities
        return odds
    end

    local function ChanceOf(id)
        for _, entry in ipairs(Candidates() or {}) do
            if entry.id == id then
                return entry.chance
            end
        end
    end

    local function FillLists()
        local slotList = {}
        for _, ability in ipairs(UI.KnownAbilities()) do
            if not Protected(0, ability.id) and not data.capstones[ability.id] then
                slotList[#slotList + 1] = ability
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
            row.ability = ability
            row.icon:SetTexture(SpellIcon(ability.id))
            row.name:SetText(SpellName(ability.id))
            row.right:SetText(UI.CLASS_NAMES[ability.class] or "")
            BoxColor(row, state.slot == ability.id and TAB_ON_FILL or CELL_FILL,
                state.slot == ability.id and TAB_ON_EDGE or CELL_EDGE)
            row:SetScript("OnClick", function()
                state.slot = ability.id
                dialog.Refresh()
            end)
            y = y - 31
        end
        if #slotList == 0 then
            slotEmpty.Set("", "Nothing to reroll.", "Your abilities are all protected or capstones.")
        else
            slotEmpty:Hide()
        end
        slots.choice:SetText(state.slot and SpellName(state.slot) or "")

        local list, search = {}, (find:GetText() or ""):lower()
        local candidates = Candidates()
        for _, entry in ipairs(candidates or {}) do
            if entry.chance > 0 and not data.capstones[entry.id] and not data.known[entry.id]
                    and (search == "" or SpellName(entry.id):lower():find(search, 1, true)) then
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
            row.ability = data.abilities[entry.id]
            row.icon:SetTexture(SpellIcon(entry.id))
            row.name:SetText(SpellName(entry.id))
            row.right:SetText(string.format("%.1f%%", entry.chance * 100))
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
            targetEmpty.Set("", search ~= "" and "No ability a reroll can give matches." or "A reroll can't give "
                .. "you anything right now.", search ~= "" and "Only one you don't know yet, for your level and "
                .. "what you know." or nil)
        else
            targetEmpty:Hide()
        end
        targets.choice:SetText(state.target and SpellName(state.target) or "")
    end

    local function RefreshBottom()
        local eyes = Eyes()
        local max = math.max(1, math.min(state.max, MAX_TARGETED))
        eyesLabel:SetText((max == 1 and "Eye" or "Eyes") .. "  |cff9a8a78(you have " .. eyes .. ")|r")
        local p = state.target and ChanceOf(state.target)
        local spend = math.min(max, eyes)
        if not state.slot or not state.target then
            chance:SetText("Pick one of yours on the left and the ability you want on the right.")
        elseif not p then
            chance:SetText("")
        else
            local within = 1 - (1 - p) ^ spend
            chance:SetText(string.format("About %.1f%% a try (each try's odds are its own: they change with what "
                .. "you know). Within %d %s: about %.0f%%.", p * 100, spend, spend == 1 and "Eye" or "Eyes",
                within * 100))
        end
        local ready = state.slot and state.target and eyes > 0
        SetLabel(start, "Start  (up to " .. math.max(1, math.min(max, eyes)) .. " " .. (math.min(max, eyes) == 1
            and "Eye" or "Eyes") .. ")")
        Enable(start, ready and true or false)
    end

    function dialog.Refresh()
        if not dialog:IsShown() then
            return
        end
        if state.slot and (not data.known[state.slot] or Protected(0, state.slot)) then
            state.slot = nil
        end
        if state.target and data.known[state.target] then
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

    -- slot: an ability of yours to reroll (first rank), or nil to choose in the dialog.
    function UI.OpenTargeted(slot)
        if not RerollsOpen() then
            Notice("Rerolls open once your abilities lock at level " .. data.lockLevel .. ".")
            return
        elseif SpecProtected() then
            Notice("Your specialization is protected: unprotect it first (Specializations).")
            return
        elseif Eyes() < 1 then
            NoEyes()
            return
        end
        state.slot = slot
        state.target = nil
        view.offsets.targetSlots, view.offsets.targetList = 0, 0
        find:SetText("")
        maxEdit:SetText(tostring(math.min(10, Eyes())))
        state.max = math.min(10, Eyes())
        dialog:Show()
        UI.Send("ODDS")
        dialog.Refresh()
    end

    function UI.TargetedSent()
        dialog:Hide()
    end

    -- The odds came (Odds.lua).
    function UI.OnAbilityOdds()
        dialog.Refresh()
    end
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
        view.spec = UI.FirstSpec(view.class)
    end
    if view.page == "build" and UI.Picking() and not next(data.known) then
        view.page = "codex"              -- a new Hero choosing a kit starts in the Codex
    end
    W.RefreshHeader()
    W.RefreshRail()
    for name, page in pairs(pages) do
        if name == view.page then
            page:Show()
            page.Refresh()
        else
            page:Hide()
        end
    end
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
