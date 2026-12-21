-- Emberforge: Dungeon Difficulty and Raid Difficulty in the portrait's menu from the level cap (60). Blizzard's
-- UnitPopup_HideButtons hides both below level 65 (Wrath's heroics) while the difficulty is the first, so at our cap
-- nobody could ever pick Heroic. Hooked after it: the two entries shown again from MAX_LEVEL on. Everything else the
-- menu does with them (greyed out in an instance, the leader's choice in a group) is Blizzard's, unchanged.
-- Loaded from SpellBookFrame.xml, before UnitPopup.lua: hooked once the interface has loaded.
local MAX_LEVEL = 60;

local function ShowDifficulties()
	local dropdownMenu = UIDROPDOWNMENU_INIT_MENU;
	local menu = dropdownMenu and UnitPopupMenus[dropdownMenu.which];
	if ( not menu or UnitLevel("player") < MAX_LEVEL ) then
		return;
	end
	for index, value in ipairs(menu) do
		if ( value == "DUNGEON_DIFFICULTY" or value == "RAID_DIFFICULTY" ) then
			UnitPopupShown[UIDROPDOWNMENU_MENU_LEVEL][index] = 1;
		end
	end
end

local loader = CreateFrame("Frame");
loader:RegisterEvent("PLAYER_LOGIN");
loader:SetScript("OnEvent", function(self)
	self:UnregisterAllEvents();
	if ( UnitPopup_HideButtons ) then
		hooksecurefunc("UnitPopup_HideButtons", ShowDifficulties);
	end
end);
