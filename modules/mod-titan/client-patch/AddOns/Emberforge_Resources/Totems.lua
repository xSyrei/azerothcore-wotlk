-- The Hero's totem bar. The client shows its own totem bar (the multi-cast bar) to Shamans only, so a Hero who
-- learned Call of the Elements (or the Ancestors, the Spirits) had no way to choose what it drops. This bar does
-- what Blizzard's does: the Call, its four totems (Earth, Fire, Water, Air) and Totemic Recall.
--
--   Left-click a totem: drop it. Right-click it: choose its totem (out of combat). An empty one: the Call drops
--   your best totem of that element. The arrows: the next Call (each keeps its own four). Shift-drag: move it.
--
-- The server (src/totem_bar.cpp, prefix EFTB) sends the Calls known, Totemic Recall, the best rank of every totem
-- by element and the 12 slots, and keeps the slots where the Calls read them.

local PREFIX = "EFTB"
local ELEMENTS = { "Earth", "Fire", "Water", "Air" }
local ELEMENT_COLORS = { { 0.55, 0.35, 0.15 }, { 0.9, 0.3, 0.1 }, { 0.2, 0.5, 0.9 }, { 0.6, 0.8, 0.9 } }
local SIZE, GAP = 30, 4

local state = { calls = {}, recall = 0, totems = { {}, {}, {}, {} }, slots = {}, page = 1 }
EmberforgeTotems = state -- for the tests and /dump

local bar = CreateFrame("Frame", "EmberforgeTotemBar", UIParent)
bar:SetSize(SIZE * 8 + GAP * 9, SIZE + GAP * 2)
bar:SetMovable(true)
bar:SetClampedToScreen(true)
bar:EnableMouse(true)
bar:RegisterForDrag("LeftButton")
bar:Hide()

local function Send(message)
    SendAddonMessage(PREFIX, message, "WHISPER", UnitName("player"))
end

local function SpellName(id)
    return id and id > 0 and GetSpellInfo(id) or nil
end

local function SpellIcon(id)
    if not id or id == 0 then
        return nil
    end
    local _, _, icon = GetSpellInfo(id)
    return icon
end

local function Notice(text)
    DEFAULT_CHAT_FRAME:AddMessage("|cffff7f1fEmberforge:|r " .. text)
end

-- Buttons: secure (their spell is set out of combat only), with the action button art.
local function MakeButton(name, parent)
    local button = CreateFrame("CheckButton", name, parent, "SecureActionButtonTemplate, ActionButtonTemplate")
    button:SetSize(SIZE, SIZE)
    button:RegisterForClicks("AnyUp")
    button:SetChecked(false)
    button.icon = _G[name .. "Icon"]
    button.cooldown = _G[name .. "Cooldown"]
    local normal = button:GetNormalTexture()
    if normal then
        normal:SetSize(SIZE * 1.8, SIZE * 1.8)
    end
    button:SetScript("OnLeave", function() GameTooltip:Hide() end)
    return button
end

local function ShowSpellTooltip(owner, id, extra)
    GameTooltip:SetOwner(owner, "ANCHOR_TOP")
    if id and id > 0 then
        GameTooltip:SetHyperlink("spell:" .. id)
    end
    if extra then
        GameTooltip:AddLine(extra, 0.6, 0.8, 1, true)
    end
    GameTooltip:Show()
end

local callButton = MakeButton("EmberforgeTotemBarCall", bar)
local recallButton = MakeButton("EmberforgeTotemBarRecall", bar)
local slotButtons = {}
for element = 1, 4 do
    slotButtons[element] = MakeButton("EmberforgeTotemBarSlot" .. element, bar)
    slotButtons[element].element = element
end

local function Arrow(name, text)
    local arrow = CreateFrame("Button", name, bar)
    arrow:SetSize(14, SIZE)
    arrow:SetNormalFontObject("GameFontNormalLarge")
    arrow:SetHighlightFontObject("GameFontHighlightLarge")
    arrow:SetText(text)
    return arrow
end
local prevArrow, nextArrow = Arrow("EmberforgeTotemBarPrev", "<"), Arrow("EmberforgeTotemBarNext", ">")

-- The picker: the element's totems above its slot, and a clear button.
local picker = CreateFrame("Frame", "EmberforgeTotemPicker", bar)
picker:SetFrameStrata("DIALOG")
picker:Hide()
local pickerButtons = {}

local function SlotIndex(element)
    return (state.page - 1) * 4 + element
end

-- The slot's totem: the one chosen, if still known (the server keeps it at the best rank it was chosen at).
local function SlotSpell(element)
    local id = state.slots[SlotIndex(element)] or 0
    return id > 0 and SpellName(id) and id or 0
end

local function CurrentCall()
    return state.calls[state.page]
end

local function Layout()
    local x = GAP
    local function place(widget, width)
        widget:ClearAllPoints()
        widget:SetPoint("LEFT", bar, "LEFT", x, 0)
        x = x + (width or SIZE) + GAP
    end
    local paged = #state.calls > 1
    if paged then
        place(prevArrow, 14)
    end
    place(callButton)
    for element = 1, 4 do
        place(slotButtons[element])
    end
    if paged then
        place(nextArrow, 14)
    end
    if state.recall > 0 then
        place(recallButton)
    end
    bar:SetWidth(x)
end

local pendingUpdate = false

local function UpdateCooldown(button, id)
    local name = SpellName(id)
    if name and button.cooldown then
        local start, duration, enabled = GetSpellCooldown(name)
        if start and duration and enabled == 1 and duration > 1.5 then
            button.cooldown:SetCooldown(start, duration)
        else
            button.cooldown:Hide()
        end
    elseif button.cooldown then
        button.cooldown:Hide()
    end
end

local function UpdateCooldowns()
    UpdateCooldown(callButton, CurrentCall())
    UpdateCooldown(recallButton, state.recall)
    for element = 1, 4 do
        UpdateCooldown(slotButtons[element], SlotSpell(element))
    end
end

-- Icons and the secure spells; the bar shown while a Call is known. Out of combat only (the buttons are secure).
local function Update()
    if InCombatLockdown() then
        pendingUpdate = true
        return
    end
    pendingUpdate = false
    if #state.calls == 0 then
        picker:Hide()
        bar:Hide()
        return
    end
    if state.page > #state.calls then
        state.page = 1
    end
    local call = CurrentCall()
    callButton.icon:SetTexture(SpellIcon(call))
    callButton:SetAttribute("type1", "spell")
    callButton:SetAttribute("spell1", SpellName(call))

    for element = 1, 4 do
        local button, id = slotButtons[element], SlotSpell(element)
        local color = ELEMENT_COLORS[element]
        if id > 0 then
            button.icon:SetTexture(SpellIcon(id))
            button.icon:SetVertexColor(1, 1, 1)
            button:SetAttribute("type1", "spell")
            button:SetAttribute("spell1", SpellName(id))
        else
            button.icon:SetTexture("Interface\\Buttons\\UI-Quickslot2")
            button.icon:SetVertexColor(color[1], color[2], color[3])
            button:SetAttribute("type1", nil)
            button:SetAttribute("spell1", nil)
        end
    end

    if state.recall > 0 then
        recallButton.icon:SetTexture(SpellIcon(state.recall))
        recallButton:SetAttribute("type1", "spell")
        recallButton:SetAttribute("spell1", SpellName(state.recall))
        recallButton:Show()
    else
        recallButton:Hide()
    end
    for _, arrow in ipairs({ prevArrow, nextArrow }) do
        if #state.calls > 1 then
            arrow:Show()
        else
            arrow:Hide()
        end
    end
    Layout()
    UpdateCooldowns()
    bar:Show()
end
state.Update = Update

local function OpenPicker(element)
    if InCombatLockdown() then
        Notice("You can't change your totems in combat.")
        return
    end
    local totems = state.totems[element]
    local count = #totems + 1
    picker:SetSize(SIZE + GAP * 2, count * (SIZE + GAP) + GAP)
    picker:ClearAllPoints()
    picker:SetPoint("BOTTOM", slotButtons[element], "TOP", 0, GAP)
    for i = 1, math.max(count, #pickerButtons) do
        local button = pickerButtons[i]
        if not button and i <= count then
            button = CreateFrame("Button", "EmberforgeTotemPickerButton" .. i, picker)
            button:SetSize(SIZE, SIZE)
            button.icon = button:CreateTexture(nil, "ARTWORK")
            button.icon:SetAllPoints()
            button:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square", "ADD")
            button:SetScript("OnLeave", function() GameTooltip:Hide() end)
            pickerButtons[i] = button
        end
        if button then
            if i <= count then
                local id = totems[i] or 0 -- the last: empty
                button:ClearAllPoints()
                button:SetPoint("BOTTOM", picker, "BOTTOM", 0, GAP + (i - 1) * (SIZE + GAP))
                if id > 0 then
                    button.icon:SetTexture(SpellIcon(id))
                    button.icon:SetVertexColor(1, 1, 1)
                else
                    local color = ELEMENT_COLORS[element]
                    button.icon:SetTexture("Interface\\Buttons\\UI-GroupLoot-Pass-Up")
                    button.icon:SetVertexColor(color[1], color[2], color[3])
                end
                button:SetScript("OnEnter", function(self)
                    ShowSpellTooltip(self, id, id == 0 and ("Empty: the Call drops your best " ..
                        ELEMENTS[element] .. " totem.") or nil)
                end)
                button:SetScript("OnClick", function()
                    picker:Hide()
                    if InCombatLockdown() then
                        Notice("You can't change your totems in combat.")
                        return
                    end
                    Send("SET," .. (SlotIndex(element) - 1) .. "," .. id)
                end)
                button:Show()
            else
                button:Hide()
            end
        end
    end
    picker.element = element
    picker:Show()
end
state.OpenPicker = OpenPicker

for element = 1, 4 do
    local button = slotButtons[element]
    button:SetScript("PostClick", function(self, mouse)
        self:SetChecked(false)
        if mouse == "RightButton" then
            if picker:IsShown() and picker.element == element then
                picker:Hide()
            else
                OpenPicker(element)
            end
        end
    end)
    button:SetScript("OnEnter", function(self)
        local id = SlotSpell(element)
        ShowSpellTooltip(self, id, (id == 0 and ("Empty: the Call drops your best " .. ELEMENTS[element] ..
            " totem.\n") or "") .. "Right-click to choose its totem.")
    end)
end
callButton:SetScript("PostClick", function(self) self:SetChecked(false) end)
recallButton:SetScript("PostClick", function(self) self:SetChecked(false) end)
callButton:SetScript("OnEnter", function(self)
    ShowSpellTooltip(self, CurrentCall(), #state.calls > 1 and "The arrows: your other Calls." or nil)
end)
recallButton:SetScript("OnEnter", function(self) ShowSpellTooltip(self, state.recall) end)

local function Turn(step)
    if InCombatLockdown() then
        Notice("You can't change Calls in combat.")
        return
    end
    picker:Hide()
    state.page = (state.page - 1 + step) % #state.calls + 1
    EmberforgeResourcesDB = EmberforgeResourcesDB or {}
    EmberforgeResourcesDB.totemPage = state.page
    Update()
end
prevArrow:SetScript("OnClick", function() Turn(-1) end)
nextArrow:SetScript("OnClick", function() Turn(1) end)

bar:SetScript("OnDragStart", function(self)
    if IsShiftKeyDown() and not InCombatLockdown() then
        self:StartMoving()
    end
end)
bar:SetScript("OnDragStop", function(self)
    self:StopMovingOrSizing()
    local point, _, relative, x, y = self:GetPoint()
    EmberforgeResourcesDB = EmberforgeResourcesDB or {}
    EmberforgeResourcesDB.totemBar = { point, relative, x, y }
end)

local function Place()
    if InCombatLockdown() then
        return
    end
    local saved = EmberforgeResourcesDB and EmberforgeResourcesDB.totemBar
    bar:ClearAllPoints()
    if saved then
        bar:SetPoint(saved[1], UIParent, saved[2], saved[3], saved[4])
    else
        bar:SetPoint("BOTTOM", UIParent, "BOTTOM", -120, 132) -- over the main bar's left, as Blizzard's
    end
end

local function Numbers(text)
    local list = {}
    for value in string.gmatch(text or "", "[^,]+") do
        list[#list + 1] = tonumber(value) or 0
    end
    return list
end

-- The server's answers (src/totem_bar.cpp). The slots come last: the bar is drawn then.
local function OnMessage(message)
    local kind, rest = message:match("^(%a),?(.*)$")
    if kind == "C" then
        state.calls = Numbers(rest)
    elseif kind == "R" then
        state.recall = tonumber(rest) or 0
    elseif kind == "T" then
        local list = Numbers(rest)
        local element = table.remove(list, 1)
        if element and element >= 0 and element < 4 then
            state.totems[element + 1] = list
        end
    elseif kind == "A" then
        state.slots = Numbers(rest)
        if picker:IsShown() then
            picker:Hide()
        end
        Update()
    end
end
state.OnMessage = OnMessage

-- Asked again a second after the spells change (a rune or reroll teaches several at once).
local askAt
local function AskSoon()
    askAt = GetTime() + 1
end
bar.asker = CreateFrame("Frame")
bar.asker:SetScript("OnUpdate", function()
    if askAt and GetTime() >= askAt then
        askAt = nil
        Send("LIST")
    end
end)

local events = CreateFrame("Frame")
state.events = events
events:RegisterEvent("PLAYER_ENTERING_WORLD")
events:RegisterEvent("SPELLS_CHANGED")
events:RegisterEvent("LEARNED_SPELL_IN_TAB")
events:RegisterEvent("CHAT_MSG_ADDON")
events:RegisterEvent("PLAYER_REGEN_ENABLED")
events:RegisterEvent("PLAYER_REGEN_DISABLED")
events:RegisterEvent("SPELL_UPDATE_COOLDOWN")
events:SetScript("OnEvent", function(_, event, prefix, message, _, sender)
    if event == "CHAT_MSG_ADDON" then
        if prefix == PREFIX and sender == UnitName("player") then
            OnMessage(message)
        end
    elseif event == "PLAYER_ENTERING_WORLD" then
        EmberforgeResourcesDB = EmberforgeResourcesDB or {}
        state.page = EmberforgeResourcesDB.totemPage or 1
        Place()
        Send("LIST")
    elseif event == "SPELLS_CHANGED" or event == "LEARNED_SPELL_IN_TAB" then
        AskSoon()
    elseif event == "PLAYER_REGEN_DISABLED" then
        picker:Hide()
    elseif event == "PLAYER_REGEN_ENABLED" then
        if pendingUpdate then
            Update()
        end
    elseif event == "SPELL_UPDATE_COOLDOWN" then
        if bar:IsShown() then
            UpdateCooldowns()
        end
    end
end)
