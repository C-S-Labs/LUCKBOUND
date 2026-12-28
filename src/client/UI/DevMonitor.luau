--!strict
-- The developer panel's PERFORMANCE page: what the game costs right now, as
-- live graphs. It samples only while it is on screen, so watching performance
-- never becomes part of it.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local DevCore = require(Root.Core.DevCore)
local GameConfig = require(Root.Core.GameConfig)
local UITheme = require(Root.Core.UITheme)

local DevWidgets = require(script.Parent.DevWidgets)
local Style = require(script.Parent.Sigil.SigilStyle)
local UIKit = require(script.Parent.UIKit)

local DevMonitor = {}

local DEBUG = GameConfig.Debug
local S = UITheme.Space

-- Counted from the frames themselves, between one sample and the next.
local frames, longest, passed = 0, 0, 0
local fps, worst = 60, 0

type Gauge = {
	Label: string,
	Unit: string,
	Read: () -> number,
	Floor: number, -- the graph's scale never shrinks below this
	Good: ((number) -> boolean)?, -- false paints the number as a warning
}

local function stat(name: string, times: number?): () -> number
	return function()
		return ((Stats :: any)[name] :: number) * (times or 1)
	end
end

local GAUGES: { Gauge } = {
	{
		Label = "Frames per second",
		Unit = "fps",
		Floor = 60,
		Read = function()
			return fps
		end,
		Good = function(v)
			return v >= 50
		end,
	},
	{
		Label = "Slowest frame",
		Unit = "ms",
		Floor = 33,
		Read = function()
			return worst * 1000
		end,
		Good = function(v)
			return v <= 34
		end,
	},
	{
		Label = "Drawing, processor",
		Unit = "ms",
		Floor = 16,
		Read = stat("RenderCPUFrameTime", 1000),
	},
	{
		Label = "Drawing, graphics card",
		Unit = "ms",
		Floor = 16,
		Read = stat("RenderGPUFrameTime", 1000),
	},
	{ Label = "Triangles", Unit = "", Floor = 100000, Read = stat("SceneTriangleCount") },
	{
		Label = "Triangles for shadows",
		Unit = "",
		Floor = 100000,
		Read = stat("ShadowsTriangleCount"),
	},
	{ Label = "Draw calls", Unit = "", Floor = 200, Read = stat("SceneDrawcallCount") },
	{ Label = "Physics step", Unit = "ms", Floor = 4, Read = stat("PhysicsStepTimeMs") },
	{
		Label = "Memory",
		Unit = "MB",
		Floor = 500,
		Read = function()
			return Stats:GetTotalMemoryUsageMb()
		end,
	},
	{ Label = "Objects", Unit = "", Floor = 1000, Read = stat("InstanceCount") },
	{
		Label = "Ping",
		Unit = "ms",
		Floor = 100,
		Read = function()
			return Players.LocalPlayer:GetNetworkPing() * 2000
		end,
		Good = function(v)
			return v < 200
		end,
	},
	{ Label = "Data received", Unit = "KB/s", Floor = 20, Read = stat("DataReceiveKbps", 1 / 8) },
}

--- The frame rate over the last sample, for the panel's footer.
function DevMonitor.fps(): number
	return fps
end

--- Counts frames; the panel runs it while it is open.
function DevMonitor.count(dt: number)
	frames += 1
	passed += dt
	longest = math.max(longest, dt)
	if passed >= 0.5 then
		fps, worst = frames / passed, longest
		frames, longest, passed = 0, 0, 0
	end
end

function DevMonitor.build(parent: Instance): DevWidgets.Page
	local page = DevWidgets.box(parent)
	local list = DevWidgets.column(page, 0)
	local grid = DevWidgets.grid(list, 210, 104)

	local update: { () -> () } = {}
	for i, gauge in GAUGES do
		-- A reading this client may not take is left out, not shown as zero.
		local readable = pcall(gauge.Read)
		if readable then
			local card = UIKit.surface(grid, "RAISED")
			card.LayoutOrder = i
			card.BackgroundTransparency = 0.15
			DevWidgets.text(
				card,
				gauge.Label,
				12,
				"SECONDARY",
				UDim2.fromOffset(S.MD, S.SM),
				UDim2.new(1, -S.MD * 2, 0, 16)
			)
			local number = DevWidgets.text(
				card,
				"",
				22,
				nil,
				UDim2.fromOffset(S.MD, S.SM + 16),
				UDim2.new(1, -S.MD * 2, 0, 26)
			)
			number.Font = Style.Fonts.Label
			local peak = DevWidgets.text(
				card,
				"",
				11,
				"MUTED",
				UDim2.fromOffset(S.MD, S.SM + 20),
				UDim2.new(1, -S.MD * 2, 0, 20)
			)
			peak.TextXAlignment = Enum.TextXAlignment.Right
			local plot =
				DevWidgets.box(card, UDim2.new(1, -S.MD * 2, 0, 40), UDim2.new(0, S.MD, 1, -48))
			local base = UIKit.divider(plot)
			base.AnchorPoint = Vector2.new(0, 1)
			base.Position = UDim2.fromScale(0, 1)
			local line = Instance.new("Path2D")
			line.Thickness = 2
			line.Color3 = Style.tone("system")
			line.Parent = plot

			local samples: { number } = {}
			table.insert(update, function()
				local value = gauge.Read()
				table.insert(samples, value)
				if #samples > DEBUG.MonitorSamples then
					table.remove(samples, 1)
				end
				local high = gauge.Floor
				local most = 0
				for _, sample in samples do
					high = math.max(high, sample)
					most = math.max(most, sample)
				end
				local points = {}
				for k, sample in samples do
					points[k] = Path2DControlPoint.new(
						UDim2.fromScale(
							1 - (#samples - k) / (DEBUG.MonitorSamples - 1),
							1 - math.clamp(sample / high, 0, 1)
						)
					)
				end
				line:SetControlPoints(points)
				local good = gauge.Good == nil or (gauge.Good :: any)(value)
				local text = DevCore.number(if value >= 10 then math.round(value) else value)
				number.Text = if gauge.Unit ~= "" then `{text} {gauge.Unit}` else text
				number.TextColor3 = if good then UITheme.TextPrimary else UITheme.AccentWarn
				line.Color3 = if good then Style.tone("system") else UITheme.AccentWarn
				peak.Text = `most {DevCore.number(if most >= 10 then math.round(most) else most)}`
			end)
		end
	end

	local running: RBXScriptConnection? = nil
	local since = 0
	return {
		Frame = page,
		Shown = function()
			running = RunService.Heartbeat:Connect(function(dt)
				since += dt
				if since >= 1 / DEBUG.MonitorHz then
					since = 0
					for _, fn in update do
						fn()
					end
				end
			end)
		end,
		Hidden = function()
			if running then
				running:Disconnect()
				running = nil
			end
		end,
	}
end

return DevMonitor
