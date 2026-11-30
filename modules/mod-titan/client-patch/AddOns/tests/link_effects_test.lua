-- Offline test for Emberforge_Firepit's LinkEffects.lua: a linked piece's extra effects (the link's second and third
-- gem fields) become lines on its tooltip, worded as the client words the enchantment.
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
local function NewTooltip(name)
    local tip = { name = name, lines = {}, link = nil, shown = false }
    function tip:SetOwner() end
    function tip:ClearLines() self.lines = {} end
    function tip:SetHyperlink(link)
        scans = scans + 1
        self.lines = TooltipLines(link)
        for i, text in ipairs(self.lines) do
            _G[name .. "TextLeft" .. i] = { GetText = function() return text end }
        end
    end
    function tip:NumLines() return #self.lines end
    function tip:Hide() self.shown = false end
    function tip:Show() self.shown = true end
    function tip:GetItem() return "Pyre Dagger", self.link end
    function tip:AddLine(text, r, g, b) self.lines[#self.lines + 1] = { text = text, g = g } end
    function tip:HookScript(event, fn) hooks[name] = fn end
    _G[name] = tip
    return tip
end

function CreateFrame(_, name) return NewTooltip(name) end
WorldFrame = {}
NewTooltip("GameTooltip")
local ref = NewTooltip("ItemRefTooltip")

dofile(DIR .. "LinkEffects.lua")
local debug = EmberforgeLinkEffectsDebug

local id, second, third = debug.Parse("|cffa335ee|Hitem:917537:0:0:1900:40000:0:-2001:1234:60|h[Pyre Dagger]|h|r")
check(id == 917537 and second == 1900 and third == 40000, "the link's second and third gem fields are read")

ref.link = "|cffa335ee|Hitem:917537:0:0:1900:40000:0:-2001:1234:60|h[Pyre Dagger]|h|r"
ref.lines = {}
hooks.ItemRefTooltip(ref)
local texts = {}
for _, line in ipairs(ref.lines) do
    texts[#texts + 1] = type(line) == "table" and line.text or line
end
check(texts[1] == "Crusader" and texts[2] == "Ironfoe's Fury" and ref.shown, "both effects get their lines, shown")

local before = scans
ref.lines = {}
hooks.ItemRefTooltip(ref)
check(scans == before, "a known effect's line is not read again")

ref.link = "|cffa335ee|Hitem:917537:0:0:0:0:0:-2001:1234:60|h[Pyre Dagger]|h|r"
ref.lines, ref.shown = {}, false
hooks.ItemRefTooltip(ref)
check(#ref.lines == 0 and not ref.shown, "a piece with no effect in its link gets nothing")

ref.link = "|cff1eff00|Hitem:2000:0:0:1900:0:0:0:0:60|h[Someone's Sword]|h|r"
ref.lines = {}
hooks.ItemRefTooltip(ref)
check(#ref.lines == 0, "the game's own items are left alone")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
