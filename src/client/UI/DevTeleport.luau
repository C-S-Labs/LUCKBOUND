--!strict
-- The developer panel's TELEPORT page: everywhere you can go, in one list you
-- can type into. Players, named places, the pieces of the map you are on, and
-- spots you saved yourself, each with how far away it is right now.
-- What a jump does is Controllers/DevTools; this only lists and asks.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local DevCore = require(Root.Core.DevCore)
local UITheme = require(Root.Core.UITheme)

local Controllers = script.Parent.Parent.Controllers
local DebugCommands = require(Controllers.DebugCommands)
local DevTools = require(Controllers.DevTools)
local DevWidgets = require(script.Parent.DevWidgets)
local Style = require(script.Parent.Sigil.SigilStyle)
local UIKit = require(script.Parent.UIKit)

local DevTeleport = {}

local S = UITheme.Space
local player = Players.LocalPlayer

type Stop = {
	Name: string,
	Note: string,
	Where: () -> Vector3?,
	Go: () -> (),
	Face: number?, -- a player's id, for their picture
	Extra: { Text: string, Style: string?, Do: () -> () }?,
}

function DevTeleport.build(parent: Instance, say: (string, boolean) -> ()): DevWidgets.Page
	local page = DevWidgets.box(parent)
	local filter = ""
	local draw: () -> ()

	local top = DevWidgets.box(page, UDim2.new(1, 0, 0, DevWidgets.FIELD))
	local searchFrame = DevWidgets.field(top, "Where to?", function(text)
		filter = text
		draw()
	end)
	searchFrame.Size = UDim2.new(0.5, -S.XS, 1, 0)
	local exactFrame, exact
	exactFrame, exact = DevWidgets.field(top, "x, y, z  then Enter", nil, function(text)
		local at = DevCore.numbers(text, 3)
		if at then
			DebugCommands.run("tpxyz", { `{at[1]}`, `{at[2]}`, `{at[3]}` })
			exact.Text = ""
		elseif text ~= "" then
			say("coordinates look like this: 120, 40, -300", false)
		end
	end)
	exactFrame.Position = UDim2.new(0.5, S.XS, 0, 0)
	exactFrame.Size = UDim2.new(0.5, -S.XS, 1, 0)

	local tools = DevWidgets.flow(page)
	tools.Position = UDim2.fromOffset(0, DevWidgets.FIELD + S.SM)
	local function tool(text: string, style: string?, fn: () -> ()): TextButton
		return DevWidgets.fitted(DevWidgets.chip(tools, text, style, fn))
	end
	tool("Save this spot", "PRIMARY", function()
		DebugCommands.run("savespot", {})
	end)
	local back = tool("Go back", nil, function()
		DebugCommands.run("back", {})
	end)
	local click = tool("Click to teleport", nil, function()
		DebugCommands.run("clicktp", {})
	end)

	local list = DevWidgets.column(page, S.SM)
	local function fit()
		local y = DevWidgets.FIELD
			+ S.SM * 2
			+ tools.AbsoluteSize.Y / math.max(UIKit.scaleOf(page), 0.01)
		list.Position = UDim2.fromOffset(0, y)
		list.Size = UDim2.new(1, 0, 1, -y)
	end
	tools:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()

	local distances: { { Label: TextLabel, Stop: Stop } } = {}

	local function card(holder: Instance, stop: Stop, order: number)
		local button = Instance.new("TextButton")
		button.AutoButtonColor = false
		button.Text = ""
		button.BorderSizePixel = 0
		button.LayoutOrder = order
		button.BackgroundColor3 = UITheme.RaisedColor
		button.BackgroundTransparency = 0.15
		button.Parent = holder
		local stroke = UITheme.stroke(button, Style.Violet, 1)
		stroke.Transparency = 0.6
		local inset = S.MD
		if stop.Face then
			local face = Instance.new("ImageLabel")
			face.BackgroundColor3 = Style.Indigo
			face.BorderSizePixel = 0
			face.Position = UDim2.fromOffset(S.SM, S.SM)
			face.Size = UDim2.fromOffset(34, 34)
			face.Image = `rbxthumb://type=AvatarHeadShot&id={stop.Face}&w=48&h=48`
			face.Parent = button
			inset = S.SM + 34 + S.SM
		end
		local wide = if stop.Extra then 76 else 0
		local name = DevWidgets.text(
			button,
			stop.Name,
			14,
			nil,
			UDim2.fromOffset(inset, 7),
			UDim2.new(1, -inset - wide - S.SM, 0, 18)
		)
		name.Font = Style.Fonts.Label
		local note = DevWidgets.text(
			button,
			stop.Note,
			12,
			"MUTED",
			UDim2.fromOffset(inset, 26),
			UDim2.new(1, -inset - wide - S.SM, 0, 16)
		)
		table.insert(distances, { Label = note, Stop = stop })
		button.MouseEnter:Connect(function()
			UIKit.tween(button, UITheme.Motion.Quick, { BackgroundTransparency = 0 })
			UIKit.tween(stroke, UITheme.Motion.Quick, {
				Color = Style.tone("system"),
				Transparency = 0.3,
			})
		end)
		button.MouseLeave:Connect(function()
			UIKit.tween(button, UITheme.Motion.Quick, { BackgroundTransparency = 0.15 })
			UIKit.tween(stroke, UITheme.Motion.Quick, { Color = Style.Violet, Transparency = 0.6 })
		end)
		button.Activated:Connect(stop.Go)
		if stop.Extra then
			local extra = DevWidgets.chip(button, stop.Extra.Text, stop.Extra.Style, stop.Extra.Do)
			extra.AnchorPoint = Vector2.new(1, 0.5)
			extra.Position = UDim2.new(1, -S.SM, 0.5, 0)
			extra.Size = UDim2.fromOffset(68, DevWidgets.ROW)
		end
	end

	local function measure()
		local from = DevTools.position()
		for _, item in distances do
			local at = item.Stop.Where()
			item.Label.Text = if from and at
				then `{item.Stop.Note}{if item.Stop.Note ~= "" then "   " else ""}{DevCore.number(
					math.round((at - from).Magnitude)
				)} studs away`
				else item.Stop.Note
		end
	end

	local function stops(): { { Label: string, Stops: { Stop }, None: string? } }
		local people: { Stop } = {}
		for _, other in Players:GetPlayers() do
			if other ~= player then
				table.insert(people, {
					Name = other.DisplayName,
					Note = "@" .. other.Name,
					Face = other.UserId,
					Where = function()
						return if other.Character then other.Character:GetPivot().Position else nil
					end,
					Go = function()
						DebugCommands.run("tpto", { other.Name })
					end,
					Extra = {
						Text = "Bring",
						Do = function()
							DebugCommands.run("bring", { other.Name })
						end,
					},
				})
			end
		end
		local saved: { Stop } = {}
		for _, spot in DevTools.spots() do
			table.insert(saved, {
				Name = spot.Name,
				Note = "",
				Where = function()
					return spot.Frame.Position
				end,
				Go = function()
					local ok, text = DevTools.travel(spot.Frame, spot.Name)
					say(text, ok)
				end,
				Extra = {
					Text = "Forget",
					Style = "DANGER",
					Do = function()
						DevTools.forgetSpot(spot)
					end,
				},
			})
		end
		local places: { Stop } = {}
		for _, place in DevTools.places() do
			table.insert(places, {
				Name = place.Label,
				Note = "",
				Where = function()
					return place.Position
				end,
				Go = function()
					DebugCommands.run("tp", { place.Id })
				end,
			})
		end
		local pieces: { Stop } = {}
		for _, chunk in DebugCommands.chunks() do
			table.insert(pieces, {
				Name = `#{chunk.Index} {chunk.Id}`,
				Note = chunk.Role,
				Where = function()
					return chunk.Centre
				end,
				Go = function()
					DebugCommands.run("chunktp", { `{chunk.Index}` })
				end,
			})
		end
		return {
			{ Label = "Players", Stops = people, None = "Nobody else is on this server." },
			{
				Label = "Saved spots",
				Stops = saved,
				None = "Save this spot keeps one until you leave.",
			},
			{ Label = "Places", Stops = places },
			{ Label = "This map", Stops = pieces },
		}
	end

	-- What was listed last time, so an unchanged list is not torn down.
	local drawn = ""
	local function signature(groups: any): string
		local parts = { filter }
		for _, group in groups do
			for _, stop in group.Stops do
				table.insert(parts, stop.Name)
			end
			table.insert(parts, "/")
		end
		return table.concat(parts, "|")
	end

	draw = function()
		local groups = stops()
		local now = signature(groups)
		if now == drawn then
			measure()
			return
		end
		drawn = now
		DevWidgets.empty(list)
		distances = {}
		local order = 0
		for _, group in groups do
			local shown: { Stop } = {}
			for _, stop in group.Stops do
				if DevCore.matches(`{stop.Name} {stop.Note}`, filter) then
					table.insert(shown, stop)
				end
			end
			if #shown > 0 or (group.None and filter == "") then
				order += 2
				DevWidgets.heading(list, group.Label, order)
				if #shown == 0 then
					DevWidgets.nothing(list, group.None :: string, order + 1)
				else
					local grid = DevWidgets.grid(list, 210, 50)
					grid.LayoutOrder = order + 1
					for i, stop in shown do
						card(grid, stop, i)
					end
				end
			end
		end
		if order == 0 then
			DevWidgets.nothing(list, "Nothing by that name.")
		end
		measure()
	end

	local function paint()
		DevWidgets.choose(click, DevTools.on("clicktp"))
		UIKit.setEnabled(back, DevTools.canGoBack())
	end
	DevTools.onChanged(function()
		if page.Visible then
			paint()
			draw()
		end
	end)

	return {
		Frame = page,
		Shown = function()
			paint()
			draw()
		end,
		Refresh = draw,
	}
end

return DevTeleport
