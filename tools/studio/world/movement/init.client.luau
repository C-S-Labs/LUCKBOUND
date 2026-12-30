--!strict
-- Local Studio movement walk. Uses exactly the game's controller modules.
if not game:GetService("RunService"):IsStudio() then
	return
end
local player = game:GetService("Players").LocalPlayer
local chat = game:GetService("TextChatService")
local cas = game:GetService("ContextActionService")
local controllers = script:WaitForChild("Controllers")
local locomotion = require(controllers.LocomotionController)
local equipment = require(controllers.EquipmentController)
local combat = require(controllers.CombatController)
local Review = require(script:WaitForChild("ReviewKit") :: ModuleScript)
local gui = Instance.new("ScreenGui")
gui.Name = "MovementReview"
gui.ResetOnSpawn = false
gui.IgnoreGuiInset = true
gui.Parent = player:WaitForChild("PlayerGui")
local ui = Review.mount(gui, true)
ui.progress("Loading the continent")
local models = script.Parent:WaitForChild("WorldModels")
local targets = {
	"East road",
	"Wayhaven",
	"Bellmeadow",
	"Tideharbor",
	"Reedwick",
	"Highwatch",
	"Rimeford",
	"Cinder Quay",
	"Saffron Wells",
}
local current = 1
local function point(): BasePart?
	local c = player.Character
	return c and c:FindFirstChild("HumanoidRootPart") :: BasePart?
end
local function travel(idx: number)
	-- Use the review place's own server-side /go command and clear-spot checks.
	local go = chat:FindFirstChild("go")
	local channels = chat:FindFirstChild("TextChannels")
	local general = channels and channels:FindFirstChild("RBXGeneral")
	if not go or not go:IsA("TextChatCommand") or not go.Enabled or not general or not general:IsA("TextChannel") then
		ui.status.Text = "Use /go followed by a town name in Studio chat"
		return
	end
	current = (idx - 1) % #targets + 1
	ui.reset()
	ui.forget()
	ui.menu.Visible = false
	ui.jump.Text = targets[current] .. "    M"
	general:SendAsync("/go " .. targets[current])
end
for i, name in targets do
	local b = Instance.new("TextButton")
	b.Text = name
	b.TextColor3 = Color3.fromRGB(218, 239, 239)
	b.Font = Enum.Font.GothamMedium
	b.TextSize = 16
	b.BackgroundColor3 = Color3.fromRGB(30, 44, 54)
	b.Size = UDim2.fromOffset(186, 99)
	b.Position = UDim2.fromOffset(15 + 200 * ((i - 1) % 3), 18 + 117 * math.floor((i - 1) / 3))
	b.Parent = ui.menu
	local corner = Instance.new("UICorner")
	corner.Parent = b
	b.Activated:Connect(function()
		travel(i)
	end)
end
local function shot(name: string, back: number, up: number, fov: number)
	local root = point()
	if root then
		local at = root.Position
		local look = root.CFrame.LookVector
		ui.look(name, at - look * back + Vector3.yAxis * up, if name == "Map" then at else at + look * 2, fov)
	end
end
ui.jump.Text = targets[1] .. "    M"
ui.bind({
	map = function()
		shot("Map", 0, 1050, 65)
	end,
	wide = function()
		shot("Scene", 22, 11, 64)
	end,
	detail = function()
		shot("Detail", -11, 2, 40)
	end,
	previous = function()
		travel(current - 1)
	end,
	next = function()
		travel(current + 1)
	end,
})
-- The viewer owns the mouse, Q and Ctrl only while it has the camera.
cas:BindActionAtPriority(
	"MovementReviewCamera",
	function()
		return if ui.view() ~= "" then Enum.ContextActionResult.Sink else Enum.ContextActionResult.Pass
	end,
	false,
	Enum.ContextActionPriority.High.Value,
	Enum.KeyCode.Q,
	Enum.KeyCode.LeftControl,
	Enum.UserInputType.MouseButton1,
	Enum.UserInputType.MouseButton2
)
-- Local slow-walk preview. Restore the previous pace whenever normal play
-- takes over, including movement actions, a different camera or losing focus.
local input = game:GetService("UserInputService")
local movementRules = require(game:GetService("ReplicatedStorage").Luckbound.Core.LocomotionCore)
local walkFraction = 0.2
local walking: Humanoid? = nil
local priorSpeed = 0
local focused = true

local function releaseWalk()
	local h = walking
	walking = nil
	if h and h.Parent and math.abs(h.WalkSpeed - priorSpeed * walkFraction) < 1e-4 then
		h.WalkSpeed = priorSpeed
	end
end

input.WindowFocusReleased:Connect(function()
	focused = false
	releaseWalk()
end)
input.WindowFocused:Connect(function()
	focused = true
end)
player.CharacterRemoving:Connect(releaseWalk)

game:GetService("RunService").PreSimulation:Connect(function()
	local character = player.Character
	local h = character and character:FindFirstChildOfClass("Humanoid")
	if
		not h
		or not focused
		or not input:IsKeyDown(Enum.KeyCode.LeftAlt)
		or not input:IsKeyDown(Enum.KeyCode.W)
		or input:IsKeyDown(Enum.KeyCode.LeftShift)
		or input:GetFocusedTextBox()
		or ui.view() ~= ""
		or movementRules.motionMode(locomotion.get(), os.clock()) ~= "GROUND"
	then
		releaseWalk()
		return
	end
	if walking ~= h then
		releaseWalk()
		walking = h
		priorSpeed = h.WalkSpeed
		h.WalkSpeed = priorSpeed * walkFraction
	end
end)

locomotion.init({})
require(controllers.LockOnController).init({ Locomotion = locomotion })
equipment.init()
require(controllers.WeaponDissolveController).init()
combat.init({ Locomotion = locomotion, Equipment = equipment })
player.CharacterAdded:Connect(function()
	ui.reset()
	ui.forget()
end)
local started = os.clock()
while os.clock() - started < 25 do
	local n = models:GetAttribute("Requested") or 0
	local ready = models:GetAttribute("Drawn") or 0
	ui.progress("Drawing the continent", ready, math.max(n, 1))
	if point() and n > 0 and ready >= n and os.clock() - started > 2 then
		break
	end
	task.wait(0.2)
end
ui.finish("Left Alt + W  Walk    /    M1  Draw or attack    /    Ctrl  Shoulder    /    Q  Dodge    /    H  Stow")
