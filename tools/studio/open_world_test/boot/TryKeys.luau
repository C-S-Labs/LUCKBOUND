--!strict
-- TEST PLACE ONLY. Number keys, or a tap, that set up something for the camera
-- to react to: enemies, a hit, a new place, another weapon.

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local UIKit = require(script.Parent.UI.UIKit)

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local Constants = require(Root.Core.Constants)

local TryKeys = {}

local START_WEAPON = "FIXTURE_SWEEP" -- what OpenWorld.server hands out
local WIDTH, LINE, PAD = 270, 26, 8
local DUMMY_WAIT_SECONDS = 0.6 -- for the server to make them and send them
local GROUND_ABOVE, GROUND_BELOW = 60, 160 -- studs, looking for the grass

--- Stands the dummies on the grass. The walking surface is made on the player's
--- computer only, so the server had to guess their height.
local function groundDummies()
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Exclude
	params.RespectCanCollide = true
	for _, dummy in CollectionService:GetTagged(Constants.NAMES.LOCK_ON_TAG) do
		local body = if dummy:IsA("Model") then dummy.PrimaryPart else nil
		if body and dummy:IsDescendantOf(Workspace) then
			params.FilterDescendantsInstances = { dummy, Players.LocalPlayer.Character :: Instance }
			local at = body.Position
			local from = at + Vector3.yAxis * GROUND_ABOVE
			local hit = Workspace:Raycast(from, Vector3.yAxis * -GROUND_BELOW, params)
			if hit then
				-- The pillar is a cylinder lying on its side: X is its height.
				local up = hit.Position.Y + body.Size.X / 2 - at.Y
				dummy:PivotTo(dummy:GetPivot() + Vector3.yAxis * up)
			end
		end
	end
end

function TryKeys.init(feel: any, runLine: (string) -> ()): ()
	local weapons, held = {}, 1
	for id in require(Root.Content.Weapons) :: any do
		table.insert(weapons, id)
	end
	table.sort(weapons, function(a, b)
		return (a == START_WEAPON) and b ~= START_WEAPON or (b ~= START_WEAPON and a < b)
	end)
	local lines = {
		{
			text = "Put enemies in front of you",
			go = function()
				runLine("/combatdummies 3")
				task.delay(DUMMY_WAIT_SECONDS, groundDummies)
			end,
		},
		{ text = "Get hit", go = feel.hurt },
		{ text = "See a new place", go = feel.arrive },
		{
			text = "Take the enemies away",
			go = function()
				runLine("/combatdummies 0")
			end,
		},
		{
			text = "Next weapon",
			go = function()
				held = held % #weapons + 1
				runLine("/equipweapon " .. weapons[held])
			end,
		},
	}
	local keys = {
		Enum.KeyCode.One,
		Enum.KeyCode.Two,
		Enum.KeyCode.Three,
		Enum.KeyCode.Four,
		Enum.KeyCode.Five,
	}

	local gui = Instance.new("ScreenGui")
	gui.Name = "LuckboundTryKeys"
	gui.ResetOnSpawn = false
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	local card = UIKit.surface(gui, "PANEL")
	card.AnchorPoint = Vector2.new(1, 0.5)
	card.Position = UDim2.new(1, -12, 0.5, 0)
	card.Size = UDim2.fromOffset(WIDTH, #lines * LINE + PAD * 2)

	for i, line in lines do
		local label = UIKit.label(card, `<b>{i}</b>   {line.text}`, 14, "SECONDARY")
		label.Position = UDim2.fromOffset(PAD, PAD + (i - 1) * LINE)
		label.Size = UDim2.new(1, -PAD * 2, 0, LINE)
		local tap = Instance.new("TextButton")
		tap.BackgroundTransparency = 1
		tap.Text = ""
		tap.Size = UDim2.fromScale(1, 1)
		tap.Parent = label
		tap.Activated:Connect(line.go)
		ContextActionService:BindAction(`LuckboundTry{i}`, function(_, inputState)
			if inputState == Enum.UserInputState.Begin then
				line.go()
			end
			return Enum.ContextActionResult.Pass
		end, false, keys[i])
	end
end

return TryKeys
