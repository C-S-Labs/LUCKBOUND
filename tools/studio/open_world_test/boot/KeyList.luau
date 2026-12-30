--!strict
-- TEST PLACE ONLY. The keys, on screen, so nobody has to remember them. Not
-- drawn on a phone, where the buttons are on screen already.

local Players = game:GetService("Players")
local UserInputService = game:GetService("UserInputService")

local UIKit = require(script.Parent.UI.UIKit)

local KeyList = {}

local KEYS = {
	{ "Click", "draw, then attack" },
	{ "Right click", "heavy attack" },
	{ "H", "put the weapon away" },
	{ "Z", "one or two hands" },
	{ "Q", "roll" },
	{ "Shift", "sprint" },
	{ "B", "slow walk" },
	{ "Ctrl", "face the camera" },
	{ "Middle mouse", "lock on" },
	{ "Left Alt", "free the mouse" },
	{ "F4", "dev panel" },
}
local WIDTH, LINE, PAD = 190, 18, 8

function KeyList.init(): ()
	if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then
		return
	end
	local gui = Instance.new("ScreenGui")
	gui.Name = "LuckboundTestKeys"
	gui.ResetOnSpawn = false
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	local card = UIKit.surface(gui, "PANEL")
	card.Active = false
	card.AnchorPoint = Vector2.new(0, 1)
	card.Position = UDim2.new(0, 12, 1, -12)
	card.Size = UDim2.fromOffset(WIDTH, #KEYS * LINE + PAD * 2)
	for i, key in KEYS do
		local line = UIKit.label(card, `<b>{key[1]}</b>  {key[2]}`, 13, "SECONDARY")
		line.Position = UDim2.fromOffset(PAD, PAD + (i - 1) * LINE)
		line.Size = UDim2.new(1, -PAD * 2, 0, LINE)
	end
end

return KeyList
