-- Emberforge: the Emberforge_* add-ons are part of the game, so they are always on (the login screen turns them back
-- on, see GlueXML/AddonList.lua). In game nothing may turn them off (an add-on manager calling DisableAddOn), and one
-- found off at login (a character the login screen did not cover, AddOns.txt edited by hand) is turned on and the
-- interface reloaded once to load it. Loaded from SpellBookFrame.xml, before any add-on.
local function IsEmberforgeAddOn(addon)
	local name = addon and GetAddOnInfo(addon);
	return name ~= nil and string.find(name, "^Emberforge_") ~= nil;
end

local BlizzardDisableAddOn, BlizzardDisableAllAddOns = DisableAddOn, DisableAllAddOns;

function DisableAddOn(addon, ...)
	if ( IsEmberforgeAddOn(addon) ) then
		return;
	end
	return BlizzardDisableAddOn(addon, ...);
end

function DisableAllAddOns(...)
	BlizzardDisableAllAddOns(...);
	for i=1, GetNumAddOns() do
		if ( IsEmberforgeAddOn(i) ) then
			EnableAddOn(i);
		end
	end
end

local watcher = CreateFrame("Frame");
watcher:RegisterEvent("PLAYER_LOGIN");
watcher:SetScript("OnEvent", function(self)
	self:UnregisterAllEvents();
	local turnedOn = {};
	for i=1, GetNumAddOns() do
		local name, title, _, enabled, _, reason = GetAddOnInfo(i);
		if ( IsEmberforgeAddOn(i) and not enabled and reason ~= "MISSING" ) then
			EnableAddOn(i);
			turnedOn[#turnedOn + 1] = name;
		end
	end
	-- Now enabled, so the reload loads them and this does not run again.
	if ( #turnedOn > 0 ) then
		DEFAULT_CHAT_FRAME:AddMessage("|cffff8a3dEmberforge:|r turning required add-ons back on ("
			..table.concat(turnedOn, ", ").."), reloading the interface.");
		ReloadUI();
	end
end);
