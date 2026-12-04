-- Offline test for Emberforge_Firepit's LinkEffects.lua: a linked piece's extra effects (asked of the server by the
-- link's entry, suffix and seed) become lines on its tooltip, worded as the client words the enchantment.
-- Run: lua5.1 link_effects_test.lua
local DIR = (arg and arg[1]) or "../Emberforge_Firepit/"
local failures = 0
local function check(ok, what)
    print((ok and "ok    " or "FAIL  ") .. what)
    if not ok then
        failures = failures + 1
    end
end

-- The client's tooltip for an item string: its name, and the permanent enchantment's line if any.
local ENCHANT_LINES = { [1900] = "Crusader", [40000] = "Ironfoe's Fury" }
local function TooltipLines(link)
    local id, enchant = link:match("item:(%d+):(%-?%d+)")
    local lines = { "Pyre Dagger", "One-Hand", "Requires Level 10" }
    local line = ENCHANT_LINES[tonumber(enchant)]
    if line then
        table.insert(lines, 2, line)
    end
    return lines
end

local scans = 0
local hooks = {}
local posthooks = {}
local function NewTooltip(name)
    local tip = { name = name, lines = {}, link = nil, shown = false }
    hooks[name] = {}
    function tip:SetOwner() end
    function tip:ClearLines() self.lines = {} end
    function tip:SetHyperlink(link)
        scans = scans + 1
        self.link = link
        self.lines = TooltipLines(link)
        for i, text in ipairs(self.lines) do
            _G[name .. "TextLeft" .. i] = { GetText = function() return text end }
        end
        self.shown = true
        if posthooks[self] then
            posthooks[self](self, link)
        end
    end
    function tip:NumLines() return #self.lines end
    function tip:Hide() self.shown = false end
    function tip:Show() self.shown = true end
    function tip:IsShown() return self.shown end
    function tip:GetItem() return "Pyre Dagger", self.link end
    function tip:AddLine(text, r, g, b) self.lines[#self.lines + 1] = { text = text, g = g } end
    function tip:HookScript(event, fn) hooks[name][event] = fn end
    _G[name] = tip
    return tip
end

function CreateFrame(kind, name)
    if kind == "Frame" then
        local frame = { events = {} }
        function frame:RegisterEvent(event) self.events[event] = true end
        function frame:SetScript(_, fn) frame.onEvent = fn end
        _G.EventFrame = frame
        return frame
    end
    return NewTooltip(name)
end
function hooksecurefunc(tip, method, fn) posthooks[tip] = fn end
local sent = {}
function SendAddonMessage(prefix, message, channel, target) sent[#sent + 1] = { prefix, message, channel, target } end
function UnitName() return "Hero" end
WorldFrame = {}
local game = NewTooltip("GameTooltip")
local ref = NewTooltip("ItemRefTooltip")

dofile(DIR .. "LinkEffects.lua")
local debug = EmberforgeLinkEffectsDebug

local function Texts(tip)
    local texts = {}
    for _, line in ipairs(tip.lines) do
        if type(line) == "table" then
            texts[#texts + 1] = line.text
        end
    end
    return texts
end

local LINK = "|cffa335ee|Hitem:917537:0:0:0:0:0:-2001:-5:60|h[Pyre Dagger]|h|r"
local id, key = debug.Parse(LINK)
check(id == 917537 and key == "917537:-2001:4294967291", "the link's entry, suffix and seed (read unsigned) are read")
check(debug.Parse("|Hitem:2000:0:0:0:0:0:0:0:60|h") == nil, "the game's own items are left alone")

ref:SetHyperlink(LINK)
check(#sent == 1 and sent[1][1] == "EFLK" and sent[1][2] == "?917537:-2001:4294967291" and sent[1][3] == "WHISPER"
    and sent[1][4] == "Hero", "an unknown link's effects are asked of the server")
check(#Texts(ref) == 0, "nothing is added before the answer")

ref:SetHyperlink(LINK)
check(#sent == 1, "a link is asked about once")

EventFrame.onEvent(EventFrame, "CHAT_MSG_ADDON", "EFLK", "917537:-2001:4294967291:1900:40000", "WHISPER", "Hero")
local texts = Texts(ref)
check(texts[1] == "Crusader" and texts[2] == "Ironfoe's Fury" and ref.shown, "the answer adds both effects, shown")

hooks.ItemRefTooltip.OnTooltipSetItem(ref)
check(#Texts(ref) == 2, "an effect is added once per showing")

local before = scans
hooks.ItemRefTooltip.OnTooltipCleared(ref)
ref:SetHyperlink(LINK)
check(#Texts(ref) == 2 and #sent == 1, "a known link gets its lines again without asking")
check(scans == before + 1, "a known effect's line is not read again")

-- The same piece in one's bags (not a link): its effects are already on it.
hooks.GameTooltip.OnHide(game)
game.link, game.lines = LINK, TooltipLines(LINK)
hooks.GameTooltip.OnTooltipSetItem(game)
check(#Texts(game) == 0, "a piece shown from the bags gets nothing more")

EventFrame.onEvent(EventFrame, "CHAT_MSG_ADDON", "EFLK", "917000:5:7:0:0", "WHISPER", "Hero")
local other = "|Hitem:917000:0:0:0:0:0:5:7:60|h[Ember Ring]|h"
ref:SetHyperlink(other)
check(#Texts(ref) == 0, "a piece the server knows no effects for gets nothing")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
