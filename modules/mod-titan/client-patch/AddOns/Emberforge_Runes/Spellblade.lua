-- The Spellblade's Bind Spell School window (src/runes.cpp, addon whispers with prefix EFRN).
--
-- Bind Spell School cast, the server sends "SB,open,twin,main,off" (the Bound Spells, their ranks known, 0 none),
-- then the spells the Hero may bind in pieces ("SBL,id:school,...": an addon message holds 255 characters) and
-- "SBE". The window shows them by school; a click picks the main hand's Bound Spell, and with Twin Bind a right click
-- the off hand's (another spell). Bind sends "BIND,main[,off]". /spellblade asks for the list ("BINDLIST") and opens
-- it: before the first bind it takes a pick anytime, after it only while Bind Spell School's window is open.

local PREFIX = "EFRN"
local SCHOOLS = {
    [0] = { name = "Fire", color = { 1, 0.45, 0.15 } },
    [1] = { name = "Frost", color = { 0.45, 0.75, 1 } },
    [2] = { name = "Arcane", color = { 0.85, 0.5, 1 } },
    [3] = { name = "Nature", color = { 0.35, 0.95, 0.4 } },
    [4] = { name = "Shadow", color = { 0.6, 0.35, 0.85 } },
    [5] = { name = "Holy", color = { 1, 0.9, 0.45 } },
}
local COLUMNS, SIZE, GAP = 8, 36, 6

local bind = { open = false, twin = false, bound = { 0, 0 }, pick = { 0, 0 }, spells = {}, incoming = nil,
    show = false }

local function Send(message)
    if SendAddonMessage and UnitName then
        SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
    end
end

local function Split(text, sep)
    local out = {}
    for piece in (text .. sep):gmatch("(.-)" .. sep:gsub("%p", "%%%0")) do
        out[#out + 1] = piece
    end
    return out
end

local function Size(region, width, height)
    region:SetWidth(width)
    region:SetHeight(height)
end

local function SpellName(id)
    local name = GetSpellInfo and GetSpellInfo(id)
    return name or ("Spell " .. id)
end

local function SpellIcon(id)
    local _, _, icon = GetSpellInfo(id)
    return icon or "Interface\\Icons\\INV_Misc_QuestionMark"
end

-- The list, by school and then by name.
local function Sort(spells)
    table.sort(spells, function(a, b)
        if a.school ~= b.school then
            return a.school < b.school
        end
        return SpellName(a.id) < SpellName(b.id)
    end)
end

local frame, buttons, hands, bindButton, hint

local function PickOf(hand)
    return bind.pick[hand] ~= 0 and bind.pick[hand] or bind.bound[hand]
end

local function Refresh()
    if not frame then
        return
    end
    local rows = math.max(1, math.ceil(#bind.spells / COLUMNS))
    frame:SetHeight(150 + rows * (SIZE + GAP))
    for i, spell in ipairs(bind.spells) do
        local button = buttons[i]
        if not button then
            button = CreateFrame("Button", nil, frame)
            Size(button, SIZE, SIZE)
            button.icon = button:CreateTexture(nil, "ARTWORK")
            button.icon:SetAllPoints()
            button.border = button:CreateTexture(nil, "OVERLAY")
            button.border:SetTexture("Interface\\Buttons\\UI-ActionButton-Border")
            button.border:SetBlendMode("ADD")
            button.border:SetPoint("CENTER")
            Size(button.border, SIZE * 1.8, SIZE * 1.8)
            button.mark = button:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
            button.mark:SetPoint("BOTTOMRIGHT", -1, 1)
            button:RegisterForClicks("LeftButtonUp", "RightButtonUp")
            button:SetScript("OnClick", function(self, mouse)
                local hand = (mouse == "RightButton" and bind.twin) and 2 or 1
                local other = hand == 1 and 2 or 1
                bind.pick[hand] = self.spell
                if PickOf(other) == self.spell then
                    bind.pick[other] = 0
                    if other == 2 then
                        bind.bound[2] = 0
                    end
                end
                Refresh()
            end)
            button:SetScript("OnEnter", function(self)
                GameTooltip:SetOwner(self, "ANCHOR_RIGHT")
                GameTooltip:SetHyperlink("spell:" .. self.spell)
                GameTooltip:AddLine(bind.twin and "Left click: main hand. Right click: off hand." or
                    "Click to choose.", 0.5, 0.8, 1)
                GameTooltip:Show()
            end)
            button:SetScript("OnLeave", function()
                GameTooltip:Hide()
            end)
            buttons[i] = button
        end
        local row, column = math.floor((i - 1) / COLUMNS), (i - 1) % COLUMNS
        button:SetPoint("TOPLEFT", 20 + column * (SIZE + GAP), -88 - row * (SIZE + GAP))
        button.spell = spell.id
        button.icon:SetTexture(SpellIcon(spell.id))
        local color = SCHOOLS[spell.school] and SCHOOLS[spell.school].color or { 1, 1, 1 }
        button.border:SetVertexColor(color[1], color[2], color[3])
        local main, off = PickOf(1) == spell.id, bind.twin and PickOf(2) == spell.id
        button.border:SetAlpha((main or off) and 1 or 0.35)
        button.mark:SetText(main and "M" or off and "O" or "")
        button:Show()
    end
    for i = #bind.spells + 1, #buttons do
        buttons[i]:Hide()
    end
    for hand = 1, 2 do
        local id = PickOf(hand)
        local slot = hands[hand]
        if hand == 1 or bind.twin then
            slot:Show()
        else
            slot:Hide()
        end
        slot.icon:SetTexture(id ~= 0 and SpellIcon(id) or "Interface\\Icons\\INV_Misc_QuestionMark")
        local school
        for _, spell in ipairs(bind.spells) do
            if spell.id == id then
                school = SCHOOLS[spell.school]
            end
        end
        slot.text:SetText((hand == 1 and "Main hand: " or "Off hand: ")
            .. (id ~= 0 and SpellName(id) .. (school and (" (" .. school.name .. ")") or "") or "none"))
    end
    local changed = bind.pick[1] ~= 0 or bind.pick[2] ~= 0
    local ready = PickOf(1) ~= 0 and (not bind.twin or PickOf(2) ~= 0)
    if ready and (changed or bind.bound[1] == 0) and (bind.open or bind.bound[1] == 0) then
        bindButton:Enable()
    else
        bindButton:Disable()
    end
    hint:SetText(#bind.spells == 0 and "You know no damage spell your blade can take." or
        (bind.open or bind.bound[1] == 0) and "Choose the spell your blade carries." or
        "Cast Bind Spell School to change your Bound Spell.")
end

local function Build()
    frame = CreateFrame("Frame", "EmberforgeSpellbladeBind", UIParent)
    Size(frame, 20 * 2 + COLUMNS * (SIZE + GAP) - GAP, 200)
    frame:SetPoint("CENTER", 0, 80)
    frame:SetFrameStrata("DIALOG")
    frame:SetBackdrop({ bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
        edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border", tile = true, tileSize = 32, edgeSize = 32,
        insets = { left = 11, right = 12, top = 12, bottom = 11 } })
    frame:EnableMouse(true)
    frame:SetMovable(true)
    frame:RegisterForDrag("LeftButton")
    frame:SetScript("OnDragStart", frame.StartMoving)
    frame:SetScript("OnDragStop", frame.StopMovingOrSizing)
    frame:Hide()
    tinsert(UISpecialFrames, "EmberforgeSpellbladeBind")
    local title = frame:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("TOP", 0, -18)
    title:SetText("Bind Spell School")
    local close = CreateFrame("Button", nil, frame, "UIPanelCloseButton")
    close:SetPoint("TOPRIGHT", -4, -4)
    hint = frame:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    hint:SetPoint("TOP", 0, -42)
    hands = {}
    for hand = 1, 2 do
        local slot = CreateFrame("Frame", nil, frame)
        Size(slot, 220, 22)
        slot:SetPoint("TOPLEFT", 20 + (hand - 1) * 170, -60)
        slot.icon = slot:CreateTexture(nil, "ARTWORK")
        Size(slot.icon, 20, 20)
        slot.icon:SetPoint("LEFT")
        slot.text = slot:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        slot.text:SetPoint("LEFT", slot.icon, "RIGHT", 4, 0)
        slot.text:SetWidth(140)
        slot.text:SetJustifyH("LEFT")
        hands[hand] = slot
    end
    bindButton = CreateFrame("Button", nil, frame, "UIPanelButtonTemplate")
    Size(bindButton, 120, 24)
    bindButton:SetPoint("BOTTOM", 0, 18)
    bindButton:SetText("Bind")
    bindButton:SetScript("OnClick", function()
        local main, off = PickOf(1), bind.twin and PickOf(2) or 0
        Send("BIND," .. main .. (off ~= 0 and ("," .. off) or ""))
        frame:Hide()
    end)
    buttons = {}
end

local function OnMessage(message)
    local parts = Split(message, ",")
    local kind = parts[1]
    if kind == "SB" then
        bind.open, bind.twin = parts[2] == "1", parts[3] == "1"
        bind.bound = { tonumber(parts[4]) or 0, tonumber(parts[5]) or 0 }
        bind.incoming = {}
        if bind.open then
            bind.show = true
        end
    elseif kind == "SBL" and bind.incoming then
        for i = 2, #parts do
            local id, school = parts[i]:match("^(%d+):(%d+)$")
            if id then
                bind.incoming[#bind.incoming + 1] = { id = tonumber(id), school = tonumber(school) }
            end
        end
    elseif kind == "SBE" and bind.incoming then
        bind.spells, bind.incoming = bind.incoming, nil
        bind.pick = { 0, 0 }
        Sort(bind.spells)
        if not frame then
            Build()
        end
        if bind.show then
            bind.show = false
            frame:Show()
        end
        Refresh()
    end
end

local events = CreateFrame("Frame")
events:RegisterEvent("CHAT_MSG_ADDON")
events:SetScript("OnEvent", function(_, _, prefix, message, channel, sender)
    if prefix == PREFIX and channel == "WHISPER" and sender == UnitName("player") and message
        and message:sub(1, 2) == "SB" then
        OnMessage(message)
    end
end)

SLASH_EMBERFORGESPELLBLADE1 = "/spellblade"
SlashCmdList.EMBERFORGESPELLBLADE = function()
    bind.show = true
    Send("BINDLIST")
end

-- For the tests.
EmberforgeSpellbladeDebug = { OnMessage = OnMessage, bind = bind, Refresh = Refresh,
    Frame = function() return frame end }
