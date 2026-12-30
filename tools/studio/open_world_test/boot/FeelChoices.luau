--!strict
-- TEST PLACE ONLY. The three camera choices the owner could not decide on, on
-- screen, so each can be switched while moving and compared. Number keys, or a
-- tap. The last three lines set up something to try them on.

local CollectionService = game:GetService("CollectionService")
local ContextActionService = game:GetService("ContextActionService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local UIKit = require(script.Parent.UI.UIKit)

local Constants = require(ReplicatedStorage:WaitForChild("Luckbound").Core.Constants)

local FeelChoices = {}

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
		if dummy:IsA("BasePart") and dummy:IsDescendantOf(Workspace) then
			params.FilterDescendantsInstances = { dummy, Players.LocalPlayer.Character :: Instance }
			local from = dummy.Position + Vector3.yAxis * GROUND_ABOVE
			local hit = Workspace:Raycast(from, Vector3.yAxis * -GROUND_BELOW, params)
			if hit then
				dummy.CFrame += Vector3.yAxis * (hit.Position.Y + dummy.Size.Y / 2 - dummy.Position.Y)
			end
		end
	end
end

function FeelChoices.init(feel: any, runLine: (string) -> ()): ()
	local function choice(name: string, title: string)
		return {
			text = function(): string
				return `{title}: <b>{feel.choice(name).Label}</b>`
			end,
			go = function()
				feel.choose(name)
			end,
		}
	end
	local function act(title: string, go: () -> ())
		return {
			text = function(): string
				return title
			end,
			go = go,
		}
	end
	local lines = {
		choice("Weight", "Camera weight"),
		choice("Hits", "Your hits"),
		choice("Fights", "In a fight"),
		act("Put enemies in front of you", function()
			runLine("/dummies 3")
			task.delay(DUMMY_WAIT_SECONDS, groundDummies)
		end),
		act("Get hit", feel.hurt),
		act("See a new place", feel.arrive),
		act("Take the enemies away", function()
			runLine("/dummies 0")
		end),
	}

	local gui = Instance.new("ScreenGui")
	gui.Name = "LuckboundFeelChoices"
	gui.ResetOnSpawn = false
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
	local card = UIKit.surface(gui, "PANEL")
	card.AnchorPoint = Vector2.new(1, 0.5)
	card.Position = UDim2.new(1, -12, 0.5, 0)
	card.Size = UDim2.fromOffset(WIDTH, #lines * LINE + PAD * 2)

	local labels: { TextLabel } = {}
	local function show()
		for i, line in lines do
			labels[i].Text = `<b>{i}</b>   {line.text()}`
		end
	end
	for i, line in lines do
		local label = UIKit.label(card, "", 14, "SECONDARY")
		label.Position = UDim2.fromOffset(PAD, PAD + (i - 1) * LINE)
		label.Size = UDim2.new(1, -PAD * 2, 0, LINE)
		labels[i] = label
		local function press()
			line.go()
			show()
		end
		local tap = Instance.new("TextButton")
		tap.BackgroundTransparency = 1
		tap.Text = ""
		tap.Size = UDim2.fromScale(1, 1)
		tap.Parent = label
		tap.Activated:Connect(press)
		ContextActionService:BindAction(`LuckboundFeel{i}`, function(_, inputState)
			if inputState == Enum.UserInputState.Begin then
				press()
			end
			return Enum.ContextActionResult.Pass
		end, false, Enum.KeyCode[({ "One", "Two", "Three", "Four", "Five", "Six", "Seven" })[i]])
	end
	show()
end

return FeelChoices
