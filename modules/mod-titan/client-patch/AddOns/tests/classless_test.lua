-- Offline test for Emberforge_Classless: loads the addon against a mocked WoW 3.3.5 API and plays a
-- session the way the server drives it (see src/classless.cpp). Run: lua5.1 classless_test.lua
local ADDON = (arg and arg[1]) or "../Emberforge_Classless/Emberforge_Classless.lua"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- Mock widgets: any method is a no-op unless defined below; state the test reads is recorded.
local Widget = {}
Widget.__index = function(self, key)
    local method = rawget(Widget, key)
    if method then
        return method
    end
    -- Unknown methods (capitalized, like WoW's) do nothing; unknown fields are nil.
    if type(key) == "string" and key:match("^[A-Z]") then
        return function() end
    end
end
local function NewWidget(name)
    local widget = setmetatable({ shown = true, scripts = {}, text = "" }, Widget)
    if name then
        _G[name] = widget
    end
    return widget
end
function Widget:CreateTexture() return NewWidget() end
function Widget:CreateFontString() return NewWidget() end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:GetScript(event) return self.scripts[event] end
function Widget:GetFrameLevel()
    return self.level or 1
end
function Widget:SetFrameLevel(level)
    self.level = level
end
function Widget:Show()
    local wasShown = self.shown
    self.shown = true
    if not wasShown and self.scripts.OnShow then
        self.scripts.OnShow(self)
    end
end
function Widget:Hide() self.shown = false end
function Widget:IsShown() return self.shown end
function Widget:SetText(text) self.text = text end
function Widget:GetText() return self.text end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetTexCoord(...) self.coords = { ... } end
function Widget:SetVertexColor(...) self.vertex = { ... } end
function Widget:SetAlpha(alpha) self.alpha = alpha end
function Widget:SetTextColor(r, g, b) self.color = { r, g, b } end
function Widget:SetDesaturated(desaturated) self.desaturated = desaturated end
function Widget:Enable() self.enabled = true end
function Widget:Disable() self.enabled = false end
function Widget:GetChecked() return self.checked end
function Widget:IsOwned(owner) return self.owner == owner end
function Widget:SetOwner(owner) self.owner = owner end
function Widget:SetHyperlink(link) self.link = link end
function Widget:Click() self.scripts.OnClick(self, "LeftButton") end

UIParent = NewWidget("UIParent")
function CreateFrame(_, name, _, template)
    local widget = NewWidget(name)
    if name and template == "UICheckButtonTemplate" then
        NewWidget(name .. "Text")
    end
    return widget
end

local sent, popup, bindings = {}, nil, {}
local playerLevel = 1
UISpecialFrames, StaticPopupDialogs, SlashCmdList = {}, {}, {}
RAID_CLASS_COLORS = { MAGE = { r = 0.41, g = 0.8, b = 0.94 } }
local sounds = {}
function PlaySound(name) sounds[#sounds + 1] = name end
ALL, ACCEPT, CANCEL, OKAY = "All", "Accept", "Cancel", "Okay"
CLASS_ICON_TCOORDS = setmetatable({}, { __index = function() return { 0, 0.25, 0, 0.25 } end })
GameTooltip = NewWidget("GameTooltip")
GameTooltip.lines = {}
function GameTooltip:AddLine(text, r, g, b) self.lines[#self.lines + 1] = { text = text, r = r, g = g, b = b } end
function GameTooltip:SetOwner(owner) self.owner, self.lines = owner, {} end
Minimap = NewWidget("Minimap")
function Minimap:GetCenter() return 100, 100 end
function Minimap:GetEffectiveScale() return 1 end
function GetCursorPosition() return 100, 180 end
function Widget:GetEffectiveScale() return 1 end
function Widget:GetStringHeight() return 14 end
function GetBindingKey(action) for key, bound in pairs(bindings) do if bound == action then return key end end end
function SetBinding(key, action) bindings[key] = action end
function SaveBindings() end
function GetCurrentBindingSet() return 1 end
function SendAddonMessage(prefix, message, channel, target) sent[#sent + 1] = { prefix, message, channel, target } end
function UnitName() return "Tester" end
function UnitLevel() return playerLevel end
-- A Hero: the Paladin's class id, renamed on the client.
local playerClass, inCombat = "PALADIN", false
function UnitClass() return "Hero", playerClass end
function UnitAffectingCombat() return inCombat end
function GameTooltip:AddDoubleLine(left, right) self.lines[#self.lines + 1] = { text = left .. ": " .. right } end
local SPELLS = {
    [133] = "Fireball", [116] = "Frostbolt", [78] = "Heroic Strike", [772] = "Rend", [5176] = "Wrath",
    [11069] = "Improved Fireball", [12338] = "Improved Fireball", [11078] = "Improved Fire Blast",
    [16462] = "Deflection", [11071] = "Frostbite", [90101] = "Chaos Strike", [90120] = "Shear", [90121] = "Soul Cleave",
    [2098] = "Eviscerate", [1752] = "Sinister Strike", [53] = "Backstab",
}
function GetSpellInfo(id) return SPELLS[id], "", "Interface\\Icons\\Spell_" .. id end
-- As the client's: a spell id below 1 is a usage error.
function IsSpellKnown(id)
    if type(id) ~= "number" or id < 1 then
        error("Usage: IsSpellKnown(spellID[, isPet])")
    end
    return false
end
-- As the client's: by id, or by name (the rank known).
function GetSpellLink(id) return "[" .. (SPELLS[id] or (type(id) == "string" and id) or "?") .. "]" end
local modified, inserted, picked = false, {}, {}
function IsModifiedClick() return modified end
function ChatEdit_InsertLink(link) inserted[#inserted + 1] = link end
-- The spellbook: Fireball and a passive Improved Fireball (a talent the client lists there as passive).
BOOKTYPE_SPELL = "spell"
local SPELLBOOK = { "Fireball", "Improved Fireball" }
function GetSpellName(slot) return SPELLBOOK[slot] end
function IsPassiveSpell(slot) return SPELLBOOK[slot] == "Improved Fireball" end
function PickupSpell(slot, book) picked[#picked + 1] = { slot, book } end
function StaticPopup_Show(which, text, _, data) popup = { which = which, text = text, data = data } end
local offsets = {}
function FauxScrollFrame_SetOffset(frame, offset) offsets[frame] = offset end
function FauxScrollFrame_GetOffset(frame) return offsets[frame] or 0 end
function FauxScrollFrame_Update() end
function FauxScrollFrame_OnVerticalScroll(_, _, _, update) update() end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
-- Hooks on the game's own functions and frames (the Talents and stance bar buttons, buffs).
hooks = {}
function hooksecurefunc(target, name, hook)
    if type(target) == "string" then
        target, name, hook = _G, target, name
    end
    hooks[name] = hook
end
-- Hooked scripts are kept apart (the test reaches the addon through its own OnShow).
function Widget:HookScript(event, handler)
    self.hooked = self.hooked or {}
    self.hooked[event] = handler
end
function Widget:SetButtonState(state) self.buttonState = state end
function Widget:SetPoint() end
function Widget:ClearAllPoints() end
function Widget:GetID() return self.id or 1 end
TalentMicroButton = NewWidget("TalentMicroButton")
AchievementMicroButton = NewWidget("AchievementMicroButton")
for index = 1, 10 do
    NewWidget("ShapeshiftButton" .. index).id = index
end
auras = {}              -- the player's buffs: { name, spell id }
forms = {}              -- the stance bar: { name, active }
function UnitBuff(_, index)
    local aura = auras[index]
    if aura then
        return aura[1], nil, nil, nil, nil, nil, nil, nil, nil, nil, aura[2]
    end
end
UnitAura = UnitBuff
function UnitIsUnit(a, b) return a == b end
function GetNumShapeshiftForms() return #forms end
function GetShapeshiftFormInfo(index)
    local form = forms[index]
    return nil, form and form[1], form and form[2]
end
tinsert, tremove = table.insert, table.remove
function strsplit(sep, text, limit)
    local parts, start = {}, 1
    while true do
        if limit and #parts == limit - 1 then
            parts[#parts + 1] = text:sub(start)
            break
        end
        local i = text:find(sep, start, true)
        if not i then
            parts[#parts + 1] = text:sub(start)
            break
        end
        parts[#parts + 1] = text:sub(start, i - 1)
        start = i + 1
    end
    return unpack(parts)
end

dofile(ADDON)
local frame = EmberforgeClassless
local function event(name, ...) frame.scripts.OnEvent(frame, name, ...) end
local function server(message) event("CHAT_MSG_ADDON", "EFCL", message, "WHISPER", "Tester") end
local function lastSent() return sent[#sent] and sent[#sent][2] end

-- The addon keeps its widgets local; reach them through the upvalues of its functions.
local function upvalues(fn)
    local values, i = {}, 1
    while true do
        local name, value = debug.getupvalue(fn, i)
        if not name then
            break
        end
        values[name] = value
        i = i + 1
    end
    return values
end
local function shownCells(cells)
    local names = {}
    for _, cell in ipairs(cells) do
        if cell.shown and cell.ability then names[#names + 1] = cell.name.text end
    end
    return table.concat(names, ",")
end

-- First login: N is bound to the window and the minimap button is placed.
event("PLAYER_LOGIN")
check(bindings.N == "EMBERFORGE_CLASSLESS_TOGGLE", "first login binds N to the Classless window")
check(EmberforgeClasslessDB and EmberforgeClasslessDB.boundKey, "the binding is remembered per character")
bindings.N = "TOGGLETALENTS"
EmberforgeClasslessDB.boundKey = true
event("PLAYER_LOGIN")
check(bindings.N == "TOGGLETALENTS", "a player's own N binding is not taken back later")

-- The window starts hidden and asks for the list the first time it opens.
check(not frame:IsShown(), "window starts hidden")
SlashCmdList.EMBERFORGECLASSLESS("")
check(frame:IsShown(), "/classless opens the window")
check(lastSent() == "LIST" and sent[1][1] == "EFCL" and sent[1][3] == "WHISPER" and sent[1][4] == "Tester",
    "opening asks the server for the list (addon whisper to self)")

-- The server answers: spec skill lines, abilities, talent trees, known spells, talents and state.
server("B")
server("T,8,6,Fire")
server("T,8,8,Arcane")
server("T,8,16,Frost")
server("T,1,26,Arms")
server("T,12,2000,Havoc")
server("A,8.6.1.133;8.16.4.116;1.26.1.78;1.26.4.772;11.574.1.5176;12.2000.1.90101")
server("U,8,0,81")
server("U,8,1,41")
server("U,8,2,61")
server("N,41.34.0.1.11069+12338.0.0;41.36.0.2.11078.0.0;61.38.0.0.16462.0.0;61.39.1.0.11071.38.1")
server("E")
server("K0")
server("KE")
server("R0")
server("R,34:1")
server("RE")
server("S,4,0,9")

-- No role yet: the role picker asks for one, with each role's stat priority.
local picker = EmberforgeRolePicker
check(picker.shown, "a Hero with no role is shown the role picker")
for _, card in pairs(picker.cards) do
    check(card.choose ~= nil, "each role card has a choose button")
end
check(picker.cards[1].choose.label.text == "Play Melee" and picker.cards[4].choose.label.text == "Play Tank",
    "the cards are Melee, Ranged, Healer and Tank")
picker.cards[4].choose:Click()
check(lastSent() == "ROLE,4", "choosing Tank sends ROLE,4")
server("S,4,0,9,4")
check(not picker.shown, "the picker closes once the server confirms the role")
server("S,4,0,9,0")
check(picker.shown, "it comes back while the role is unset")
server("S,4,0,9,4")
inCombat = true
server("S,4,0,9,0")
check(not picker.shown, "not in combat")
inCombat = false
picker.scripts.OnEvent(picker, "PLAYER_REGEN_ENABLED")
check(picker.shown, "it asks once combat ends")
picker.later:Click()
check(not picker.shown, "Decide later puts it away")
server("S,4,0,9,0")
check(not picker.shown, "and it stays away for the session")
local refresh = upvalues(frame.scripts.OnShow).Refresh
local up = upvalues(refresh)
local grid = upvalues(up.RefreshGrid)
local classRow = upvalues(up.RefreshClassRow)
local specs = upvalues(up.RefreshSpecs)
local tree = upvalues(up.RefreshTree)
local list = upvalues(up.RefreshList)
local stat = upvalues(up.RefreshStatus)

local mageButton, yourButton, druidButton
for _, button in ipairs(classRow.classButtons) do
    if button.id == 8 then mageButton = button end
    if button.id == 11 then druidButton = button end
    if button.id == 0 then yourButton = button end
end
local function shownTabs(tabs)
    local names = {}
    for _, button in ipairs(tabs) do
        if button.shown then names[#names + 1] = button.text end
    end
    return table.concat(names, ",")
end
check(#classRow.classButtons == 13 and yourButton.label.text == "Abilities", "class row has Abilities + 12 classes")
local demonHunterButton, monkButton
for _, button in ipairs(classRow.classButtons) do
    if button.id == 12 then demonHunterButton = button end
    if button.id == 10 then monkButton = button end
end
check(demonHunterButton and demonHunterButton.label.text == "Demon Hunter" and monkButton.label.text == "Monk",
    "Demon Hunter and Monk join the class row")
check(stat.status.text:find("choose 4 more abilities", 1, true) ~= nil, "status shows 4 picks left")

-- Mage opens on its first tree (Arcane, no abilities here); tabs are the three trees.
mageButton:Click()
check(shownTabs(specs.specButtons) == "Arcane,Fire,Frost", "Mage spec tabs: Arcane, Fire, Frost (no General)")
check(shownCells(grid.cells) == "", "Arcane lists no abilities here")

-- Fire: Fire abilities only, and the Fire talent tree with its background and owned rank.
specs.specButtons[2]:Click()
check(shownCells(grid.cells) == "Fireball", "Fire spec lists only Fire abilities")
check(grid.cells[1].icon.desaturated and grid.cells[1].sub.text == "Click to choose",
    "unknown Fireball is greyed and pickable at level 1")
check(tree.treeTitle.text == "Fire  |cffffffff1 talent|r", "tree title shows Fire and the talents held")
check(tree.backgrounds[1].texture == "Interface\\TalentFrame\\MageFire-TopLeft", "tree uses the Mage Fire background")
local improvedFireball = tree.talentButtons[0 * 4 + 1 + 1]
local improvedFireBlast = tree.talentButtons[0 * 4 + 2 + 1]
check(improvedFireball.shown and improvedFireball.rank.text == 1 and not improvedFireball.icon.desaturated,
    "Improved Fireball sits at row 1 col 2, rank 1, in color")
check(improvedFireBlast.shown and improvedFireBlast.rank.text == 0 and improvedFireBlast.icon.desaturated,
    "Improved Fire Blast is unowned and greyed")
local otherShown = 0
for index, button in ipairs(tree.talentButtons) do
    if button.shown and button ~= improvedFireball and button ~= improvedFireBlast then otherShown = otherShown + 1 end
end
check(otherShown == 0, "only Fire talents are on the Fire tree")
check(tree.branches.used == 0 and tree.arrowheads.used == 0, "no arrows on a tree without prerequisites")

-- Frost: Frostbolt, and Frostbite under Deflection with an unlit arrow (Deflection not owned).
specs.specButtons[3]:Click()
check(shownCells(grid.cells) == "Frostbolt", "Frost spec lists Frostbolt (Frost skill line)")
check(grid.cells[1].sub.text == "Level 4" and grid.cells[1].sub.color[2] < 0.5, "Frostbolt shows a red Level 4")
check(tree.talentButtons[1 * 4 + 0 + 1].shown, "Frostbite sits on row 2 of the Frost tree")
local arrow = tree.arrowheads[1]
check(tree.branches.used == 1 and tree.arrowheads.used == 1 and arrow.shown,
    "Deflection -> Frostbite draws one line and one arrowhead")
check(arrow.texture:find("ArrowDown", 1, true) and arrow.vertex[1] == 0.5 and tree.branches[1].texture == 0.5,
    "the down arrow is grey while unmet")
server("R,38:1")
check(tree.arrowheads[1].vertex[1] == 1 and tree.branches[1].texture == 1, "and gold once Deflection is owned")
server("R0")
server("R,34:1")
server("RE")

-- Picking: Frostbolt (level 4) is not pickable at level 1, Fireball is.
popup = nil
grid.cells[1]:Click()
check(popup == nil, "clicking an ability above your level does nothing")
specs.specButtons[2]:Click()
grid.cells[1]:Click()
check(popup and popup.which == "EMBERFORGE_CLASSLESS_PICK" and popup.data == 133, "clicking Fireball asks to confirm")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_PICK.OnAccept(nil, popup.data)
check(lastSent() == "PICK,133", "accepting sends PICK,133")
server("K0")
server("K,133")
server("KE")
server("S,3,0,9")
check(grid.cells[1].sub.text == "Known" and not grid.cells[1].icon.desaturated, "Fireball now shows as known")
check(list.listRows[1].shown and list.listRows[1].name.text == "Fireball" and not list.listRows[2].shown,
    "the Spells tab lists Fireball")

-- Learnable now: hides known and too-high abilities.
EmberforgeClasslessLearnable.checked = true
EmberforgeClasslessLearnable.scripts.OnClick(EmberforgeClasslessLearnable)
check(shownCells(grid.cells) == "", "learnable now hides known Fireball")
EmberforgeClasslessLearnable.checked = false
EmberforgeClasslessLearnable.scripts.OnClick(EmberforgeClasslessLearnable)

-- Demon Hunter and Monk: their own specs. The Demon Hunter's trees are on the warlock's art (no "no tree" note).
demonHunterButton:Click()
-- Only specs with something in them (abilities or a talent tree): here Havoc alone.
check(shownTabs(specs.specButtons) == "Havoc", "Demon Hunter specs: Havoc (Vengeance has nothing here)")
specs.specButtons[1]:Click()
check(shownCells(grid.cells) == "Chaos Strike", "Havoc lists the Demon Hunter's own Chaos Strike")
check(not tree.treeNote.shown and tree.backgrounds[1].texture == "Interface\\TalentFrame\\WarlockSummoning-TopLeft",
    "Havoc on the Demonology art, no note")
-- Vengeance while picking (Tome of Selection): Soul Cleave, a finisher, needs a combo point builder (its need group
-- starts with the 0 marker, which the client's IsSpellKnown refuses). The grid and the tree both follow the tab.
server("T,12,2001,Vengeance")
server("A,12.2001.1.90120;12.2001.1.90121.0/90120")
server("S,3,0,9")                                   -- the state again (3 picks left): the window refreshes
check(shownTabs(specs.specButtons) == "Havoc,Vengeance", "Vengeance shows once it has abilities")
specs.specButtons[2]:Click()
check(shownCells(grid.cells) == "Shear,Soul Cleave", "Vengeance lists Shear and Soul Cleave (no Havoc left over)")
check(tree.treeTitle.text == "Vengeance  |cffffffff0 talents|r", "the tree follows the tab: Vengeance")
specs.specButtons[1]:Click()
check(tree.treeTitle.text == "Havoc  |cffffffff0 talents|r", "and back to Havoc")
monkButton:Click()
check(shownTabs(specs.specButtons) == "", "Monk: no spec tabs while none has anything")
check(grid.empty.text == "No abilities here.", "Monk has no abilities yet")

-- Abilities outside the three trees get a General tab (Wrath's skill line has no tree here).
druidButton:Click()
check(shownTabs(specs.specButtons) == "General" and specs.specButtons[4].selected ~= false,
    "Druid: only General has abilities here, and opens on it")
specs.specButtons[4]:Click()
check(shownCells(grid.cells) == "Wrath"
    and tree.backgrounds[1].texture == "Interface\\TalentFrame\\DruidBalance-TopLeft",
    "General lists Wrath and keeps the last tree shown")

-- Search covers every class.
EmberforgeClasslessSearch.text = "r"
EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)
check(shownCells(grid.cells) == "Chaos Strike,Fireball,Heroic Strike,Shear,Wrath,Frostbolt,Rend",
    "search 'r' finds abilities of every class")
check(shownTabs(specs.specButtons) == "", "spec tabs hide while searching")
EmberforgeClasslessSearch.text = "fire blast"
EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)
check(tree.treeTitle.text == "Matching Talents  |cffffffff1|r"
    and tree.talentRows[1].name.text == "Improved Fire Blast  0/1",
    "search finds talents too, ones not held among them (0 ranks)")
EmberforgeClasslessSearch.text = ""
EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)

-- Right panel tabs: talents with ranks, then specs with points; a spec opens its tree.
specs.listTabs[2]:Click()
check(list.listRows[1].talent and list.listRows[1].name.text:find("Improved Fireball", 1, true) == 1,
    "Talents tab lists Improved Fireball")
-- Specializations (prefix EFSP): the Specs tab lists the Hero's four; right-click for options.
local function specServer(message) event("CHAT_MSG_ADDON", "EFSP", message, "WHISPER", "Tester") end
specServer("P,0,3")
specServer("S,0,1,0,1,0,,Specialization I")
specServer("S,1,1,0,0,0,Spell_Fire_Fire,Fire Build")
specServer("S,2,0,0,0,25000,,Specialization III")
specServer("S,3,0,0,0,50000,,Specialization IV")
specServer("L0")
specServer("L,1.34")
specServer("PE")
specs.listTabs[3]:Click()
check(list.listRows[1].mySpec == 0 and list.listRows[1].name.text:find("Specialization I|r\n|cff8dff8aActive", 1, true),
    "Specs tab lists Specialization I, active")
check(list.listRows[2].name.text:find("Fire Build", 1, true) and list.listRows[2].icon.texture
    == "Interface\\Icons\\Spell_Fire_Fire", "a spec's own name and icon")
check(list.listRows[3].name.text:find("25,000 Emberspark", 1, true), "Specialization III is for sale")
list.listRows[2].scripts.OnClick(list.listRows[2], "RightButton")
local options = EmberforgeClasslessOptions
check(options:IsShown() and options.buttons[1].label.text:find("reach level 60 first", 1, true),
    "below the level cap the other specializations cannot be activated")
options:Hide()
specServer("P,0,3,1")
list.listRows[2].scripts.OnClick(list.listRows[2], "RightButton")
check(options:IsShown() and options.buttons[1].label.text == "Activate" and options.buttons[2].label.text == "Lock",
    "right-click a spec: Activate, Lock")
options.buttons[1]:Click()
check(sent[#sent][1] == "EFSP" and lastSent() == "ACTIVATE,1" and not options:IsShown(), "Activate asks the server")
list.listRows[2].iconButton:Click()
check(EmberforgeClasslessSpecIcon:IsShown() and EmberforgeClasslessSpecName.text == "Fire Build",
    "the icon opens the picker with the name")
EmberforgeClasslessSpecIcon:Hide()
check(list.listRows[2].gear.shown, "a spec row shows the gear on its icon")
list.listRows[2].gear:Click()
check(options:IsShown() and options.buttons[1].label.text == "Activate", "the gear opens the spec's options")
options:Hide()
specs.listTabs[2]:Click()
check(list.listRows[1].lock.shown, "a locked talent shows its padlock")
list.listRows[1].scripts.OnClick(list.listRows[1], "RightButton")
check(options.buttons[1].label.text == "Unlock" and options.buttons[2].label.text == "Cancel",
    "a locked talent: no reroll, Unlock")
options.buttons[1]:Click()
check(lastSent() == "LOCKENTRY,1,34,0", "Unlock asks the server")
specs.listTabs[1]:Click()
list.listRows[1].scripts.OnClick(list.listRows[1], "RightButton")
check(options.buttons[1].label.text:find("Unlearn", 1, true) == 1, "before the kit locks: Unlearn, free")
options.buttons[1]:Click()
check(lastSent() == "UNLEARN,133", "Unlearn goes to the server")
server("S,0,1,9")
list.listRows[1].scripts.OnClick(list.listRows[1], "RightButton")
check(options.buttons[1].label.text:find("Reroll", 1, true) == 1, "an ability: Reroll first")
options.buttons[1]:Click()
check(popup and popup.which == "EMBERFORGE_CLASSLESS_REROLL", "Reroll asks first")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_REROLL.OnAccept(nil, popup.data)
check(lastSent() == "REROLL,0,133", "the reroll goes to the server")

-- Abilities (your build): known abilities in the grid, owned talents in the tree panel.
yourButton:Click()
check(shownCells(grid.cells) == "Fireball" and grid.cells[1].sub.text == "Mage", "Abilities lists known abilities")
check(tree.treeTitle.text == "Your Talents  |cffffffff1|r" and tree.talentRows[1].shown
    and tree.talentRows[1].name.text == "Improved Fireball  1/2", "Abilities lists owned talents with ranks")

-- Dragging and linking: a known ability drags from its spellbook slot; a passive talent places nothing.
grid.cells[1].scripts.OnDragStart(grid.cells[1])
check(#picked == 1 and picked[1][1] == 1 and picked[1][2] == "spell", "dragging Fireball picks up its spellbook slot")
tree.talentRows[1].scripts.OnDragStart(tree.talentRows[1])
check(#picked == 1, "a passive talent has nothing to drag")
grid.cells[1].scripts.OnEnter(grid.cells[1])
check(GameTooltip.lines[#GameTooltip.lines].text == "Drag to your action bars. Shift-click to link.",
    "the tooltip says Fireball can be dragged and linked")
modified = true
grid.cells[1]:Click()
check(inserted[1] == "[Fireball]", "shift-click links an ability")
tree.talentRows[1]:Click()
check(inserted[2] == "|cff4e96f7|Htalent:34:0|h[Improved Fireball]|h|r", "shift-click links a talent at its rank")
modified = false

-- Wildcard roll: the die bursts, the reel lands on the prize, the die re-forms and everything fades.
local reveal = EmberforgeClasslessReveal
local before = #sent
server("G,133,133")
server("H,34,12338,2")
check(reveal.shown and reveal.spinning, "a level-up ability starts the roll")
local spin = upvalues(reveal.scripts.OnUpdate)
local card = upvalues(spin.Land)
check(card.revealName.text == "", "nothing is named while it spins")
check(card.slots[card.WINNER_SLOT].icon.texture == "Interface\\Icons\\Spell_133", "the prize waits in the winning slot")
reveal.scripts.OnUpdate(reveal, 1)
check(reveal.spinning and card.revealName.text == "", "one second in it is still rolling")
reveal.scripts.OnUpdate(reveal, 10)
check(not reveal.spinning and card.revealName.text == "Fireball" and card.revealNote.text == "Mage  -  Fire",
    "then lands on Fireball (Mage, Fire)")
check(card.burst.shown and not card.skip.shown, "the light burst plays")
check(GameTooltip.link == "spell:133" and GameTooltip:IsOwned(reveal), "the spell's tooltip sits beside the track")
local finale = upvalues(upvalues(reveal.scripts.OnUpdate).RebuildDie)
reveal.scripts.OnUpdate(reveal, 1.5)
check(finale.shards[1].shown and not finale.die.shown, "after the reveal the shards gather")
reveal.scripts.OnUpdate(reveal, 0.6)
check(finale.die.shown and not finale.shards[1].shown, "and re-form the die")
reveal.scripts.OnUpdate(reveal, 1)
check(not finale.die.shown and upvalues(reveal.scripts.OnUpdate).bar.alpha == 0,
    "which fades away with the track closed")
check(not GameTooltip:IsOwned(reveal) or not GameTooltip.shown, "the tooltip goes as the rest fades")
reveal.scripts.OnUpdate(reveal, 0.8)
check(#sent == before, "nothing is asked of the player or sent to the server")

-- The queued talent roll follows on its own; Skip lands it at once.
check(reveal.shown and reveal.spinning, "the queued talent roll starts by itself")
card.skip.scripts.OnClick(card.skip)
reveal.scripts.OnUpdate(reveal, 0.01)
check(card.revealName.text == "Improved Fireball" and card.revealNote.text == "Mage  -  Fire  -  Rank 2/2",
    "Skip lands the talent roll on the rank won")
reveal.scripts.OnUpdate(reveal, 4)
check(not reveal.shown, "and once it fades the roll is gone")

-- Instant rolls: "/cl instant" or the window's check box; the roll opens on the prize.
local chat = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) chat[#chat + 1] = text end }
SlashCmdList.EMBERFORGECLASSLESS("instant")
check(EmberforgeClasslessDB.instantRolls and chat[#chat]:find("instant Wildcard rolls on", 1, true) ~= nil,
    "/cl instant turns instant rolls on")
server("G,116,116")
check(reveal.shown and reveal.spinning and not card.skip.shown, "an instant roll needs no Skip")
reveal.scripts.OnUpdate(reveal, 0.3)
check(reveal.spinning, "the die still bursts first")
reveal.scripts.OnUpdate(reveal, 0.25)
check(not reveal.spinning and card.revealName.text == "Frostbolt", "and the prize is out in half a second")
for _ = 1, 30 do
    if reveal.scripts.OnUpdate then reveal.scripts.OnUpdate(reveal, 0.1) end
end
check(not reveal.shown, "the whole instant roll is over in under four seconds")
EmberforgeClasslessInstant.checked = false
EmberforgeClasslessInstant.scripts.OnClick(EmberforgeClasslessInstant)
check(EmberforgeClasslessDB.instantRolls == false, "the window's check box turns them off again")

-- Lock at level 9.
playerLevel = 9
server("S,0,1,9,1")
check(stat.status.text == "", "no tome hints once the kit is locked (and a role chosen)")
mageButton:Click()
specs.specButtons[3]:Click()
popup = nil
grid.cells[1]:Click()
check(grid.cells[1].ability and popup == nil, "no picking once locked (Frostbolt at level 9)")

-- The server can open the window (the Tome of Selection does); N and the minimap toggle it.
frame:Hide()
server("O")
check(frame:IsShown(), "server message O opens the window")
EmberforgeClassless_Toggle()
check(not frame:IsShown(), "the N binding's toggle closes it")
EmberforgeClasslessMinimapButton.scripts.OnClick(EmberforgeClasslessMinimapButton)
check(frame:IsShown(), "the minimap button opens it")

-- The game's Talents button and key open the window.
frame:Hide()
ToggleTalentFrame()
check(frame:IsShown(), "the Talents key opens the Classless window")
frame.hooked.OnShow()
check(TalentMicroButton.buttonState == "PUSHED" and TalentMicroButton.shown, "the Talents button shows it open")

-- Leaving a stance: casting it again while it is up (action button, spellbook, stance bar), or right-clicking its
-- buff, asks the server; another class's forms too (the Paladin client's stance bar never lists them).
-- A warrior's stance has no buff (its aura is hidden): casting one always asks, and the server decides whether the
-- Hero was already in it.
auras = { { "Arcane Intellect", 1459 }, { "Arcane Intellect", 1459 }, { "Cat Form", 768 } }
forms = { { "Battle Stance", true }, { "Defensive Stance", false } }
before = #sent
local buff = NewWidget()
buff.unit, buff.id = "player", 2
hooks.BuffButton_OnClick(buff)
check(#sent == before, "an ordinary buff is left to the game")
hooks.CastSpellByName("Battle Stance")
check(lastSent() == "CANCEL,2457", "casting a stance (no buff to find) asks the server to leave it")
hooks.CancelUnitBuff("player", 3)
check(lastSent() == "CANCEL,768", "cancelling a form's buff asks to leave it")
before = #sent
ShapeshiftButton2.hooked.OnClick(ShapeshiftButton2)
check(#sent == before, "clicking another stance is the game's (it switches)")
ShapeshiftButton1.hooked.OnClick(ShapeshiftButton1)
check(lastSent() == "CANCEL,2457", "clicking the lit stance button asks to leave it")
actions = { [5] = { "spell", 12, "spell", 768 }, [6] = { "spell", 13, "spell", 71 } }
function GetActionInfo(slot) return unpack(actions[slot] or {}) end
SPELLS[768], SPELLS[71] = SPELLS[768] or "Cat Form", SPELLS[71] or "Defensive Stance"
hooks.UseAction(5)
check(lastSent() == "CANCEL,768", "pressing an action button of the form it is in leaves it")
hooks.UseAction(6)
check(lastSent() == "CANCEL,71", "pressing another stance's button asks too (the server sees it just entered)")
hooks.CastSpellByName("Battle Stance()")
check(lastSent() == "CANCEL,2457", "casting the stance by name while in it leaves it")

-- A finisher needs a combo point builder: the server leads that group with a 0, and the tooltip names it in a line
-- of its own (not every builder), red until one is known.
server("A,4.38.1.2098.0/1752/53")
EmberforgeClasslessSearch.text = "Eviscerate"
EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)
local eviscerate = grid.cells[1]
eviscerate.scripts.OnEnter(eviscerate)
local needLine
for _, line in ipairs(GameTooltip.lines) do
    if line.text:find("^Requires") then
        needLine = line
    end
end
check(needLine and needLine.text == "Requires an ability that awards combo points" and needLine.r == 1,
    "a finisher's tooltip asks for an ability that awards combo points, in red")
EmberforgeClasslessSearch.text = ""
EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)

-- Poisons needs any other Rogue ability: the server sends the group as c4 (not every Rogue ability), the tooltip
-- says "Requires a Rogue ability", red until one is known, then grey.
SPELLS[90610] = "Poisons"
server("A,4.253.20.90610.c4")
local function poisonsNeed()
    EmberforgeClasslessSearch.text = "Poisons"
    EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)
    local cell = grid.cells[1]
    cell.scripts.OnEnter(cell)
    for _, line in ipairs(GameTooltip.lines) do
        if line.text:find("^Requires") then
            return line
        end
    end
end
local poisonsLine = poisonsNeed()
check(poisonsLine and poisonsLine.text == "Requires a Rogue ability" and poisonsLine.r == 1,
    "Poisons asks for a Rogue ability, in red while none is known")
server("K,2098")
poisonsLine = poisonsNeed()
check(poisonsLine and poisonsLine.r ~= 1, "a known Rogue ability meets it")
server("K0")
server("KE")
EmberforgeClasslessSearch.text = ""
EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)

-- A talent learned as an ability (the server's Q list: Crusader Strike, Mortal Strike...) is lit on its tree but is
-- not one of the Hero's talents: the Talents list and the points leave it out.
local ownedTalents = upvalues(up.RefreshList).OwnedTalents
local before = #ownedTalents()
server("R,34:1")
server("Q,133.34.0")
check(#ownedTalents() == before - 1, "a talent learned as an ability leaves the Talents list")

-- Other addons' messages are ignored.
before = #sent
event("CHAT_MSG_ADDON", "OTHER", "O", "WHISPER", "Someone")
check(#sent == before, "messages with another prefix are ignored")

-- The roll odds panel (Odds.lua): asked for when it shows, the server's odds listed likeliest first.
local clock = 1000
GetTime = GetTime or function() return clock end
Widget.GetHeight = Widget.GetHeight or function() return 500 end
dofile(ADDON:gsub("Emberforge_Classless%.lua$", "Odds.lua"))
local odds = EmberforgeClasslessOdds
check(odds and odds.panel and odds.toggle, "the odds panel loads")
specs.listTabs[1]:Click()      -- on Spells (the Talents key above opened the window on Talents): ability odds
frame:Hide()
odds.Update()
before = #sent
frame:Show()
odds.panel.shown = false
odds.panel:Show()
check(lastSent() == "ODDS", "showing the panel asks for the odds")
odds.OnMessage("W0,3,3,70,0,1,0")
odds.OnMessage("W,133.450.612345.30.2.3;116.300.300000")
odds.OnMessage("W,5176.29.87655.5.0.12")
check(#odds.list == 0, "odds wait for the end of the list")
odds.OnMessage("WE")
check(#odds.list == 3 and odds.list[1].id == 133 and math.abs(odds.list[1].chance - 0.612345) < 1e-9,
    "the odds listed in the server's order")
check(odds.list[1].weight == 4.5 and odds.list[1].buildsOn and odds.list[1].resource and not odds.list[1].utility,
    "weight and factors read")
check(odds.list[3].utility and odds.list[3].cooldown and odds.list[3].role == 5, "utility and cooldown bits")
check(odds.summary.healOnly == 70 and odds.summary.noCooldown and odds.summary.role == 3, "the roll's summary")
local factors = odds.Factors(odds.list[1])
check(#factors == 4 and factors[1][2] == "x3" and factors[2][2] == "x1.5" and factors[3][2] == "x1.2"
    and factors[4][2] == "x1.15", "a weight's factors: role, builds on, school, resource")
local rowsUp = upvalues(odds.Refresh).rows
check(rowsUp[1].chance.text == "61.2%" and rowsUp[1].name.text == "Fireball" and rowsUp[3].chance.text == "8.77%",
    "rows show the chance")
check(rowsUp[1].info.text:find("weight 4.50") ~= nil, "rows show the weight")
check(not rowsUp[4].shown, "unused rows hidden")
local notesUp = upvalues(odds.Refresh).notes
check(notesUp.text:find("Healer") and notesUp.text:find("70%%") and notesUp.text:find("Two cooldowns"),
    "the notes explain the roll")
before = #sent
odds.OnMessage("KE")
check(#sent == before and odds.askAt ~= nil, "a change asks again a moment later")
odds.askAt = 0
odds.panel.scripts.OnUpdate(odds.panel)
check(lastSent() == "ODDS" and not odds.askAt, "and then asks")
odds.toggle:Click()
check(not odds.panel.shown and EmberforgeClasslessDB.hideOdds, "the button hides the panel, remembered")
odds.toggle:Click()
check(odds.panel.shown and not EmberforgeClasslessDB.hideOdds, "and shows it again")

-- The Talents tab: the panel shows the next talent roll's odds instead.
specs.listTabs[2]:Click()
check(odds.mode == "talents" and lastSent() == "TODDS" and #odds.list == 0, "the Talents tab asks for talent odds")
odds.OnMessage("WT0,1,40,25,0,0,30,70")
odds.OnMessage("WT,12834.3.1200.180000.3.1;16462.5.100.20000.1.0")
odds.OnMessage("WT,16929.3.100.150000.2.4")
odds.OnMessage("WE")
check(#odds.list == 0, "a stray ability list's end is not taken for the talents")
odds.OnMessage("WTE")
check(#odds.list == 3 and odds.list[1].id == 12834 and odds.list[1].kind == 3 and odds.list[1].speed
    and odds.list[1].rank == 3 and odds.list[1].weight == 12 and math.abs(odds.list[1].chance - 0.18) < 1e-9,
    "the talent odds listed with their kind, rank and weight")
check(odds.list[3].bear and not odds.list[3].healing and odds.list[2].kind == 1, "talent bits: bear tank's own")
factors = odds.Factors(odds.list[1])
check(#factors == 2 and factors[1][2] == "x4" and factors[2][2] == "x3", "a talent's weight: its ability's own, quick")
check(rowsUp[1].chance.text == "18.0%" and rowsUp[1].info.text:find("yours") and rowsUp[2].info.text:find("role"),
    "talent rows show the chance and the pool")
check(notesUp.text:find("Bear Form: 30%%") and notesUp.text:find("70%% improve what you know %(40%)")
    and notesUp.text:find("30%% suit your role %(25%)"), "the notes explain the talent roll")
check(upvalues(odds.Refresh).subtitle.text == "Your next talent roll", "the subtitle names the talent roll")
before = #sent
odds.OnMessage("RE")
check(#sent == before and odds.askAt ~= nil, "a talent change asks again a moment later")
odds.askAt = 0
odds.panel.scripts.OnUpdate(odds.panel)
check(lastSent() == "TODDS", "and asks for the talents again")
specs.listTabs[1]:Click()
check(odds.mode == "spells" and lastSent() == "ODDS", "back on Spells: the ability odds again")

print(failures == 0 and "\nAll checks passed" or ("\n" .. failures .. " check(s) failed"))
os.exit(failures == 0 and 0 or 1)
