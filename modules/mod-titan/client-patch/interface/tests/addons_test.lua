-- Offline test for the always-on Emberforge add-ons: the login screen's AddonList.lua and in-game
-- FrameXML/EmberforgeAddOns.lua against a mocked 3.3.5a add-on API. Run: lua5.1 addons_test.lua [interface dir]
local DIR = (arg and arg[1]) or "../"
local failures = 0
local function check(ok, what)
	print((ok and "ok    " or "FAIL  ") .. what)
	if not ok then
		failures = failures + 1
	end
end

-- Add-ons: enabled per character ("*" stands for a character not set on its own).
local addons, saved, entered
local function reset()
	addons = {
		{ name = "Emberforge_Classless", on = { Brannoc = false, Kael = true } },
		{ name = "Bagnon", on = { Brannoc = true, Kael = true } },
		{ name = "Emberforge_Log", on = { Brannoc = true, Kael = true } },
		{ name = "Emberforge_Runes", on = { Brannoc = true, Kael = true }, missing = true },
	}
	saved, entered = 0, 0
end
local characters = { "Brannoc", "Kael" }
local function find(addon)
	if type(addon) == "number" then
		return addons[addon]
	end
	for _, a in ipairs(addons) do
		if a.name == addon then
			return a
		end
	end
end
local function set(character, addon, value)
	local a = find(addon)
	for _, c in ipairs(characters) do
		if character == nil or character == c then
			a.on[c] = value
		end
	end
end
function GetNumAddOns() return #addons end
function GetAddOnEnableState(character, index)
	local count = 0
	for _, c in ipairs(characters) do
		if (character == nil or character == c) and addons[index].on[c] then
			count = count + 1
		end
	end
	local total = character and 1 or #characters
	return count == 0 and 0 or (count == total and 2 or 1)
end
function EnableAddOn(character, index) set(character, index, true) end
function DisableAddOn(character, index) set(character, index, false) end
function DisableAllAddOns(character)
	for i = 1, #addons do
		set(character, i, false)
	end
end
function SaveAddOns() saved = saved + 1 end
function EnterWorld() entered = entered + 1 end

-- Login screen.
reset()
function GetAddOnInfo(index)
	local a = find(index)
	if a then
		return a.name, a.name, "", nil, true, nil, "INSECURE", nil
	end
end
dofile(DIR .. "GlueXML/AddonList.lua")

check(Emberforge_IsRequiredAddOn(1) and not Emberforge_IsRequiredAddOn(2) and not Emberforge_IsRequiredAddOn(99),
	"only Emberforge_ add-ons are required")
check(Emberforge_ForceAddOns() and addons[1].on.Brannoc and saved == 1, "one off for a character: turned on and saved")
check(not Emberforge_ForceAddOns() and saved == 1, "all on: nothing saved")

DisableAddOn(nil, 1)
DisableAddOn("Kael", 3)
check(addons[1].on.Brannoc and addons[3].on.Kael, "the list's boxes cannot turn them off")
DisableAddOn(nil, 2)
check(not addons[2].on.Brannoc and not addons[2].on.Kael, "other add-ons still turn off")
DisableAddOn(3)
check(addons[3].on.Brannoc, "DisableAddOn(index), as the out-of-date dialog calls it, skips them too")

reset()
DisableAllAddOns(nil)
check(addons[1].on.Brannoc and addons[3].on.Kael and not addons[2].on.Kael, "Disable All keeps them on")
reset()
DisableAllAddOns("Kael")
check(addons[1].on.Kael and not addons[2].on.Kael and addons[2].on.Brannoc, "Disable All for one character too")

reset()
EnterWorld()
check(entered == 1 and addons[1].on.Brannoc and saved == 1, "entering the world turns them on first")

-- The add-on list greys their boxes out and says why.
local widgets = {}
local function widget(name)
	local w = widgets[name]
	if not w then
		w = { enabled = true, text = "" }
		function w:Disable() self.enabled = false end
		function w:Enable() self.enabled = true end
		function w:SetText(t) self.text = t end
		function w:SetTextColor() end
		function w:Show() end
		function w:Hide() end
		function w:SetID() end
		function w:SetTexCoord() end
		widgets[name] = w
	end
	return w
end
setmetatable(_G, { __index = function(_, k)
	if type(k) == "string" and k:find("^AddonListEntry") then
		return widget(k)
	end
end })
AddonList = { offset = 0 }
function GlueDropDownMenu_GetSelectedValue() return "All" end
ALL = "All"
function TriStateCheckbox_SetState() end
function GlueScrollFrame_Update() end
reset()
AddonList_Update()
check(not widgets.AddonListEntry1Enabled.enabled and widgets.AddonListEntry1Enabled.tooltip == EMBERFORGE_ADDON_REQUIRED,
	"an Emberforge box is greyed out")
check(widgets.AddonListEntry1Status.text == "Required by Emberforge", "and says it is required")
check(widgets.AddonListEntry2Enabled.enabled and widgets.AddonListEntry2Status.text == "", "other add-ons untouched")
widgets.AddonListEntry2Enabled.enabled = false
AddonList.offset = 0
AddonList_Update()
check(widgets.AddonListEntry2Enabled.enabled, "a reused row is enabled again for another add-on")

-- In game: the API takes an index or a name and the current character.
setmetatable(_G, nil)
reset()
local current = "Brannoc"
function GetAddOnInfo(addon)
	local a = find(addon)
	if a then
		return a.name, a.name, "", a.on[current] and 1 or nil, a.on[current] and 1 or nil,
			a.missing and "MISSING" or (not a.on[current] and "DISABLED" or nil), "INSECURE"
	end
end
function EnableAddOn(addon) set(current, addon, true) end
function DisableAddOn(addon) set(current, addon, false) end
function DisableAllAddOns()
	for i = 1, #addons do
		set(current, i, false)
	end
end
local login
function CreateFrame()
	local f = {}
	function f:RegisterEvent() end
	function f:UnregisterAllEvents() end
	function f:SetScript(_, handler) login = function() handler(f, "PLAYER_LOGIN") end end
	return f
end
local chat, reloads = {}, 0
DEFAULT_CHAT_FRAME = { AddMessage = function(_, t) chat[#chat + 1] = t end }
function ReloadUI() reloads = reloads + 1 end
addons[4].on.Brannoc = false
dofile(DIR .. "FrameXML/EmberforgeAddOns.lua")

DisableAddOn("Emberforge_Log")
DisableAddOn(3)
check(addons[3].on.Brannoc, "an add-on manager cannot turn them off")
DisableAddOn("Bagnon")
check(not addons[2].on.Brannoc, "other add-ons still turn off")
addons[2].on.Brannoc = true
DisableAllAddOns()
check(addons[3].on.Brannoc and not addons[2].on.Brannoc, "disabling all keeps them")

reset()
addons[4].on.Brannoc = false
login()
check(addons[1].on.Brannoc and reloads == 1 and chat[1]:find("Emberforge_Classless"),
	"one off at login: turned on, reloaded once")
check(not addons[4].on.Brannoc and not chat[1]:find("Emberforge_Runes"), "a missing one is not reloaded for")
login()
check(reloads == 1, "after the reload, all on: no second reload")

print(failures == 0 and "all passed" or (failures .. " failed"))
os.exit(failures == 0 and 0 or 1)
