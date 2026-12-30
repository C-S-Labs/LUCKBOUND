--!strict
-- A soft tint round the edges of the screen: four gradient strips, no image to
-- load. The middle of the picture, where fights are read, is never covered.

local Players = game:GetService("Players")

local ScreenEdges = {}

-- How far each strip reaches in, as a share of the screen.
local ACROSS, DOWN = 0.3, 0.36

local STRIPS = {
	{ At = UDim2.fromScale(0, 0), Size = UDim2.fromScale(ACROSS, 1), Turn = 0 },
	{ At = UDim2.fromScale(1 - ACROSS, 0), Size = UDim2.fromScale(ACROSS, 1), Turn = 180 },
	{ At = UDim2.fromScale(0, 0), Size = UDim2.fromScale(1, DOWN), Turn = 90 },
	{ At = UDim2.fromScale(0, 1 - DOWN), Size = UDim2.fromScale(1, DOWN), Turn = 270 },
}

export type Edges = { set: (strength: number) -> (), destroy: () -> () }

--- `order` is the ScreenGui's DisplayOrder. Starts unseen.
function ScreenEdges.new(name: string, color: Color3, order: number): Edges
	local gui = Instance.new("ScreenGui")
	gui.Name = name
	gui.IgnoreGuiInset = true
	gui.ResetOnSpawn = false
	gui.DisplayOrder = order
	gui.Enabled = false

	local strips: { Frame } = {}
	for _, strip in STRIPS do
		local frame = Instance.new("Frame")
		frame.Active = false
		frame.BorderSizePixel = 0
		frame.BackgroundColor3 = color
		frame.Position = strip.At
		frame.Size = strip.Size
		local gradient = Instance.new("UIGradient")
		gradient.Rotation = strip.Turn
		gradient.Transparency = NumberSequence.new({
			NumberSequenceKeypoint.new(0, 0),
			NumberSequenceKeypoint.new(0.35, 0.55),
			NumberSequenceKeypoint.new(0.7, 0.9),
			NumberSequenceKeypoint.new(1, 1),
		})
		gradient.Parent = frame
		frame.Parent = gui
		table.insert(strips, frame)
	end
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	local shown = 0
	return {
		--- 0 = gone, 1 = solid at the very edge.
		set = function(strength: number)
			local want = math.clamp(strength, 0, 1)
			if math.abs(want - shown) < 0.004 and (want > 0 or shown == 0) then
				return
			end
			shown = want
			gui.Enabled = want > 0
			for _, frame in strips do
				frame.BackgroundTransparency = 1 - want
			end
		end,
		destroy = function()
			gui:Destroy()
		end,
	}
end

return ScreenEdges
