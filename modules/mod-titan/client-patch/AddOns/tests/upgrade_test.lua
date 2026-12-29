-- Offline test for Emberforge_Upgrade: loads the addon against a mocked WoW 3.3.5 API and plays the window the
-- way the server drives it (see src/heroic_upgrades.cpp). Run: lua5.1 upgrade_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Upgrade/"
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
local function NewWidget(name)
    local widget = setmetatable({ shown = true, scripts = {}, text = "", width = 300, height = 20, name = name },
        Widget)
    if name then
        _G[name] = widget
    end
    return widget
end
function Widget:GetName() return self.name end
function Widget:GetFrameLevel() return 1 end
function Widget:CreateTexture() return NewWidget() end
function Widget:CreateFontString() return NewWidget() end
function Widget:SetScript(event, handler) self.scripts[event] = handler end
function Widget:HookScript(event, handler) self.scripts[event] = handler end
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
function Widget:SetWidth(width) self.width = width end
function Widget:GetWidth() return self.width end
function Widget:SetHeight(height) self.height = height end
function Widget:GetHeight() return self.height end
function Widget:GetStringWidth() return #(self.text or "") * 6 end
function Widget:GetStringHeight() return 14 end
function Widget:Click() self.scripts.OnClick(self, "LeftButton") end

UIParent = NewWidget("UIParent")
WorldFrame = NewWidget("WorldFrame")
local created = {}
function CreateFrame(_, name)
    local widget = NewWidget(name)
    created[#created + 1] = widget
    return widget
end
local sent = {}
UISpecialFrames, SlashCmdList = {}, {}
GameTooltip = NewWidget("GameTooltip")
ITEM_QUALITY_COLORS = setmetatable({}, { __index = function() return { hex = "|cffffffff" } end })
function SendAddonMessage(prefix, message) sent[#sent + 1] = { prefix, message } end
function UnitName() return "Tester" end
function SetPortraitToTexture() end
function GetSpellInfo(id) return "Spell " .. id, "", "Interface\\Icons\\Spell_" .. id end
function GetItemIcon() return "Interface\\Icons\\INV_Misc_QuestionMark" end
function GetCursorPosition() return 0, 0 end
function wipe(t) for k in pairs(t) do t[k] = nil end return t end
tinsert = table.insert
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

StaticPopupDialogs = {}
local popup
-- As the 3.3.5 client: two text arguments formatted into the dialog's text (a third %s errors), the third is data.
function StaticPopup_Show(name, a, b, data)
    popup = { name = name, text = StaticPopupDialogs[name].text:format(a, b), data = data }
    return popup
end
function StaticPopup_Hide() popup = nil end
ACCEPT, CANCEL = "Accept", "Cancel"
local xp, xpMax = 0, 400
function UnitXP() return xp end
function UnitXPMax() return xpMax end
function Widget:Enable() self.enabled = true end
function Widget:Disable() self.enabled = false end
function Widget:GetFrameLevel() return 1 end


-- The bags: a rank 0 piece worn (chest, entry 1200001: index 0), a rank 3 one in the backpack (index 5).
local worn = { [5] = "|cffa335ee|Hitem:1200001:0:0:0:0:0:-12:1234|h[Chest]|h|r" }
local bags = { [0] = { [2] = "|cffa335ee|Hitem:1210042:0:0:0:0:0:0:0|h[Ring]|h|r",
    [3] = "|cff1eff00|Hitem:1200000:0:0:0:0:0:0:0|h[Normal]|h|r" } }
function GetInventoryItemLink(_, slot) return worn[slot] end
function GetContainerNumSlots(bag) return bag == 0 and 16 or 0 end
function GetContainerItemLink(bag, slot) return bags[bag] and bags[bag][slot] end
function GetItemInfo(link) return link:match("%[(.-)%]"), link, 4, 120, 60, "Armor", "Plate", 1, "INVTYPE_CHEST",
    "Interface\\Icons\\X" end
function GetItemQualityColor() return 0.64, 0.21, 0.93 end

dofile(DIR .. "Emberforge_Upgrade.lua")
local frame = EmberforgeUpgrade
local button = EmberforgeUpgradeButton
local events
for _, widget in ipairs(created) do
    if widget.scripts.OnEvent then
        events = widget
    end
end
local function server(message)
    events.scripts.OnEvent(events, "CHAT_MSG_ADDON", "EFUP", message, "WHISPER", "Tester")
end
local state = EmberforgeUpgrade_State
local Selected = EmberforgeUpgrade_Selected

check(not frame:IsShown(), "the window starts hidden")
server("S,10,1200000,2,1,1210000,8,1878,120,150,5,3")
check(state.emblems == 10 and state.items == 1878 and state.firstCost == 5, "the state is read")
server("O")
check(frame:IsShown(), "O opens the window")
local piece = Selected()
check(piece and piece.bag == -1 and piece.slot == 5 and piece.rank == 0, "the worn piece is picked first")
check(piece.target == 1, "the next rank is picked")
check(sent[#sent][2] == "PV,-1,5,1200001", "its numbers are asked")
server("R,1200001,0,120,1000,0,4=50,7=60")
server("R,1200001,1,124,1020,0,4=52,7=62")
server("D,1200001")
check(button.enabled == true, "5 Emblems for 0 to 1: the button is on")

-- several ranks at once
piece.target = 3
EmberforgeUpgradeRank.scripts.OnClick(EmberforgeUpgradeRank)
check(EmberforgeUpgradeRanks:IsShown(), "the rank list opens")
EmberforgeUpgradeRanks:Hide()
-- 0 -> 3 costs 5 + 8 + 11 = 24, more than 10
local function refreshByRank(rank)
    piece.target = rank
    server("S,10,1200000,2,1,1210000,8,1878,120,150,5,3")
end
refreshByRank(3)
check(button.enabled == false, "24 Emblems for 0 to 3: too many")
server("S,124,1200000,2,1,1210000,8,1878,120,2,5,3")
refreshByRank(8)
server("S,124,1200000,2,1,1210000,8,1878,120,2,5,3")
check(button.enabled == true, "124 Emblems: 0 to 8 at once")
button.scripts.OnClick(button)
check(popup and popup.name == "EMBERFORGE_UPGRADE" and popup.text:find("for 124 Emblems", 1, true),
    "the upgrade asks first, for 124")
StaticPopupDialogs.EMBERFORGE_UPGRADE.OnAccept(nil, popup.data)
check(sent[#sent][2] == "UP,-1,5,1200001,8", "accepting asks the server for rank 8")

-- the server upgrades it in place
worn[5] = "|cffa335ee|Hitem:1210007:0:0:0:0:0:-12:1300|h[Chest]|h|r"
events.scripts.OnEvent(events, "PLAYER_EQUIPMENT_CHANGED")
server("U,1210007")
piece = Selected()
check(piece.entry == 1210007 and piece.rank == 8 and piece.slot == 5, "the same piece, now 8/8")
check(button.enabled == false, "a full piece has no upgrade")

-- picking the backpack piece
EmberforgeUpgradeItem.scripts.OnClick(EmberforgeUpgradeItem)
check(EmberforgeUpgradeItems:IsShown(), "the piece grid opens")
local grid = {}
for _, widget in ipairs(created) do
    if widget.piece then
        grid[#grid + 1] = widget
    end
end
check(#grid == 2, "two Heroic pieces (the normal one left out)")
grid[2].scripts.OnClick(grid[2])
piece = Selected()
check(piece.bag == 0 and piece.slot == 2 and piece.rank == 3, "the ring, rank 3 (entry 1210042: index 5)")
check(sent[#sent][2] == "PV,0,2,1210042", "its numbers are asked")

print(failures == 0 and "All checks passed" or (failures .. " check(s) failed"))
os.exit(failures == 0 and 0 or 1)
