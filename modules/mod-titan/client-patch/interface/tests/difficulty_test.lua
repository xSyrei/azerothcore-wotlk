-- Offline test for FrameXML/EmberforgeDifficulty.lua: Dungeon and Raid Difficulty shown in the player's portrait
-- menu from level 60, against Blizzard's own hiding (below 65) mocked. Run: lua5.1 difficulty_test.lua [interface dir]
local DIR = (arg and arg[1]) or "../"
local failures = 0
local function check(ok, what)
	print((ok and "ok    " or "FAIL  ") .. what)
	if not ok then
		failures = failures + 1
	end
end

local level, onEvent, frame = 60, nil, nil
UnitPopupMenus = { SELF = { "SET_FOCUS", "LOOT_METHOD", "DUNGEON_DIFFICULTY", "RAID_DIFFICULTY", "CANCEL" } }
UnitPopupShown = { {} }
UIDROPDOWNMENU_MENU_LEVEL = 1
UIDROPDOWNMENU_INIT_MENU = { which = "SELF" }
function UnitLevel() return level end
function CreateFrame()
	frame = { RegisterEvent = function() end, UnregisterAllEvents = function() end,
		SetScript = function(_, _, f) onEvent = f end }
	return frame
end
-- Blizzard's: every entry shown, then the two difficulties hidden below 65 (the difficulty the first).
function UnitPopup_HideButtons()
	for index, value in ipairs(UnitPopupMenus[UIDROPDOWNMENU_INIT_MENU.which]) do
		UnitPopupShown[1][index] = 1
		if (value == "DUNGEON_DIFFICULTY" or value == "RAID_DIFFICULTY") and UnitLevel("player") < 65 then
			UnitPopupShown[1][index] = 0
		end
	end
end
function hooksecurefunc(name, hook)
	local original = _G[name]
	_G[name] = function(...) original(...) hook(...) end
end

dofile(DIR .. "FrameXML/EmberforgeDifficulty.lua")
onEvent(frame, "PLAYER_LOGIN")
UnitPopup_HideButtons()
check(UnitPopupShown[1][3] == 1 and UnitPopupShown[1][4] == 1, "level 60: both difficulties shown")
check(UnitPopupShown[1][1] == 1 and UnitPopupShown[1][5] == 1, "level 60: the rest untouched")
level = 45
UnitPopup_HideButtons()
check(UnitPopupShown[1][3] == 0 and UnitPopupShown[1][4] == 0, "level 45: still hidden (Blizzard's)")
if failures > 0 then
	print(failures .. " failed")
	os.exit(1)
end
print("all passed")
