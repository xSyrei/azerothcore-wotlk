-- Offline test for Emberforge_Transmog: its rules (Logic.lua: the server's messages, pending changes, prices, outfits,
-- sets) and then the window itself against a mocked WoW 3.3.5 API, driven the way src/transmog_window.cpp drives it.
-- Run: lua5.1 transmog_test.lua
local DIR = (arg and arg[1]) or "../"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

dofile(DIR .. "Emberforge_Transmog/Logic.lua")
local T = EmberforgeTransmogLogic

-- The server's messages -----------------------------------------------------------------------------------------------
local s = T.New()
check(T.Read(s, "CFG,20,1,0") == "cfg" and s.cfg.outfits == 20 and s.cfg.hide and not s.cfg.hideFree,
    "CFG: outfits, hiding allowed, hiding not free")
local what, detail = T.Read(s, "OPEN,npc")
check(what == "open" and detail == "npc", "OPEN,npc")
check(T.Read(s, "S,0,100,0,5000,77,4,4,1") == "slot" and s.slots[0].item == 100 and s.slots[0].price == 5000,
    "S: a slot's item and price")
T.Read(s, "S,4,200,201,8000,78,4,4,5")
T.Read(s, "S,15,300,0,12000,79,2,7,13")
T.Read(s, "S,16,0,0,0,0,0,0,0")
check(T.Applied(s, 4) == 201 and T.Applied(s, 0) == 0 and not T.HasItem(s, 16), "transmogrified, own look, empty")
T.Read(s, "O,3,0:1;4:500,Pirate, the dashing")
T.Read(s, "O,1,4:201,Worn")
check(#s.outfits == 0, "outfits wait for END")
check(T.Read(s, "END") == "state" and #s.outfits == 2 and s.outfits[1].id == 1, "END: outfits in, sorted by id")
check(s.outfits[2].name == "Pirate, the dashing" and s.outfits[2].look[0] == 1 and s.outfits[2].look[4] == 500,
    "an outfit's name keeps its commas; its pieces")
what, detail = T.Read(s, "R,ERR,You haven't collected Foo, sadly.")
check(what == "error" and detail == "You haven't collected Foo, sadly.", "R,ERR keeps the whole text")
what, detail = T.Read(s, "R,OK,1500")
check(what == "applied" and detail == 1500, "R,OK,<spent>")
what, detail = T.Read(s, "R,SAVED,7")
check(what == "saved" and detail == 7, "R,SAVED,<id>")

-- Pending changes and their price -------------------------------------------------------------------------------------
check(T.SetPending(s, 0, 555) and T.IsPending(s, 0) and T.Effective(s, 0) == 555, "a new look is pending")
check(not T.SetPending(s, 16, 555), "nothing worn: no change")
check(not T.SetPending(s, 1, 555), "not a transmog slot")
check(T.SetPending(s, 4, 201) and not T.IsPending(s, 4), "picking what is worn now is no change")
T.SetPending(s, 4, 0)
check(T.Effective(s, 4) == 0, "back to the item's own look")
T.SetPending(s, 15, T.HIDDEN)
local cost, count = T.Cost(s)
check(count == 3 and cost == 5000 + 12000, "cost: new look and hiding (not free) priced, own look free")
s.cfg.hideFree = true
check(T.Cost(s) == 5000, "free hiding")
check(T.EncodeApply(s) == "APPLY,0:555;4:0;15:1", "APPLY lists every change by slot")
s.cfg.hide = false
check(not T.SetPending(s, 0, T.HIDDEN), "hiding turned off on the server")
T.Revert(s, 15)
check(not T.IsPending(s, 15) and T.Effective(s, 15) == 0, "undo one slot")
T.Read(s, "S,0,100,555,5000,77,4,4,1")
T.Read(s, "END")
check(not T.IsPending(s, 0), "a change applied meanwhile is no longer pending")
T.RevertAll(s)
check(not T.HasPending(s) and T.EncodeApply(s) == nil, "undo all: nothing to apply")

-- Outfits -------------------------------------------------------------------------------------------------------------
check(T.EncodeLook({ [15] = 300, [0] = 1, [4] = 0 }) == "0:1;15:300", "a look as slot:entry, own looks left out")
local look = T.DecodeLook("0:1;15:300")
check(look[0] == 1 and look[15] == 300, "and back")
check(T.CleanName('  My "best" |cff look\\  ') == "My best cff look", "names lose quotes, bars, backslashes, edges")
check(#T.CleanName(string.rep("a", 40)) == T.NAME_MAX, "and are cut to " .. T.NAME_MAX .. " letters")
check(T.CleanName(string.rep("\195\169", 30)) == string.rep("\195\169", T.NAME_MAX), "letters, not bytes")
check(T.EncodeSave(nil, { [4] = 500 }, "Mine") == "OSAVE,255,4:500,Mine", "a new outfit")
local current = T.CurrentLook(s)
check(current[4] == 201 and current[0] == 555 and current[15] == nil, "the look to save: worn, own looks left out")
s.cfg.hide = true
T.SetPending(s, 15, T.HIDDEN)
check(T.CurrentLook(s)[15] == T.HIDDEN, "with the pending changes")
T.RevertAll(s)
check(T.WornOutfit(s) == nil, "no outfit is exactly what's worn")
T.Read(s, "O,1,0:555;4:201,Worn")
T.Read(s, "END")
check(T.WornOutfit(s) == 1, "the outfit worn now")
check(T.LoadOutfit(s, { look = { [0] = 600, [16] = 700, [4] = 201 } }) == 2 and T.Effective(s, 0) == 600
    and not T.IsPending(s, 16) and not T.IsPending(s, 4), "loading an outfit: pending where it changes something")
T.RevertAll(s)

-- Weapons and sets ----------------------------------------------------------------------------------------------------
local function Has(list, key)
    for _, value in ipairs(list) do
        if value == key then
            return true
        end
    end
    return false
end
check(Has(T.Sections(15), "STAFF") and Has(T.Sections(15), "DAGGER") and not Has(T.Sections(15), "SHIELD"),
    "the main hand takes any melee weapon")
check(Has(T.Sections(16), "SWORD2H") and Has(T.Sections(16), "SHIELD") and Has(T.Sections(16), "HELD"),
    "the off hand: any melee weapon, shields, held in off-hand")
check(Has(T.Sections(17), "WAND") and Has(T.Sections(17), "GUN") and not Has(T.Sections(17), "AXE1H"),
    "the ranged slot: every ranged weapon")
check(T.Sections(0)[1] == "HEAD" and #T.Sections(0) == 1, "armor: its own section")
check(T.SectionOf(2, 7, 13) == "SWORD1H" and T.SectionOf(4, 6, 14) == "SHIELD" and T.SectionOf(4, 0, 23) == "HELD",
    "an item's section from class, subclass and inventory type")
check(T.SlotOfSection("WAND") == 17 and T.SlotOfSection("SHIELD") == 16 and T.SlotOfSection("POLEARM") == 15
    and T.SlotOfSection("LEGS") == 6, "the slot a set's piece goes to")
check(T.PickItem({ 1, 4, "", 900, 901 }, { [901] = true }) == 901, "a look worn with an item the account has")
check(T.PickItem({ 1, 4, "", 900, 901 }, { [900] = true, [901] = true }, 901) == 901, "the one cycled to")
check(T.PickItem({ 1, 4, "", 900 }, {}) == nil, "or none")
local looks = { [800] = { 1, 4, "", 800, 805 }, [801] = { 2, 4, "", 801 }, [802] = { 3, 4, "", 802 } }
local keys = { [800] = "CHEST", [801] = "LEGS", [802] = "SWORD1H" }
local pieces = T.SetPieces({ 9, "Testing Battlegear", 800, 801, 802 }, function(e) return looks[e] end,
    function(e) return keys[e] end, { [805] = true, [802] = true })
check(#pieces == 3 and pieces[1].slot == 4 and pieces[1].entry == 805 and pieces[1].collected
    and not pieces[2].collected and pieces[3].slot == 15, "a set's pieces: slot, an item the account has")
check(T.ApplySet(s, pieces) == 2 and T.Effective(s, 4) == 805 and T.Effective(s, 15) == 802
    and not T.IsPending(s, 6), "applying a set: the pieces collected become pending")
T.RevertAll(s)
local gold, silver, copper = T.Money(1234567)
check(gold == 123 and silver == 45 and copper == 67, "money in gold, silver, copper")

-- The window ----------------------------------------------------------------------------------------------------------
local Widget = {}
Widget.__index = function(self, key)
    local method = rawget(Widget, key)
    if method then
        return method
    end
    if type(key) == "string" and key:match("^[A-Z]") then
        return function() end
    end
end
local function NewWidget(name, kind)
    local widget = setmetatable({ shown = true, scripts = {}, text = "", name = name, kind = kind, events = {},
        enabled = true }, Widget)
    if name then
        _G[name] = widget
    end
    return widget
end
local tooltip = {}
function Widget:GetName() return self.name end
function Widget:GetFrameLevel() return 1 end
function Widget:GetEffectiveScale() return 1 end
function Widget:GetLeft() return 0 end
function Widget:GetPoint() return "TOPLEFT", nil, "TOPLEFT", 0, 0 end
function Widget:CreateTexture() return NewWidget(nil, "Texture") end
function Widget:CreateFontString() return NewWidget(nil, "FontString") end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:Show()
    local wasShown = self.shown
    self.shown = true
    if not wasShown and self.scripts.OnShow then
        self.scripts.OnShow(self)
    end
end
function Widget:Hide()
    local wasShown = self.shown
    self.shown = false
    if wasShown and self.scripts.OnHide then
        self.scripts.OnHide(self)
    end
end
function Widget:IsShown() return self.shown end
function Widget:IsVisible() return self.shown end
function Widget:SetPosition(x, y, z) self.position = { x, y, z } self.placed = (self.placed or 0) + 1 end
function Widget:SetUnit(unit) self.unit = unit self.units = (self.units or 0) + 1 end
function Widget:SetText(text) self.text = text end
function Widget:GetText() return self.text end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetDesaturated(on) self.desaturated = on end
function Widget:TryOn(link) self.tried = self.tried or {} self.tried[#self.tried + 1] = link end
function Widget:Undress() self.tried = {} end
function Widget:Enable() self.enabled = true end
function Widget:Disable() self.enabled = false end
function Widget:IsEnabled() return self.enabled and 1 or nil end
function Widget:RegisterEvent(event) self.events[event] = true end
function Widget:UnregisterEvent(event) self.events[event] = nil end
function Widget:AddLine(text) tooltip[#tooltip + 1] = text end
function Widget:AddDoubleLine(left, right) tooltip[#tooltip + 1] = left .. "\t" .. right end
function Widget:SetOwner() tooltip = {} end

UIParent = NewWidget("UIParent")
local created = {}
function CreateFrame(kind, name)
    local widget = NewWidget(name, kind)
    created[#created + 1] = widget
    return widget
end
function CreateFont(name) return NewWidget(name, "Font") end
UISpecialFrames, SlashCmdList = {}, {}
GameTooltip = NewWidget("GameTooltip")
GossipFrame = NewWidget("GossipFrame")
GossipFrame:RegisterEvent("GOSSIP_SHOW")
local sent = {}
function SendAddonMessage(prefix, message) sent[#sent + 1] = { prefix, message } end
function UnitName() return "Tester" end
function GetCursorPosition() return 0, 0 end
function GetItemIcon(id) return "Icon" .. id end
function GetItemInfo(id) return "Item " .. id end
function GetMoney() return 100000 end
function GetTime() return 10 end
function InCombatLockdown() return false end
local gossipClosed = 0
function CloseGossip() gossipClosed = gossipClosed + 1 end
local errors = {}
UIErrorsFrame = { AddMessage = function(_, text) errors[#errors + 1] = text end }
tinsert = table.insert
function GetInventorySlotInfo(slot) return 1, "Interface\\PaperDoll\\UI-PaperDoll-" .. slot end
function UnitRace() return "Human", "Human" end
function UnitSex() return 2 end
DEFAULT_CHAT_FRAME = { AddMessage = function() end }
EmberforgeCollectionsData = { mounts = {}, pets = {}, heirloomGroups = {}, heirlooms = {} }
function LoadAddOn()
    EmberforgeCollectionsData.slots = { { "HEAD", "Head" }, { "SWORD1H", "One-Handed Swords" },
        { "STAFF", "Staves" } }
    EmberforgeCollectionsData.looks = {
        HEAD = { { 10, 4, "Alpha Helm~Q|Alpha Helm of Fire~V", 500, 501 }, { 11, 3, "Beta Helm~W", 502 },
            { 12, 2, "Own Helm~D", 100 } },
        SWORD1H = { { 20, 4, "Blade~W", 600 } },
        STAFF = { { 21, 4, "Staff~V", 700 } },
    }
    EmberforgeCollectionsData.sets = { { 1, "Alpha Regalia", 500, 600 } }
end

dofile(DIR .. "Emberforge_Collections/Emberforge_Collections.lua")
check(EmberforgeCollections_API and EmberforgeCollections_API.FillLookTooltip, "Collections shares its API")
dofile(DIR .. "Emberforge_Transmog/Logic.lua")
dofile(DIR .. "Emberforge_Transmog/Emberforge_Transmog.lua")
local W = EmberforgeTransmog_UI
local frame, ui, state = W.frame, W.ui, W.state
local events = {}
for _, widget in ipairs(created) do
    if widget.scripts.OnEvent then
        events[#events + 1] = widget
    end
end
local function fire(event, ...)
    for _, widget in ipairs(events) do
        if widget.events[event] then
            widget.scripts.OnEvent(widget, event, ...)
        end
    end
end
local function server(message, prefix)
    fire("CHAT_MSG_ADDON", prefix or "EFTM", message, "WHISPER", "Tester")
end
local function Sent(message)
    for _, entry in ipairs(sent) do
        if entry[1] == "EFTM" and entry[2] == message then
            return true
        end
    end
    return false
end
local function Updates()
    for _, widget in ipairs(created) do
        if widget.scripts.OnUpdate and widget.shown and widget.kind == "Frame" then
            widget.scripts.OnUpdate(widget, 0.1)
        end
    end
end

fire("PLAYER_ENTERING_WORLD")
check(Sent("HI"), "at login the add-on says HI (the Transmogrifier opens the window from then on)")
server("CFG,20,1,1")
check(not frame:IsShown(), "the window starts hidden")
server("OPEN,npc")
check(frame:IsShown() and ui.mode == "npc", "OPEN,npc opens it")
check(Sent("GET"), "and asks for the state")
check(GossipFrame.events.GOSSIP_SHOW == nil, "the stock gossip window misses the Transmogrifier's gossip")
fire("GOSSIP_SHOW")
Updates()
check(GossipFrame.events.GOSSIP_SHOW == true, "and takes gossip again a frame later")
server("A,500,502,600", "EFCO")
server("E", "EFCO")
server("S,0,100,0,5000,77,4,1,1")
server("S,15,300,0,12000,79,2,10,17")
server("END")

-- the Items cells for the head
local cells = {}
for _, widget in ipairs(created) do
    if widget.kind == "Button" and widget.model and widget.bigEye then
        cells[#cells + 1] = widget
    end
end
check(#cells == 20, "five by four cells")
check(cells[1].hidden and cells[1].shown, "the first cell hides the slot")
check(cells[2].look and cells[2].look[1] == 10 and cells[3].look[1] == 11 and cells[2].collected,
    "then the collected looks")
check(cells[4].shown and cells[4].look[1] == 12 and not cells[4].collected and cells[4].tint.shown,
    "then the rest, dimmed")
check(cells[2].model.tried[1] == "item:500", "each on the model")
check(cells[2].model.unit == "player" and cells[2].model.position[1] > 0, "the player's own model, the camera on it")
-- the model loads a few frames later: the dressing is done again until it surely took
local dresser
for _, widget in ipairs(created) do
    if widget.kind == "Frame" and widget.scripts.OnUpdate and not widget.scripts.OnEvent and widget.shown then
        dresser = widget
    end
end
local placedBefore, unitsBefore = cells[2].model.placed, cells[2].model.units
cells[2].model.tried = {}
dresser.scripts.OnUpdate(dresser, 0.2)
check(cells[2].model.tried[1] == "item:500" and cells[2].model.placed > placedBefore
    and cells[2].model.units == unitsBefore, "dressed and placed again, the unit set once")
for _ = 1, 40 do
    dresser.scripts.OnUpdate(dresser, 0.2)
end
check(not dresser.shown, "then the retries stop")
cells[3].scripts.OnClick(cells[3])
check(state.pending[0] == 502, "clicking a collected look makes it pending")
check(Sent("APPLY,0:502") == false, "nothing is sent before Apply")
ui.filter.missing = false
W.Refresh()
check(not cells[4].shown, "Sources without Not Collected: collected looks only")
ui.filter.missing = true
W.Refresh()
cells[4].scripts.OnClick(cells[4])
check(state.pending[0] == 502 and #errors == 1, "an uncollected look can't be picked")
cells[1].scripts.OnClick(cells[1])
check(state.pending[0] == T.HIDDEN, "the hidden cell hides the slot")

-- the slot buttons, Apply
local apply
for _, widget in ipairs(created) do
    if widget.label and widget.label.text == "Apply" then
        apply = widget
    end
end
check(apply and apply.enabled, "Apply is on with a change pending")
apply.scripts.OnClick(apply)
check(Sent("APPLY,0:1"), "Apply sends every pending change")
server("R,OK,0")
server("S,0,100,1,5000,77,4,1,1")
server("S,15,300,0,12000,79,2,10,17")
server("END")
check(not T.HasPending(state) and not apply.enabled, "applied: nothing pending")

-- a weapon slot: the worn item's type first
local mainHand
for _, widget in ipairs(created) do
    if widget.info and widget.info.slot == 15 then
        mainHand = widget
    end
end
mainHand.scripts.OnClick(mainHand, "LeftButton")
check(ui.slot == 15 and cells[2].look and cells[2].look[1] == 21, "the main hand opens on its staff type")

-- outfits
server("O,2,0:502,Helm")
server("END")
local rows = {}
for _, widget in ipairs(created) do
    if widget.outfit then
        rows[#rows + 1] = widget
    end
end
check(#rows == 1 and rows[1].name.text == "Helm", "an outfit in the list")
rows[1].scripts.OnClick(rows[1], "LeftButton")
check(ui.outfit == 2 and state.pending[0] == 502, "clicking it puts its looks on as pending")

-- walking away
fire("GOSSIP_CLOSED")
check(not frame:IsShown() and Sent("CLOSE") and gossipClosed == 0, "walking away closes the window")
check(not T.HasPending(state), "and drops what wasn't applied")
server("OPEN,portable")
check(frame:IsShown() and ui.mode == "portable", "OPEN,portable opens it anywhere")
frame:Hide()
check(gossipClosed == 0, "no gossip to close then")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
