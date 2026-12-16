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
    local widget = setmetatable({ shown = true, scripts = {}, text = "", name = name }, Widget)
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
local function RunHooks(self, event)
    for _, hook in ipairs(self.hookList and self.hookList[event] or {}) do
        hook(self)
    end
end
function Widget:Show()
    local wasShown = self.shown
    self.shown = true
    if not wasShown then
        if self.scripts.OnShow then
            self.scripts.OnShow(self)
        end
        RunHooks(self, "OnShow")
    end
end
function Widget:Hide()
    local wasShown = self.shown
    self.shown = false
    if wasShown then
        if self.scripts.OnHide then
            self.scripts.OnHide(self)
        end
        RunHooks(self, "OnHide")
    end
end
function Widget:SetWidth(width) self.width = width end
function Widget:GetWidth() return self.width end
function Widget:SetHeight(height) self.height = height end
function Widget:SetBackdrop(backdrop) self.backdrop = backdrop end
function Widget:SetBackdropColor(...) self.backdropColor = { ... } end
function Widget:SetBackdropBorderColor(...) self.backdropBorder = { ... } end
function Widget:GetName() return self.name end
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

tinsert, tremove = table.insert, table.remove
UIParent = NewWidget("UIParent")
local errors = {}
UIErrorsFrame = { AddMessage = function(_, text) errors[#errors + 1] = text end }
local chat = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) chat[#chat + 1] = text end }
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
-- Hooked scripts run after the script (Show and Hide); hooked[event] runs them all.
function Widget:HookScript(event, handler)
    self.hookList = self.hookList or {}
    self.hookList[event] = self.hookList[event] or {}
    tinsert(self.hookList[event], handler)
    self.hooked = self.hooked or {}
    local widget = self
    self.hooked[event] = function() RunHooks(widget, event) end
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
dofile(ADDON:gsub("Emberforge_Classless%.lua$", "Window.lua"))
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
-- The names on a pool's cards shown (abilities or talents).
local function shown(pool)
    local names = {}
    for index = 1, pool.used do
        local card = pool[index]
        if card.shown and (card.ability or card.talent) then names[#names + 1] = card.name.text end
    end
    return table.concat(names, ",")
end
local function cardOf(pool, name)
    for index = 1, pool.used do
        if pool[index].shown and pool[index].name.text == name then return pool[index] end
    end
end
local function special(name)
    for _, value in ipairs(UISpecialFrames) do
        if value == name then return true end
    end
    return false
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

local UI = EmberforgeClasslessUI
local W = UI.W
local view = UI.view
local build, codex = W.build, W.codex
local function specServer(message) event("CHAT_MSG_ADDON", "EFSP", message, "WHISPER", "Tester") end
local function classButton(name)
    for index, class in ipairs(UI.CLASSES) do
        if class.name == name then return codex.classes[index] end
    end
end
local function shownTabs()
    local names = {}
    for index = 1, 3 do
        local tab = codex.treeTabs[index]
        if tab.shown then names[#names + 1] = tab.label.text end
    end
    return table.concat(names, ",")
end
local function captions()
    local names = {}
    for index = 1, codex.groups.used do
        if codex.groups[index].shown then names[#names + 1] = codex.groups[index].text:match("^(%a+)") end
    end
    return table.concat(names, ",")
end
local function typeSearch(text)
    EmberforgeClasslessSearch.text = text
    EmberforgeClasslessSearch.scripts.OnTextChanged(EmberforgeClasslessSearch)
end
local function treeButton(tree, talentId)
    for index = 1, tree.buttons.used do
        local button = tree.buttons[index]
        if button.shown and button.talent and button.talent.id == talentId then return button end
    end
end

-- One screen: your abilities, your talents and the Codex side by side; the Codex's twelve classes in a row.
check(build.abilities.shown and build.talents.shown and codex.pane.shown,
    "your abilities, your talents and the Codex show at once")
check(codex.pane.title.text == "Codex" and build.abilities.title.text == "Abilities"
    and build.talents.title.text == "Talents", "each column has its heading")
check(#codex.classes == 12 and classButton("Demon Hunter") and classButton("Monk"),
    "the Codex has the twelve classes, Demon Hunter and Monk among them")
check(W.status.text:find("choose 4 more abilities", 1, true) ~= nil, "the Codex shows 4 picks left")
check(special("EmberforgeClassless"), "Escape closes the window when nothing is over it")

-- Mage: its abilities tree by tree (Fire, Frost; Arcane has none here).
classButton("Mage"):Click()
check(view.class == 8 and codex.name.text == "Mage" and codex.classes[5].ring.shown,
    "a class's icon opens it in the Codex")
check(shown(codex.rows) == "Fireball,Frostbolt" and captions() == "Fire,Frost",
    "Mage lists its abilities under their trees")
check(codex.summary.text:find("You know 0 of its 2 abilities", 1, true) ~= nil, "the class's summary")
check(cardOf(codex.rows, "Fireball").icon.desaturated and cardOf(codex.rows, "Fireball").meta.text == "Choose",
    "unknown Fireball is greyed and can be chosen at level 1")
check(cardOf(codex.rows, "Frostbolt").meta.text == "Lv 4", "Frostbolt: Lv 4")

-- Talents: a tab per tree; the Fire tree on its art with the rank held.
codex.treesButton:Click()
check(view.codexMode == "trees" and shownTabs() == "Arcane,Fire,Frost" and not codex.filters[1].shown,
    "Talents: a tab per tree, no ability filters")
codex.treeTabs[2]:Click()
check(codex.tree.backgrounds[1].texture == "Interface\\TalentFrame\\MageFire-TopLeft"
    and codex.points.text == "1 talent of yours", "the Fire tree on its art, with your talents counted")
local improvedFireball, improvedFireBlast = treeButton(codex.tree, 34), treeButton(codex.tree, 36)
check(improvedFireball and improvedFireball.rank.text == 1 and improvedFireball.badge.shown
    and not improvedFireball.icon.desaturated, "Improved Fireball: rank 1, in color")
check(improvedFireBlast and improvedFireBlast.icon.desaturated and not improvedFireBlast.badge.shown,
    "Improved Fire Blast is not held: dimmed, no rank badge")
check(codex.tree.buttons.used == 2, "only Fire talents are on the Fire tree")
check(codex.tree.lines.used == 0 and codex.tree.heads.used == 0, "no arrows on a tree without prerequisites")

-- Frost: Frostbite under Deflection with an unlit arrow.
codex.treeTabs[3]:Click()
check(treeButton(codex.tree, 39) ~= nil, "Frostbite is on the Frost tree")
local arrow = codex.tree.heads[1]
check(codex.tree.lines.used == 1 and codex.tree.heads.used == 1 and arrow.shown,
    "Deflection -> Frostbite draws one line and one arrowhead")
check(arrow.texture:find("ArrowDown", 1, true) and arrow.vertex[1] == 0.5, "the arrow is grey while unmet")
server("R,38:1")
check(codex.tree.heads[1].vertex[1] == 1, "and gold once Deflection is held")
server("R0")
server("R,34:1")
server("RE")

-- Picking: Frostbolt (level 4) can't be chosen at level 1; Fireball can.
codex.abilitiesButton:Click()
check(view.codexMode == "abilities" and codex.filters[1].shown and not codex.tree.shown, "back to the abilities")
popup = nil
cardOf(codex.rows, "Frostbolt"):Click()
check(popup == nil, "clicking an ability above your level does nothing")
cardOf(codex.rows, "Fireball"):Click()
check(popup and popup.which == "EMBERFORGE_CLASSLESS_PICK" and popup.data == 133, "clicking Fireball asks to confirm")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_PICK.OnAccept(nil, popup.data)
check(lastSent() == "PICK,133", "accepting sends PICK,133")
server("K0")
server("K,133")
server("KE")
server("S,3,0,9")
local fireballRow = cardOf(codex.rows, "Fireball")
check(fireballRow.meta.text == "Known" and not fireballRow.icon.desaturated, "Fireball now shows as known")
check(not fireballRow.die.shown, "the Codex has no reroll buttons")

-- The filters: Learnable now leaves out the known Fireball; Known keeps it.
codex.filters[3]:Click()
check(shown(codex.rows) == "", "Learnable leaves out the known Fireball")
codex.filters[2]:Click()
check(shown(codex.rows) == "Fireball", "Known lists it")
codex.filters[1]:Click()

-- Demon Hunter and Monk: their own specs. The Demon Hunter's trees are on the warlock's art (no "no tree" note).
classButton("Demon Hunter"):Click()
check(shown(codex.rows) == "Chaos Strike" and captions() == "Havoc", "Havoc lists the Demon Hunter's own Chaos Strike")
codex.treesButton:Click()
check(shownTabs() == "Havoc", "Demon Hunter: Havoc (Vengeance has nothing here)")
check(not codex.tree.note.shown
    and codex.tree.backgrounds[1].texture == "Interface\\TalentFrame\\WarlockSummoning-TopLeft",
    "Havoc on the Demonology art, no note")
-- Vengeance while picking: Soul Cleave, a finisher, needs a combo point builder (its need group starts with the 0
-- marker, which the client's IsSpellKnown refuses).
server("T,12,2001,Vengeance")
server("A,12.2001.1.90120;12.2001.1.90121.0/90120")
server("S,3,0,9")
check(shownTabs() == "Havoc,Vengeance", "Vengeance shows once it has abilities")
codex.abilitiesButton:Click()
check(shown(codex.rows) == "Chaos Strike,Shear,Soul Cleave" and captions() == "Havoc,Vengeance",
    "the abilities of both trees, each under its own")
classButton("Monk"):Click()
check(codex.emptyList.line.text == "No abilities here yet.", "Monk: nothing yet")

-- Abilities outside the three trees go under General (Wrath's skill line has no tree here).
classButton("Druid"):Click()
check(shown(codex.rows) == "Wrath" and captions() == "General", "Druid: Wrath under General")

-- One search for all three columns: your own, and every class's in the Codex.
typeSearch("r")
check(shown(build.rows) == "Fireball", "the search narrows your abilities")
check(codex.name.text == "Every class" and shown(codex.rows):find("Chaos Strike,Fireball,Frostbolt,Heroic Strike,Rend,"
    .. "Shear,Wrath", 1, true) == 1, "and finds abilities of every class in the Codex")
check(not codex.classes[4].ring.shown and not codex.abilitiesButton.shown, "no class picked while searching")
typeSearch("fire blast")
local fireBlast = cardOf(codex.rows, "Improved Fire Blast")
check(fireBlast and fireBlast.meta.text == "Fire" and shown(build.talentRows) == "",
    "talents too, ones not held among them (and none of yours match)")
classButton("Mage"):Click()
check(view.search == "", "picking a class clears the search")

-- Your build: your abilities by class (or A-Z), your talents with rank and tree.
check(shown(build.rows) == "Fireball", "your abilities")
check(build.groups.used == 1 and build.groups[1].label.text:find("Mage", 1, true) == 1,
    "grouped by the class each comes from")
build.byName:Click()
check(build.groups.used == 0 and build.rows[1].meta.text == "Mage", "A-Z: no groups, the class beside each")
build.byClass:Click()
check(shown(build.talentRows) == "Improved Fireball" and build.talentRows[1].meta.text == "|cff8cf2731/2|r  Fire",
    "your talents with rank and tree")
typeSearch("zzz")
check(shown(build.rows) == "" and build.emptyAbilities.line.text:find("No ability of yours matches", 1, true) ~= nil,
    "the search narrows your own")
typeSearch("")

-- Specializations (prefix EFSP): a tab each over your build, Rename and Protect, "+" for the rest; the Eyes chip.
specServer("P,0,3")
specServer("S,0,1,0,1,0,,Specialization I")
specServer("S,1,1,0,0,0,Spell_Fire_Fire,Fire Build")
specServer("S,2,0,0,0,25000,,Specialization III")
specServer("S,3,0,0,0,50000,,Specialization IV")
specServer("L0")
specServer("L,1.34")
specServer("PE")
check(W.chips.eyes.value.text == "3", "the Eyes chip shows 3")
check(W.chips.role.value.text:find("Choose one", 1, true) ~= nil, "no role: the role chip asks for one")
check(W.specTabs.used == 1 and W.specTabs[1].name.text == "Specialization I"
    and W.specTabs[1].boxEdgeColor == UI.TAB_ON_EDGE, "a tab for the ready one, lit: it is active")
check(W.strip.more.shown, "\"+\" for the empty one and the ones to buy")
local protectedTalent = build.talentRows[1]
check(protectedTalent.badge.shown and protectedTalent.protected, "a protected talent wears the shield")
W.strip.more:Click()
check(W.specMenu.shown and not special("EmberforgeClassless"), "\"+\" opens a menu over the window")
check(W.specMenu.items[1].label.text == "Fire Build" and W.specMenu.items[1].disabled,
    "the empty one; below level 60 it can't be activated")
check(W.specMenu.notes[1].text:find("25,000 Emberspark", 1, true) ~= nil, "the next one to buy, with its price")
W.specMenu:Hide()
check(not special("EmberforgeClassless") and W.escapeLater.shown, "the window comes back to Escape a frame later")
W.escapeLater.scripts.OnUpdate(W.escapeLater)
check(special("EmberforgeClassless"), "then Escape closes it again")
specServer("P,0,3,1")
specServer("PE")
W.strip.more:Click()
check(not W.specMenu.items[1].disabled, "at level 60 it can")
W.specMenu.items[1]:Click()
check(sent[#sent][1] == "EFSP" and lastSent() == "ACTIVATE,1", "activating asks the server")
W.strip.rename:Click()
check(EmberforgeClasslessSpecIcon:IsShown() and EmberforgeClasslessSpecName.text == "Specialization I",
    "Rename opens the picker with the name")
check(not special("EmberforgeClassless"), "with the picker open, Escape leaves the window be")
EmberforgeClasslessSpecIcon:Hide()
W.strip.protect:Click()
check(lastSent() == "LOCK,0,1", "the strip's shield protects the active specialization")
W.chips.role:Click()
check(W.roleMenu.shown and W.roleMenu.items.used == 4, "the role menu lists the four roles")
W.roleMenu.items[4]:Click()
check(lastSent() == "ROLE,4" and not W.roleMenu.shown, "choosing Tank sends ROLE,4 and closes it")

-- On your rows: the shield (un)protects, the die unlearns before the kit locks and rerolls after.
protectedTalent = build.talentRows[1]
protectedTalent.shield:Click()
check(lastSent() == "LOCKENTRY,1,34,0", "the shield on a protected talent unprotects it")
popup = nil
protectedTalent.die:Click()
check(popup == nil and errors[#errors]:find("Unprotect it first", 1, true), "a protected one can't be rerolled")
local fireball = cardOf(build.rows, "Fireball")
check(fireball.die.icon.texture == "Interface\\Buttons\\UI-GroupLoot-Pass-Up", "before the kit locks: the X")
fireball.die:Click()
check(popup and popup.which == "EMBERFORGE_CLASSLESS_UNLEARN" and popup.data == 133, "the X asks to unlearn")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_UNLEARN.OnAccept(nil, popup.data)
check(lastSent() == "UNLEARN,133", "Unlearn goes to the server")
classButton("Druid"):Click()
fireball:Click()
check(view.selected["0.133"] and W.bar.frame.shown and W.bar.reroll.disabled and view.class == 8,
    "a click selects it (the bar shows) and the Codex opens its class; no rerolls before the kit locks")
check(fireball.boxEdgeColor == UI.TAB_ON_EDGE, "the selected row is lit")
W.bar.clear:Click()
check(not next(view.selected) and not W.bar.frame.shown, "Clear empties the selection")
server("S,0,1,9")
specServer("L0")
specServer("PE")
fireball = cardOf(build.rows, "Fireball")
check(fireball.die.icon.texture == "Interface\\AddOns\\Emberforge_Classless\\Art\\Reroll", "once locked: the die")
fireball.die:Click()
check(popup.which == "EMBERFORGE_CLASSLESS_REROLL" and popup.data.kind == 0 and popup.data.id == 133,
    "the die asks to reroll")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_REROLL.OnAccept(nil, popup.data)
check(lastSent() == "REROLL,0,133", "the reroll goes to the server")
build.talentRows[1].die:Click()
check(popup.which == "EMBERFORGE_CLASSLESS_REROLL_TALENT" and popup.data.kind == 1, "a talent's reroll")
specServer("P,0,0,1")
popup = nil
fireball.die:Click()
check(popup == nil and errors[#errors] == UI.NO_EYES, "no Eyes: it says where they come from")

-- Several at once: select, then the bar's Reroll (an Eye each, one confirmation).
specServer("P,0,3,1")
cardOf(build.rows, "Fireball"):Click()
build.talentRows[1]:Click()
check(view.selected["0.133"] and view.selected["1.34"], "clicking selects an ability and a talent")
check(view.codexMode == "trees" and view.class == 8 and view.spec == 2, "the talent opens its tree in the Codex")
check(W.bar.reroll.label.text == "Reroll  -  2 Eyes of Unlearning" and W.bar.targeted.disabled,
    "the bar counts the Eyes; Targeted wants one ability")
check(W.bar.frame.text.text:find("2 selected", 1, true) == 1, "and says what is selected")
check(not special("EmberforgeClassless"), "with a selection, Escape clears it first")
W.bar.reroll:Click()
check(popup.which == "EMBERFORGE_CLASSLESS_MULTI" and popup.data[1] == "MREROLL,0,133"
    and popup.data[2] == "MREROLL,1,34", "one confirmation for the lot")
before = #sent
StaticPopupDialogs.EMBERFORGE_CLASSLESS_MULTI.OnAccept(nil, popup.data)
check(#sent == before + 2 and sent[#sent - 1][2] == "MREROLL,0,133" and lastSent() == "MREROLL,1,34",
    "a message per kind")
check(not next(view.selected) and not W.bar.frame.shown, "and the selection clears")
specServer("P,0,1,1")
cardOf(build.rows, "Fireball"):Click()
build.talentRows[1]:Click()
popup = nil
W.bar.reroll:Click()
check(popup == nil and errors[#errors]:find("needs 2 Eyes of Unlearning; you have 1", 1, true),
    "too few Eyes: it says how many it needs")
W.bar.frame:Hide()
check(not next(view.selected), "Escape (the bar hides) clears the selection")
specServer("P,0,3,1")
cardOf(build.rows, "Fireball"):Click()
W.bar.protect:Click()
check(lastSent() == "LOCKENTRY,0,133,1", "the bar's Protect protects the selection")
W.bar.clear:Click()
classButton("Mage"):Click()
local tree = codex.treesButton:Click() or codex.tree
codex.treeTabs[2]:Click()
treeButton(codex.tree, 34):Click()
check(view.selected["1.34"] and view.class == 8 and treeButton(codex.tree, 34).mark.shown,
    "a talent of yours on a tree selects too, and is ringed")
W.bar.clear:Click()
codex.abilitiesButton:Click()

-- Dragging and linking: a known ability drags from its spellbook slot; a passive talent places nothing.
fireball = cardOf(build.rows, "Fireball")
fireball.scripts.OnDragStart(fireball)
check(#picked == 1 and picked[1][1] == 1 and picked[1][2] == "spell", "dragging Fireball picks up its spellbook slot")
build.talentRows[1].scripts.OnDragStart(build.talentRows[1])
check(#picked == 1, "a passive talent has nothing to drag")
fireball.scripts.OnEnter(fireball)
check(GameTooltip.lines[#GameTooltip.lines - 1].text == "Drag to your action bars. Shift-click to link."
    and GameTooltip.lines[#GameTooltip.lines].text:find("Click to select", 1, true) == 1,
    "the tooltip says Fireball can be dragged, linked and selected")
modified = true
fireball:Click()
check(inserted[1] == "[Fireball]" and not next(view.selected), "shift-click links an ability (and selects nothing)")
build.talentRows[1]:Click()
check(inserted[2] == "|cff4e96f7|Htalent:34:0|h[Improved Fireball]|h|r", "shift-click links a talent at its rank")
modified = false

-- Wildcard roll: the die bursts, the reel lands on the prize, the die re-forms and everything fades.
local reveal = EmberforgeClasslessReveal
before = #sent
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

-- Instant rolls: "/cl instant" or the gear; the roll opens on the prize.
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
local function gearItem(label)
    for index = 1, W.gearMenu.items.used do
        if W.gearMenu.items[index].label.text == label then return W.gearMenu.items[index] end
    end
end
W.gear:Click()
check(W.gearMenu.shown and gearItem("Instant rolls") and gearItem("Show roll odds") and gearItem("Hide protected"),
    "the gear holds the options")
check(not gearItem("ElvUI look"), "no ElvUI option without ElvUI")
gearItem("Instant rolls"):Click()
check(not EmberforgeClasslessDB.instantRolls and W.gearMenu.shown, "the gear turns them off again, and stays open")
W.gearMenu:Hide()

-- Lock at level 9.
playerLevel = 9
server("S,0,1,9,1")
check(W.status.text:find("Click yours", 1, true) == 1, "no tome hints once the kit is locked (and a role chosen)")
classButton("Mage"):Click()
popup = nil
cardOf(codex.rows, "Fireball"):Click()
check(popup == nil, "no picking once locked (Fireball at level 9)")

-- The server can open the window (the Tome of Selection does); N and the minimap toggle it.
frame:Hide()
server("O")
check(frame:IsShown(), "server message O opens the window")
EmberforgeClassless_Toggle()
check(not frame:IsShown(), "the N binding's toggle closes it")
EmberforgeClasslessMinimapButton.scripts.OnClick(EmberforgeClasslessMinimapButton)
check(frame:IsShown(), "the minimap button opens it")

-- The game's Talents button and key open the window, on My Build.
frame:Hide()
ToggleTalentFrame()
check(frame:IsShown(), "the Talents key opens the Classless window")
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
typeSearch("Eviscerate")
local eviscerate = codex.rows[1]
eviscerate.scripts.OnEnter(eviscerate)
local needLine
for _, line in ipairs(GameTooltip.lines) do
    if line.text:find("^Requires") then
        needLine = line
    end
end
check(needLine and needLine.text == "Requires an ability that awards combo points" and needLine.r == 1,
    "a finisher's tooltip asks for an ability that awards combo points, in red")
typeSearch("")

-- Poisons needs any other Rogue ability: the server sends the group as c4 (not every Rogue ability), the tooltip
-- says "Requires a Rogue ability", red until one is known, then grey.
SPELLS[90610] = "Poisons"
server("A,4.253.20.90610.c4")
local function poisonsNeed()
    typeSearch("Poisons")
    local cell = codex.rows[1]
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
typeSearch("")

-- A talent learned as an ability (the server's Q list: Crusader Strike, Mortal Strike...) is lit on its tree but is
-- not one of the Hero's talents: the Talents list and the points leave it out.
local ownedTalents = UI.OwnedTalents
before = #ownedTalents()
server("R,34:1")
server("Q,133.34.0")
check(#ownedTalents() == before - 1, "a talent learned as an ability leaves the Talents list")

-- Other addons' messages are ignored.
before = #sent
event("CHAT_MSG_ADDON", "OTHER", "O", "WHISPER", "Someone")
check(#sent == before, "messages with another prefix are ignored")

-- The roll odds panel (Odds.lua): off until the gear's "Show roll odds"; asked for when it shows, listed likeliest
-- first.
local clock = 1000
GetTime = GetTime or function() return clock end
Widget.GetHeight = Widget.GetHeight or function() return 500 end
dofile(ADDON:gsub("Emberforge_Classless%.lua$", "Odds.lua"))
local odds = EmberforgeClasslessOdds
check(odds and odds.panel and not odds.toggle, "the odds panel loads, with no button of its own on the window")
odds.Update()
check(not odds.panel.shown, "it is off by default")
before = #sent
W.gear:Click()
gearItem("Show roll odds"):Click()
check(odds.panel.shown and EmberforgeClasslessDB.showOdds and lastSent() == "ODDS",
    "the gear shows it (remembered) and it asks for the odds")
W.gearMenu:Hide()
odds.OnMessage("W0,3,3,70,0,1,0")
odds.OnMessage("W,133.450.612345.30.2.3;116.300.300000")
odds.OnMessage("W,5176.29.87655.5.0.12")
check(#odds.list == 0, "odds wait for the end of the list")
odds.OnMessage("WE")
check(#odds.list == 3 and odds.list[1].id == 133 and math.abs(odds.list[1].chance - 0.612345) < 1e-9,
    "the odds listed in the server's order")
check(odds.abilities == odds.list, "and kept for the targeted reroll")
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

-- Its Talents tab: the next talent roll's odds instead.
odds.SetMode("talents")
check(odds.mode == "talents" and lastSent() == "TODDS" and #odds.list == 0, "the Talents tab asks for talent odds")
odds.OnMessage("WT0,1,40,25,0,0,30,70")
odds.OnMessage("WT,12834.3.1200.180000.3.1;16462.5.100.20000.1.0")
odds.OnMessage("WT,16929.3.100.150000.2.4")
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
odds.OnMessage("W0,3,3,0,0,0,0")
odds.OnMessage("W,116.300.300000;5176.29.87655.5.0.12")
odds.OnMessage("WE")
check(odds.mode == "talents" and #odds.abilities == 2, "ability odds still reach the targeted reroll on Talents")
odds.SetMode("spells")
check(odds.mode == "spells" and lastSent() == "ODDS", "back on Abilities: the ability odds again")
W.gear:Click()
gearItem("Show roll odds"):Click()
check(not odds.panel.shown and not EmberforgeClasslessDB.showOdds, "the gear hides it again")
W.gearMenu:Hide()

-- Targeted reroll: one of yours, a target from the next roll's odds, at most so many Eyes.
specServer("P,0,15,1")
server("K0")
server("K,133")
server("KE")
cardOf(build.rows, "Fireball"):Click()
check(not W.bar.targeted.disabled, "one ability selected: Targeted is offered")
W.bar.targeted:Click()
local dialog = W.targeted
check(dialog.shown and lastSent() == "ODDS" and not special("EmberforgeClassless"),
    "Targeted opens the dialog over the window and asks for the odds")
check(dialog.state.slot == 133 and dialog.start.disabled, "on the selected ability; no target yet: Start waits")
odds.OnMessage("W0,3,3,0,0,0,0")
odds.OnMessage("W,133.450.500000;116.300.300000;5176.29.200000")
odds.OnMessage("WE")
check(shown(dialog.slotRows) == "Fireball", "your abilities to replace")
check(shown(dialog.targetRows) == "Frostbolt,Wrath,Chaos Strike,Eviscerate,Heroic Strike,Rend,Shear"
    and dialog.targetRows[1].right.text == "30.0%",
    "targets: what a reroll can give that you don't know, with each one's chance, then every other one")
check(dialog.targetRows[3].right.text == "|cff9a8a7816.67%|r",
    "one the next roll can't give: half an average entry's chance (3 can come), greyed")
dialog.targetRows[3]:Click()
check(dialog.chance.text:find("^Your abilities don't call for it") and dialog.chance.text:find("About 16.67%% a try"),
    "and the dialog says it comes less often")
dialog.find.text = "wra"
dialog.find.scripts.OnTextChanged(dialog.find)
check(shown(dialog.targetRows) == "Wrath", "the search narrows the targets")
dialog.slotRows[1]:Click()
dialog.targetRows[1]:Click()
dialog.maxEdit.text = "25"
dialog.maxEdit.scripts.OnTextChanged(dialog.maxEdit)
check(dialog.state.slot == 133 and dialog.state.target == 5176 and dialog.state.max == 25, "picked: Fireball for Wrath")
check(dialog.chance.text:find("About 20.00%% a try") and dialog.chance.text:find("Within 3 tries: about 49%%"),
    "the chance per try and within the tries the Eyes pay for (5 each)")
check(not dialog.start.disabled and dialog.start.label.text == "Start  (up to 3 tries, 15 Eyes)",
    "Start counts the tries and their Eyes")
dialog.start:Click()
check(popup.which == "EMBERFORGE_CLASSLESS_TARGETED" and popup.data.slot == 133 and popup.data.target == 5176
    and popup.data.max == 15, "Start asks first, capped at the Eyes you have")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_TARGETED.OnAccept(nil, popup.data)
check(lastSent() == "TREROLL,133,5176,15,0" and not dialog.shown, "the targeted reroll goes to the server")
check(StaticPopupDialogs.EMBERFORGE_CLASSLESS_REROLL_TALENT.button3 == "Targeted...",
    "a talent's reroll offers the targeted reroll too")
StaticPopupDialogs.EMBERFORGE_CLASSLESS_TARGETED.OnAccept(nil, { slot = 2000, target = 12282, max = 4, kind = 1 })
check(lastSent() == "TREROLL,2000,12282,4,1", "a targeted talent reroll goes to the server with its kind")
W.escapeLater.scripts.OnUpdate(W.escapeLater)
check(special("EmberforgeClassless"), "and Escape closes the window again")
-- From an ability's reroll: its third button opens the dialog on that ability.
cardOf(build.rows, "Fireball").die:Click()
StaticPopupDialogs.EMBERFORGE_CLASSLESS_REROLL.OnAlt(nil, popup.data)
check(dialog.shown and dialog.state.slot == 133, "a reroll's Targeted button opens it on that ability")
dialog:Hide()

-- ElvUI loaded: the window takes ElvUI's flat look (on by default), and the gear turns it back.
local box = build.abilities
check(not box.backdrop and box.boxFill[1].shown ~= false, "the window's own look without ElvUI")
function IsAddOnLoaded(name) return name == "ElvUI" end
ElvUI = { { media = { blankTex = "ElvBlank", bordercolor = { 0, 0, 0 }, backdropcolor = { 0.1, 0.1, 0.1 },
    backdropfadecolor = { 0.05, 0.05, 0.05, 0.8 } }, mult = 1 } }
frame:Hide()
frame:Show()
check(box.backdrop and box.backdrop.bgFile == "ElvBlank" and box.boxFill[1].shown == false,
    "with ElvUI: flat, ElvUI's texture, no rounded pieces")
check(box.backdropBorder[1] == 0 and box.backdropColor[1] == 0.1, "in ElvUI's colors")
W.gear:Click()
check(gearItem("ElvUI look"), "the gear offers the ElvUI look")
gearItem("ElvUI look"):Click()
check(EmberforgeClasslessDB.ownLook and box.backdrop == nil and box.boxFill[1].shown,
    "turning it off brings the window's own look back")
W.gearMenu:Hide()
IsAddOnLoaded, ElvUI = nil, nil

print(failures == 0 and "\nAll checks passed" or ("\n" .. failures .. " check(s) failed"))
os.exit(failures == 0 and 0 or 1)
