--!strict
-- TEST PLACE ONLY. Starts the game's own movement, camera, lock-on and
-- developer panel in the open world. Controllers/ and UI/ are mounted beneath
-- this script from src/client by build.py, so what runs here is the game's
-- code, not a copy. Modelled on src/client/init.client.luau, without the
-- loading screen, the hub and its menus.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
-- Wait for the server to publish remotes before any controller binds to them.
Root:WaitForChild("Net")
local Constants = require(Root.Core.Constants)

local Controllers = script.Controllers
local UI = script.UI

local StateController = require(Controllers.StateController)
local SettingsController = require(Controllers.SettingsController)
local CameraController = require(Controllers.CameraController)
local LocomotionController = require(Controllers.LocomotionController)
local LockOnController = require(Controllers.LockOnController)
local LensController = require(Controllers.LensController)
local DebugCommands = require(Controllers.DebugCommands)
local DevPanel = require(UI.DevPanel)
local Vitals = require(UI.Vitals)
local KeyList = require(script.KeyList)
local PracticeSwing = require(script.PracticeSwing)

local WORLD_TIMEOUT_SECONDS = 120

-- The valley builds itself round the player first and says when it can be
-- walked on; until then the character is held still.
local valley = Workspace:WaitForChild("Valley")
local player = Players.LocalPlayer
local function standing(): boolean
	local status = valley:GetAttribute("Status")
	local character = player.Character
	return (status == "ready" or status == "all in")
		and character ~= nil
		and character:GetAttribute(Constants.NAMES.SIZED_ATTRIBUTE) == true
end
local began = os.clock()
while not standing() do
	if os.clock() - began > WORLD_TIMEOUT_SECONDS then
		warn("[OpenWorldTest] the world never said it was ready; starting anyway")
		break
	end
	task.wait(0.1)
end

StateController.init()
SettingsController.init()
CameraController.init()
CameraController.setView("SHOULDER")
Vitals.init()
LocomotionController.init({ Vitals = Vitals })
LockOnController.init({ Locomotion = LocomotionController })
-- On trial here only: the game itself starts with it off. /lens switches it.
LensController.setQuality("FULL")
LensController.init({ Fighting = LocomotionController.fighting, Target = LockOnController.aim })
DebugCommands.init()
DevPanel.init()
KeyList.init()
PracticeSwing.init(LocomotionController)

print("[OpenWorldTest] client ready")
