-- Offline test for Emberforge_Collections: loads the addon against a mocked WoW 3.3.5 API (a small catalog in place
-- of the generated one) and plays the window the way the server drives it (see src/collections.cpp).
-- Run: lua5.1 collections_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Collections/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- Mock widgets: any capitalized method is a no-op unless defined below; state the test reads is recorded.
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
    local widget = setmetatable({ shown = true, scripts = {}, text = "", name = name, kind = kind }, Widget)
    if name then
        _G[name] = widget
    end
    return widget
end
function Widget:GetName() return self.name end
function Widget:GetFrameLevel() return 1 end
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
function Widget:Hide() self.shown = false end
function Widget:IsShown() return self.shown end
function Widget:SetText(text) self.text = text end
function Widget:GetText() return self.text end
function Widget:SetTexture(texture) self.texture = texture end
function Widget:SetDesaturated(on) self.desaturated = on end
function Widget:SetTextColor(r, g, b) self.color = { r, g, b } end
function Widget:SetCreature(id) self.creature = id end
function Widget:TryOn(link) self.tried = link end
function Widget:SetFacing(facing) self.facing = facing end
function Widget:SetPosition(x, y, z) self.position = { x, y, z } end
function Widget:Enable() self.enabled = true end
function Widget:Disable() self.enabled = false end

UIParent = NewWidget("UIParent")
local created = {}
function CreateFrame(kind, name)
    local widget = NewWidget(name, kind)
    created[#created + 1] = widget
    return widget
end
UISpecialFrames, SlashCmdList = {}, {}
GameTooltip = NewWidget("GameTooltip")
local tooltip = {}
function GameTooltip:AddLine(text) tooltip[#tooltip + 1] = text end
function GameTooltip:AddDoubleLine(left, right) tooltip[#tooltip + 1] = left .. "\t" .. right end
function GameTooltip:SetOwner() tooltip = {} end
local sent = {}
function SendAddonMessage(prefix, message) sent[#sent + 1] = { prefix, message } end
function UnitName() return "Tester" end
function GetCursorPosition() return 0, 0 end
function GetItemIcon(id) return "Icon" .. id end
local spells = { [1] = "Brown Horse", [2] = "Amber Drake", [3] = "Zebra", [4] = "Cat", [5] = "Ant" }
function GetSpellInfo(id) return spells[id], nil, "Spell" .. id end
tinsert = table.insert
-- The stock templates' helpers (FrameXML) and the rest of the game API the window calls.
local bindings = {}
function SetOverrideBindingClick(owner, _, key, button) bindings[key] = button end
function ClearOverrideBindings() bindings = {} end
function GetInventorySlotInfo(slot) return 1, "Interface\\PaperDoll\\UI-PaperDoll-" .. slot end
local race = "Human"
function UnitRace() return race, race end
function UnitSex() return 2 end
local printed = {}
DEFAULT_CHAT_FRAME = { AddMessage = function(_, text) printed[#printed + 1] = text end }

-- The game's companion list: the mounts and pets the character knows.
local known = { MOUNT = { { 101, "Zebra", 3, "z", false } }, CRITTER = {} }
function GetNumCompanions(kind) return #known[kind] end
function GetCompanionInfo(kind, index) return unpack(known[kind][index]) end
local called
function CallCompanion(kind, index) called = { kind, index } end
function DismissCompanion(kind) called = { kind, "dismiss" } end

-- The catalogs (the generated Data.lua's shape), the looks loaded on demand.
EmberforgeCollectionsData = {
    mounts = { { 1, 100, "Brown Horse Bridle", "", "" }, { 2, 102, "Reins of the Amber Drake", "", "" },
        { 3, 101, "Zebra Reins", "Vendor|Zjolnir", "Stripes, and then some." } },
    pets = { { 4, 200, "Cat Carrier" }, { 5, 201, "Ant Jar" } },
    heirloomGroups = { "Head", "Shoulder" },
    heirlooms = { { 42949, 2, "Polished Spaulders of Valor" }, { 42950, 2, "Champion Herod's Shoulder" },
        { 61931, 1, "Tolvir Hero's Headguard" } },
}
local loaded
function LoadAddOn(name)
    loaded = name
    EmberforgeCollectionsData.slots = { { "HEAD", "Head" }, { "SWORD1H", "One-Handed Swords" } }
    EmberforgeCollectionsData.looks = {
        HEAD = { { 10, 4, "Alpha Helm~Q|Alpha Helm of Fire~V", 500, 501 }, { 11, 3, "Beta Helm~W", 502 },
            { 12, 2, "Gamma Hood~D", 503 } },
        SWORD1H = { { 20, 4, "Blade~W", 600 } },
    }
end

dofile(DIR .. "Emberforge_Collections.lua")
check(EmberforgeCollections.numTabs == 4 and EmberforgeCollectionsTab4 ~= nil and EmberforgeCollectionsTab5 == nil,
    "four tabs along the bottom (no Toy Box)")
check(EmberforgeCollectionsTab2.text.text == "Pet Journal", "the second is the Pet Journal")
local frame = EmberforgeCollections
local pages = EmberforgeCollections_Pages
local events
for _, widget in ipairs(created) do
    if widget.scripts.OnEvent then
        events = widget
    end
end
local function server(message)
    events.scripts.OnEvent(events, "CHAT_MSG_ADDON", "EFCO", message, "WHISPER", "Tester")
end
local function Names(list)
    local names = {}
    for _, item in ipairs(list) do
        names[#names + 1] = item.name
    end
    return table.concat(names, ",")
end

check(not frame:IsShown(), "the window starts hidden")
SlashCmdList.EMBERFORGECOLLECTIONS()
check(frame:IsShown(), "/collections opens it")
check(sent[1] and sent[1][1] == "EFCO" and sent[1][2] == "HELLO", "opening says HELLO to the server")
check(pages.Mounts:IsShown() and not pages.Pets:IsShown() and frame.selectedTab == 1, "Mounts is the first tab")

-- Mounts: yours first, then every other, each alphabetical.
local list, have, total = EmberforgeCollections_Companions("MOUNT")
check(Names(list) == "Zebra,Amber Drake,Brown Horse", "collected first, then the rest A-Z")
check(have == 1 and total == 3, "1 of 3 mounts")
check(list[1].source == "Zebra Reins", "a collected mount keeps its source from the catalog")
local mounts = pages.Mounts
check(mounts.picked and mounts.picked.name == "Zebra", "the first mount is picked")
check(mounts.model.creature == 101, "its creature is on the model")
check(mounts.source.text == "|cffffd100Vendor:|r Zjolnir" and mounts.flavor.text == "Stripes, and then some.",
    "where it comes from, and the item's flavor text")
check(mounts.total.text == 1, "Total Mounts")
check(mounts.action.enabled and mounts.action:GetText() == "Mount", "Mount for a collected mount")
mounts.action.scripts.OnClick(mounts.action)
check(called and called[1] == "MOUNT" and called[2] == 1, "Mount calls the companion")
local rows = mounts.list.rows
check(rows[1].body.texture:find("RowPicked") and rows[2].body.texture:find("Row$"), "the picked row is gold edged")
rows[2].scripts.OnClick(rows[2], "LeftButton")
check(mounts.picked.name == "Amber Drake" and mounts.model.creature == 102, "picking an uncollected mount shows it")
check(not mounts.action.enabled, "no Mount for an uncollected mount")
check(mounts.source.text:find("Item:|r Reins of the Amber Drake") and mounts.source.text:find("Not collected"),
    "with no source in the catalog: the item that teaches it, and that it is not collected")
check(rows[2].icon.desaturated == true and rows[1].icon.desaturated == false, "uncollected icons are greyed")

-- A creature the client hasn't met: the server is asked for it once, and its answer shows it.
local function Sent(message)
    local times = 0
    for _, entry in ipairs(sent) do
        times = times + (entry[2] == message and 1 or 0)
    end
    return times
end
check(Sent("PREVIEW,102") == 1 and Sent("PREVIEW,101") == 1, "PREVIEW,<creature> for the creatures shown")
rows[1].scripts.OnClick(rows[1], "LeftButton")
rows[2].scripts.OnClick(rows[2], "LeftButton")
check(Sent("PREVIEW,102") == 1, "asked once a session")
mounts.model.creature = nil
server("P,102")
check(mounts.model.creature == nil, "P for a creature no longer picked changes nothing")
mounts.model.creature = 102
mounts.model.retry = nil
server("P,102")
check(mounts.model.creature == 102 and mounts.model.retry == 0.3, "P,<creature> sets the picked one again")

list = EmberforgeCollections_Companions("MOUNT", "dr")
check(Names(list) == "Amber Drake", "search narrows the directory")
list = EmberforgeCollections_Companions("MOUNT", nil, { collected = true, missing = false,
    sources = { Vendor = true, Quest = true, Drop = true, Other = true } })
check(Names(list) == "Zebra", "the filter: collected only")
list = EmberforgeCollections_Companions("MOUNT", nil, { collected = true, missing = true, sources = { Other = true } })
check(Names(list) == "Amber Drake,Brown Horse", "the filter: by source")

-- Favorites: right-click one of yours; they sort first and the random button prefers them.
known.MOUNT[2] = { 100, "Brown Horse", 1, "b", false }
events.scripts.OnEvent(events, "COMPANION_LEARNED")
check(Names(EmberforgeCollections_Companions("MOUNT")) == "Brown Horse,Zebra,Amber Drake", "a learned mount")
rows[2].scripts.OnClick(rows[2], "RightButton")
check(EmberforgeCollectionsDB.favorites.MOUNT[3] == true, "right-click: a favorite, saved for the account")
check(Names(EmberforgeCollections_Companions("MOUNT")) == "Zebra,Brown Horse,Amber Drake", "favorites first")
check(rows[1].star:IsShown() and not rows[2].star:IsShown(), "the star on a favorite's icon")
called = nil
EmberforgeCollections_SummonRandom("MOUNT")
check(called and called[2] == 1, "Summon Random Favorite summons a favorite")
rows[3].scripts.OnClick(rows[3], "RightButton")
check(EmberforgeCollectionsDB.favorites.MOUNT[2] == nil, "an uncollected mount can't be a favorite")
rows[1].scripts.OnClick(rows[1], "RightButton")
check(EmberforgeCollectionsDB.favorites.MOUNT[3] == nil, "right-click again: no longer a favorite")

-- Pets: the same layout.
list, have, total = EmberforgeCollections_Companions("CRITTER")
check(Names(list) == "Ant,Cat" and have == 0 and total == 2, "pets: none collected, A-Z")
known.CRITTER[1] = { 200, "Cat", 4, "c", true }
events.scripts.OnEvent(events, "COMPANION_LEARNED")
list = EmberforgeCollections_Companions("CRITTER")
check(Names(list) == "Cat,Ant", "a learned pet moves up")

-- Heirlooms: collected from the server's list; a click on a collected one asks for a copy.
server("H,42949")
server("A,500,503")
server("E")
local collected = EmberforgeCollections_Collected()
check(collected.heirlooms[42949] and collected.appearances[503], "the server's lists are read")
pages.Mounts:Hide()
pages.Heirlooms:Show()
pages.Heirlooms:Refresh()
local cells = pages.Heirlooms.cells
local byEntry = {}
for _, cell in ipairs(cells) do
    byEntry[cell.entry] = cell
end
check(byEntry[42949] and byEntry[42949].icon.desaturated == false, "a collected heirloom in full color")
check(byEntry[42950] and byEntry[42950].icon.desaturated == true, "an uncollected one greyed out")
check(byEntry[61931] ~= nil, "every group is laid out")
local before = #sent
byEntry[42950].scripts.OnClick(byEntry[42950])
check(#sent == before, "an uncollected heirloom can't be made")
byEntry[42949].scripts.OnClick(byEntry[42949])
check(sent[#sent][2] == "MAKE,42949", "a collected one: MAKE,<item>")
byEntry[42949].scripts.OnEnter(byEntry[42949])
check(tooltip[#tooltip] == "Left-click to create one.", "its tooltip says how")

-- Appearances: loaded on demand; collected first, the rest tinted blue; a look lists its items.
pages.Heirlooms:Hide()
pages.Appearances:Show()
pages.Appearances:Refresh()
check(loaded == "Emberforge_Collections_Looks", "the looks catalog loads when the tab opens")
local looks, mine = pages.Appearances:Looks()
check(mine == 2 and looks[1][3]:find("Alpha") and looks[2][3] == "Gamma Hood~D" and looks[3][3] == "Beta Helm~W",
    "collected looks first, then the rest")
check(pages.Appearances.status.text == "Page 1 / 1", "the page count")
local cell1, cell3 = pages.Appearances.cells[1], pages.Appearances.cells[3]
check(cell1.collected and not cell1.tint:IsShown(), "a collected look has no tint")
check(not cell3.collected and cell3.tint:IsShown() and cell3.edge:IsShown(), "an uncollected look is tinted blue")
check(cell1.model.tried == "item:500", "the look is tried on the character")
local head = cell1.model.position
check(head and head[1] > 1 and head[3] < 0, "the head slot's camera is close on the head")
local x = EmberforgeCollections_Camera("HEAD")
race = "Gnome"
check(EmberforgeCollections_Camera("HEAD") < x, "the camera scales with the race's height")
race = "Human"
check(select(4, EmberforgeCollections_Camera("BACK")) == math.pi, "the back slot turns the model around")
check(not pages.Appearances.cells[4]:IsShown(), "empty cells are hidden")
cell1.scripts.OnEnter(cell1)
local text = table.concat(tooltip, "\n")
check(tooltip[1]:find("Alpha Helm") and tooltip[2] == "Collected" and text:find("Other items using this appearance:")
    and text:find("Alpha Helm of Fire|r\tVendor") and text:find("Alpha Helm|r\tCollected")
    and text:find("Press Tab to cycle"), "the tooltip lists the items sharing it, and where each comes from")
check(bindings.TAB == "EmberforgeCollectionsCycle", "Tab cycles while over a look")
EmberforgeCollectionsCycle.scripts.OnClick(EmberforgeCollectionsCycle)
check(cell1.model.tried == "item:501" and tooltip[1]:find("Alpha Helm of Fire"), "Tab: the next item, on the model")
cell1.scripts.OnLeave(cell1)
check(bindings.TAB == nil, "and lets Tab go after")
cell1.scripts.OnClick(cell1)
check(cell1.glow:IsShown() and not pages.Appearances.cells[2].glow:IsShown(), "a clicked look glows blue")
check(#pages.Appearances.slotButtons == 2, "a button per slot")
pages.Appearances.slotButtons[2].scripts.OnClick(pages.Appearances.slotButtons[2])
check(pages.Appearances.slot == "SWORD1H" and pages.Appearances.cells[1].tint:IsShown(), "another slot")
check(pages.Appearances.slotButtons[2].selected:IsShown() and not pages.Appearances.slotButtons[1].selected:IsShown(),
    "the slot bar marks the open slot")
SlashCmdList.EMBERFORGECOLLECTIONS("camera 1.5 0.2 -0.1 0.5")
local tried = pages.Appearances.cells[1].model.position
check(tried[1] == 1.5 and tried[2] == 0.2 and pages.Appearances.cells[1].model.facing == 0.5
    and printed[#printed]:find("SWORD1H"), "/collections camera tries a camera on the open slot")
check(frame:IsShown(), "and leaves the window open")

-- A new list replaces the old one only once it is whole.
server("H,42950")
check(EmberforgeCollections_Collected().heirlooms[42949], "the old list stands until E")
server("E")
check(EmberforgeCollections_Collected().heirlooms[42950] and not EmberforgeCollections_Collected().heirlooms[42949],
    "then the new one")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
