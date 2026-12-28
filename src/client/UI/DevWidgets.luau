--!strict
-- The pieces the developer panel's pages are made of: tiles that light up,
-- sliders with a typed value, long lists that only draw what is on screen.
-- Everything here is UIKit, UITheme and Sigil underneath -- the panel is the
-- same material as every other screen, only denser.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local UserInputService = game:GetService("UserInputService")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local DevCore = require(Root.Core.DevCore)
local UITheme = require(Root.Core.UITheme)

local Style = require(script.Parent.Sigil.SigilStyle)
local UIKit = require(script.Parent.UIKit)

local DevWidgets = {}

local S = UITheme.Space
local QUICK = UITheme.Motion.Quick
-- What a switched-on tile is made of: the raised colour, warmed by the gold.
local LIT = UITheme.RaisedColor:Lerp(Style.tone("fate"), 0.24)

-- Sizes shared by the pages, so they line up with each other.
DevWidgets.ROW = 28
DevWidgets.FIELD = 32

--- What every page hands the panel: its frame, and what to do as it comes and
--- goes. Refresh runs a few times a second, only while the page is showing.
export type Page = {
	Frame: Frame,
	Shown: (() -> ())?,
	Hidden: (() -> ())?,
	Refresh: (() -> ())?,
}

function DevWidgets.press(input: InputObject): boolean
	return input.UserInputType == Enum.UserInputType.MouseButton1
		or input.UserInputType == Enum.UserInputType.Touch
end
local function moved(input: InputObject): boolean
	return input.UserInputType == Enum.UserInputType.MouseMovement
		or input.UserInputType == Enum.UserInputType.Touch
end

--- An invisible frame, for grouping.
function DevWidgets.box(parent: Instance?, size: UDim2?, position: UDim2?): Frame
	local frame = Instance.new("Frame")
	frame.BackgroundTransparency = 1
	frame.BorderSizePixel = 0
	frame.Size = size or UDim2.fromScale(1, 1)
	if position then
		frame.Position = position
	end
	frame.Parent = parent
	return frame
end

--- One line of text that cuts off with "..." and never reads as markup.
function DevWidgets.text(
	parent: Instance,
	text: string,
	size: number,
	role: string?,
	position: UDim2?,
	extent: UDim2?
): TextLabel
	local label = UIKit.label(parent, text, size, role)
	label.RichText = false
	label.TextWrapped = false
	label.TextTruncate = Enum.TextTruncate.AtEnd
	label.Position = position or UDim2.new()
	label.Size = extent or UDim2.fromScale(1, 1)
	return label
end

--- A small heading with a line running out to the edge.
function DevWidgets.heading(parent: Instance, text: string, order: number?): Frame
	local row = DevWidgets.box(parent, UDim2.new(1, 0, 0, 22))
	row.LayoutOrder = order or 0
	local label = DevWidgets.text(row, string.upper(text), 12, "MUTED")
	label.Font = Style.Fonts.Label
	label.AutomaticSize = Enum.AutomaticSize.X
	label.Size = UDim2.fromScale(0, 1)
	local rule = UIKit.divider(row)
	rule.AnchorPoint = Vector2.new(1, 0.5)
	rule.Position = UDim2.fromScale(1, 0.5)
	local function fit()
		rule.Size =
			UDim2.new(1, -(label.AbsoluteSize.X / math.max(UIKit.scaleOf(row), 0.01) + S.SM), 0, 1)
	end
	label:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()
	return row
end

function DevWidgets.scroller(parent: Instance): ScrollingFrame
	local f = Instance.new("ScrollingFrame")
	f.BackgroundTransparency = 1
	f.BorderSizePixel = 0
	f.ScrollBarThickness = 3
	f.ScrollBarImageColor3 = Style.tone("system")
	f.ScrollBarImageTransparency = 0.45
	-- Always: a page whose width depends on its bar can keep a bar it no longer
	-- needs, because the bar is what made it too tall.
	f.VerticalScrollBarInset = Enum.ScrollBarInset.Always
	f.AutomaticCanvasSize = Enum.AutomaticSize.Y
	f.CanvasSize = UDim2.new()
	f.ScrollingDirection = Enum.ScrollingDirection.Y
	f.Size = UDim2.fromScale(1, 1)
	f.Parent = parent
	-- Room for the borders of what is inside, and for the bar.
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, 1)
	pad.PaddingTop = UDim.new(0, 1)
	pad.PaddingBottom = UDim.new(0, 1)
	pad.PaddingRight = UDim.new(0, S.XS)
	pad.Parent = f
	return f
end

--- A scrolling column. Its length is read from the layout: AutomaticCanvasSize
--- keeps the longest it has ever been when what is inside gets shorter.
function DevWidgets.column(parent: Instance, gap: number): ScrollingFrame
	local f = DevWidgets.scroller(parent)
	f.AutomaticCanvasSize = Enum.AutomaticSize.None
	local layout = UIKit.list(f, gap)
	local function fit()
		local tall = layout.AbsoluteContentSize.Y / math.max(UIKit.scaleOf(f), 0.01)
		f.CanvasSize = UDim2.fromOffset(0, tall + 2)
	end
	layout:GetPropertyChangedSignal("AbsoluteContentSize"):Connect(fit)
	fit()
	return f
end

--- A compact button. It keeps UIKit's tick, wash and hover.
function DevWidgets.chip(
	parent: Instance,
	text: string,
	style: string?,
	onClick: (() -> ())?
): TextButton
	local b = UIKit.button(parent, text, style, onClick)
	b.TextSize = 13
	b.TextTruncate = Enum.TextTruncate.AtEnd
	b.Size = UDim2.fromOffset(120, DevWidgets.ROW)
	return b
end

--- A row of chips that wraps, each as wide as its own text.
function DevWidgets.flow(parent: Instance, gap: number?): Frame
	local holder = DevWidgets.box(parent, UDim2.new(1, 0, 0, 0))
	holder.AutomaticSize = Enum.AutomaticSize.Y
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Wraps = true
	layout.Padding = UDim.new(0, gap or S.XS)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = holder
	return holder
end
function DevWidgets.fitted(chip: TextButton, inset: number?): TextButton
	local side = inset or S.MD
	chip.TextTruncate = Enum.TextTruncate.None
	chip.AutomaticSize = Enum.AutomaticSize.X
	chip.Size = UDim2.fromOffset(0, DevWidgets.ROW)
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft = UDim.new(0, side)
	pad.PaddingRight = UDim.new(0, side)
	pad.Parent = chip
	-- The tick would be pushed in by the padding; put it back on the edge.
	local tick = chip:FindFirstChildOfClass("Frame")
	if tick then
		tick.Position = UDim2.fromOffset(-side, 0)
	end
	return chip
end

--- Marks one of several chips as the chosen one.
function DevWidgets.choose(chip: TextButton, on: boolean)
	chip:SetAttribute("RestTransparency", if on then 0.62 else 0.86)
	chip.BackgroundColor3 = Style.tone(if on then "fate" else "system")
	chip.TextColor3 = if on then Style.tone("fate") else Style.TextHigh
	local tick = chip:FindFirstChildOfClass("Frame")
	if tick then
		tick.BackgroundColor3 = Style.tone(if on then "fate" else "system")
	end
	UIKit.tween(chip, QUICK, { BackgroundTransparency = if on then 0.62 else 0.86 })
end

--- A grid whose cells stretch to fill the width: as many columns as fit.
function DevWidgets.grid(parent: Instance, minWidth: number, height: number): Frame
	local holder = DevWidgets.box(parent, UDim2.new(1, 0, 0, 0))
	local layout = Instance.new("UIGridLayout")
	layout.CellPadding = UDim2.fromOffset(S.SM, S.SM)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = holder
	local function fit()
		local width = holder.AbsoluteSize.X / math.max(UIKit.scaleOf(holder), 0.01)
		local columns = math.max(1, math.floor((width + S.SM) / (minWidth + S.SM)))
		-- One pixel spare: a hair too wide and the last column wraps to a new row.
		layout.CellSize = UDim2.new(1 / columns, -S.SM * (columns - 1) / columns - 1, 0, height)
	end
	local function grow()
		local tall = layout.AbsoluteContentSize.Y / math.max(UIKit.scaleOf(holder), 0.01)
		holder.Size = UDim2.new(1, 0, 0, tall)
	end
	holder:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	layout:GetPropertyChangedSignal("AbsoluteContentSize"):Connect(grow)
	fit()
	grow()
	return holder
end

--- A switch you can read across the room: name, shortcut, and a lamp that
--- glows while it is on. Returns the button and paint(on).
function DevWidgets.tile(
	parent: Instance,
	label: string,
	hint: string,
	key: string?,
	onClick: () -> ()
): (TextButton, (boolean) -> ())
	local tile = Instance.new("TextButton")
	tile.AutoButtonColor = false
	tile.Text = ""
	tile.BorderSizePixel = 0
	tile.BackgroundColor3 = UITheme.RaisedColor
	tile.BackgroundTransparency = 0.15
	tile.Parent = parent
	local stroke = UITheme.stroke(tile, Style.Violet, 1)
	stroke.Transparency = 0.6
	local lamp = Instance.new("Frame")
	lamp.BorderSizePixel = 0
	lamp.Size = UDim2.new(0, 3, 1, 0)
	lamp.BackgroundColor3 = Style.Violet
	lamp.Parent = tile
	local name = DevWidgets.text(
		tile,
		label,
		15,
		nil,
		UDim2.fromOffset(S.MD, S.SM),
		UDim2.new(1, -S.MD - 44, 0, 18)
	)
	name.Font = Style.Fonts.Label
	local about = DevWidgets.text(
		tile,
		hint,
		12,
		"MUTED",
		UDim2.fromOffset(S.MD, S.SM + 20),
		UDim2.new(1, -S.MD - S.SM, 0, 32)
	)
	about.TextWrapped = true
	about.TextYAlignment = Enum.TextYAlignment.Top
	if key then
		local cap = DevWidgets.text(
			tile,
			key,
			11,
			"SECONDARY",
			UDim2.new(1, -36, 0, S.SM),
			UDim2.fromOffset(28, 17)
		)
		cap.TextXAlignment = Enum.TextXAlignment.Center
		cap.TextTruncate = Enum.TextTruncate.None
		UITheme.stroke(cap, Style.Violet, 1).Transparency = 0.45
	end
	local lit: boolean? = nil
	local over = false
	local function wash()
		UIKit.tween(tile, QUICK, {
			BackgroundTransparency = if over then 0 else 0.15,
			BackgroundColor3 = if lit then LIT else UITheme.RaisedColor,
		})
		UIKit.tween(stroke, QUICK, {
			Color = if lit
				then Style.tone("fate")
				elseif over then Style.tone("system")
				else Style.Violet,
			Transparency = if lit then 0.25 elseif over then 0.4 else 0.6,
		})
		UIKit.tween(lamp, QUICK, {
			BackgroundColor3 = if lit then Style.tone("fate") else Style.Violet,
			Size = UDim2.new(0, if lit then 5 else 3, 1, 0),
		})
		name.TextColor3 = if lit then Style.tone("fate") else UITheme.TextPrimary
	end
	tile.MouseEnter:Connect(function()
		over = true
		wash()
	end)
	tile.MouseLeave:Connect(function()
		over = false
		wash()
	end)
	tile.Activated:Connect(onClick)
	return tile, function(on: boolean)
		if on ~= lit then
			lit = on
			wash()
		end
	end
end

--- A bare text box in the house style, with its focus line.
function DevWidgets.field(
	parent: Instance,
	placeholder: string,
	onText: ((string) -> ())?,
	onEnter: ((string) -> ())?
): (Frame, TextBox)
	local frame, box = UIKit.textbox(parent, placeholder, 14)
	box.Font = Style.Fonts.Body
	box.Position = UDim2.fromOffset(S.SM + 2, 0)
	box.Size = UDim2.new(1, -S.SM * 2, 1, 0)
	box.TextTruncate = Enum.TextTruncate.AtEnd
	frame.Size = UDim2.new(1, 0, 0, DevWidgets.FIELD)
	if onText then
		box:GetPropertyChangedSignal("Text"):Connect(function()
			onText(box.Text)
		end)
	end
	if onEnter then
		box.FocusLost:Connect(function(enter)
			if enter then
				onEnter(box.Text)
			end
		end)
	end
	return frame, box
end

--- A slider with its value beside it, which can also be typed. `slider` is a
--- registry Slider (Content/DevCommands). Returns the row and paint(value).
function DevWidgets.slider(
	parent: Instance,
	label: string,
	slider: any,
	onChanged: (number) -> ()
): (Frame, (number) -> ())
	local row = UIKit.surface(parent, "RAISED")
	row.BackgroundTransparency = 0.15
	row.Size = UDim2.new(1, 0, 0, 52)
	local name = DevWidgets.text(
		row,
		label,
		14,
		nil,
		UDim2.fromOffset(S.MD, S.XS + 2),
		UDim2.new(1, -170, 0, 20)
	)
	name.Font = Style.Fonts.Label
	local unit = DevWidgets.text(
		row,
		slider.Unit or "",
		12,
		"MUTED",
		UDim2.new(1, -S.MD - 44, 0, S.XS + 2),
		UDim2.fromOffset(44, 20)
	)
	local readout = Instance.new("TextBox")
	readout.BackgroundTransparency = 1
	readout.ClearTextOnFocus = false
	readout.Font = Style.Fonts.Label
	readout.TextSize = 14
	readout.TextColor3 = Style.tone("fate")
	readout.TextXAlignment = Enum.TextXAlignment.Right
	readout.Position = UDim2.new(1, -S.MD - (if slider.Unit then 48 else 0) - 70, 0, S.XS + 2)
	readout.Size = UDim2.fromOffset(70, 20)
	readout.Parent = row
	unit.Visible = slider.Unit ~= nil

	-- The track is thin, but the part you can grab is not.
	local grab = Instance.new("TextButton")
	grab.BackgroundTransparency = 1
	grab.Text = ""
	grab.AutoButtonColor = false
	grab.Position = UDim2.fromOffset(S.MD, 26)
	grab.Size = UDim2.new(1, -S.MD * 2, 0, 24)
	grab.Parent = row
	local track = DevWidgets.box(grab, UDim2.new(1, 0, 0, 4), UDim2.fromScale(0, 0.5))
	track.AnchorPoint = Vector2.new(0, 0.5)
	track.BackgroundTransparency = 0.2
	track.BackgroundColor3 = Style.Indigo
	local fill = DevWidgets.box(track, UDim2.fromScale(0, 1))
	fill.BackgroundTransparency = 0
	fill.BackgroundColor3 = Style.tone("fate")
	local knob = DevWidgets.box(track, UDim2.fromOffset(10, 10), UDim2.fromScale(0, 0.5))
	knob.AnchorPoint = Vector2.new(0.5, 0.5)
	knob.BackgroundTransparency = 0
	knob.BackgroundColor3 = Style.TextHigh
	knob.Rotation = 45 -- the diamond that marks a choice everywhere else

	local dragging = false
	local function draw(value: number, smooth: boolean)
		local at = DevCore.toTrack(value, slider)
		if smooth then
			UIKit.tween(fill, QUICK, { Size = UDim2.fromScale(at, 1) })
			UIKit.tween(knob, QUICK, { Position = UDim2.fromScale(at, 0.5) })
		else
			fill.Size = UDim2.fromScale(at, 1)
			knob.Position = UDim2.fromScale(at, 0.5)
		end
		if not readout:IsFocused() then
			readout.Text = DevCore.number(value)
		end
	end
	local function follow(input: InputObject)
		local at = (input.Position.X - grab.AbsolutePosition.X) / math.max(grab.AbsoluteSize.X, 1)
		local value = DevCore.fromTrack(at, slider)
		draw(value, false)
		onChanged(value)
	end
	grab.InputBegan:Connect(function(input)
		if DevWidgets.press(input) then
			dragging = true
			UIKit.tween(knob, QUICK, { Size = UDim2.fromOffset(14, 14) })
			follow(input)
		end
	end)
	-- Watched on the whole screen, so the drag survives leaving the track.
	local onMove = UserInputService.InputChanged:Connect(function(input)
		if dragging and moved(input) then
			follow(input)
		end
	end)
	local onUp = UserInputService.InputEnded:Connect(function(input)
		if dragging and DevWidgets.press(input) then
			dragging = false
			UIKit.tween(knob, QUICK, { Size = UDim2.fromOffset(10, 10) })
		end
	end)
	row.Destroying:Connect(function()
		onMove:Disconnect()
		onUp:Disconnect()
	end)
	readout.FocusLost:Connect(function()
		local typed = DevCore.numbers(readout.Text, 1)
		if typed then
			onChanged(math.clamp(typed[1], slider.Min, slider.Max))
		end
	end)
	local last: number? = nil
	return row,
		function(value: number)
			if not dragging and value ~= last then
				draw(value, last ~= nil)
				last = value
			end
		end
end

--- A list of any length that only ever owns the rows on screen. build(row)
--- fills a new row once; paint(row, index) shows an entry in it.
export type List = {
	Frame: ScrollingFrame,
	Count: (number) -> (), -- how many entries there are now
	Paint: () -> (), -- draw what is on screen again
	Reveal: (number) -> (), -- scroll until this entry shows
	AtEnd: () -> boolean,
}
function DevWidgets.list(
	parent: Instance,
	height: number,
	build: (TextButton) -> (),
	paint: (TextButton, number) -> ()
): List
	local frame = DevWidgets.scroller(parent)
	frame.AutomaticCanvasSize = Enum.AutomaticSize.None;
	(frame:FindFirstChildOfClass("UIPadding") :: UIPadding):Destroy() -- rows are placed by hand
	local rows: { TextButton } = {}
	local count = 0
	local function draw()
		local scale = math.max(UIKit.scaleOf(frame), 0.01)
		local tall = frame.AbsoluteWindowSize.Y / scale
		local first, last = DevCore.visible(frame.CanvasPosition.Y / scale, tall, height, count)
		local used = 0
		for index = first, last do
			used += 1
			local row = rows[used]
			if not row then
				row = Instance.new("TextButton")
				row.AutoButtonColor = false
				row.BorderSizePixel = 0
				row.Text = ""
				row.BackgroundColor3 = Style.tone("system")
				row.BackgroundTransparency = 1
				row.Parent = frame
				build(row)
				rows[used] = row
			end
			row.Position = UDim2.fromOffset(0, (index - 1) * height)
			row.Size = UDim2.new(1, 0, 0, height)
			row.Visible = true
			row:SetAttribute("Index", index)
			paint(row, index)
		end
		for spare = used + 1, #rows do
			rows[spare].Visible = false
		end
	end
	frame:GetPropertyChangedSignal("CanvasPosition"):Connect(draw)
	frame:GetPropertyChangedSignal("AbsoluteWindowSize"):Connect(draw)
	local list: List
	list = {
		Frame = frame,
		Count = function(n)
			count = n
			frame.CanvasSize = UDim2.fromOffset(0, n * height)
			draw()
		end,
		Paint = draw,
		Reveal = function(index)
			local scale = math.max(UIKit.scaleOf(frame), 0.01)
			local top, tall = frame.CanvasPosition.Y / scale, frame.AbsoluteWindowSize.Y / scale
			local at = (index - 1) * height
			if at < top or at + height > top + tall then
				local to = math.max(0, at - tall / 2)
				UIKit.tween(
					frame,
					UITheme.Motion.Normal,
					{ CanvasPosition = Vector2.new(0, to * scale) }
				)
			end
		end,
		AtEnd = function()
			local scale = math.max(UIKit.scaleOf(frame), 0.01)
			return frame.CanvasPosition.Y / scale
				>= count * height - frame.AbsoluteWindowSize.Y / scale - height * 2
		end,
	}
	return list
end

--- Removes everything a layout holds, leaving the layout itself.
function DevWidgets.empty(parent: Instance)
	for _, child in parent:GetChildren() do
		if child:IsA("GuiObject") then
			child:Destroy()
		end
	end
end

--- A quiet line for a list with nothing in it.
function DevWidgets.nothing(parent: Instance, text: string, order: number?): TextLabel
	local label = DevWidgets.text(parent, text, 13, "MUTED", nil, UDim2.new(1, 0, 0, 26))
	label.LayoutOrder = order or 0
	return label
end

return DevWidgets
