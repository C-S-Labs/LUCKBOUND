--!strict
-- The spots of light a lens shows when it looks at the sun: a few faint
-- circles on the line from the sun through the middle of the picture. Drawn by
-- LensController, which decides how strong they are. Numbers in
-- GameConfig.Lens.Sun.

local Players = game:GetService("Players")

local SunSpots = {}

export type Spots = { set: (strength: number, x: number, y: number) -> (), destroy: () -> () }

--- Starts unseen.
function SunSpots.new(name: string, spots: { any }): Spots
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = -5 -- behind every menu and bar
	gui.Enabled = false

	local drawn: { { Frame: Frame, Along: number, Solid: number } } = {}
	for _, spot in spots do
		local frame = Instance.new("Frame")
		frame.Active = false
		frame.AnchorPoint = Vector2.new(0.5, 0.5)
		frame.BorderSizePixel = 0
		frame.BackgroundColor3 = Color3.new(spot.Color.R, spot.Color.G, spot.Color.B)
		frame.Size = UDim2.fromScale(spot.Size, spot.Size)
		frame.SizeConstraint = Enum.SizeConstraint.RelativeYY
		local corner = Instance.new("UICorner")
		corner.CornerRadius = UDim.new(0.5, 0)
		corner.Parent = frame
		-- Brighter to one side, as a reflection in glass is.
		local gradient = Instance.new("UIGradient")
		gradient.Rotation = 50
		gradient.Transparency = NumberSequence.new(0.1, 0.75)
		gradient.Parent = frame
		frame.Parent = gui
		table.insert(drawn, { Frame = frame, Along = spot.Along, Solid = spot.Solid })
	end
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	return {
		--- `x`, `y`: where the sun is, 0 to 1 across and down the screen.
		set = function(strength: number, x: number, y: number)
			gui.Enabled = strength > 0
			if strength <= 0 then
				return
			end
			for _, spot in drawn do
				spot.Frame.Position =
					UDim2.fromScale(x + (0.5 - x) * spot.Along, y + (0.5 - y) * spot.Along)
				spot.Frame.BackgroundTransparency = 1 - spot.Solid * strength
			end
		end,
		destroy = function()
			gui:Destroy()
		end,
	}
end

return SunSpots
