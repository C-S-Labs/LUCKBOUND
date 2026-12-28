--!strict
-- THE DEVELOPER PANEL. Testing tooling, not a feature: it exists only when
-- GameConfig.Debug.AllowCommands is on, and every SERVER command it sends is
-- still permission-checked by Systems/DebugSystem.
--
-- Pages down the left:
--   Quick       -- tiles, sliders and buttons for the things you do all day
--   Teleport    -- players, places, map pieces, saved spots (UI/DevTeleport)
--   Explorer    -- the running game as a tree, with properties (UI/DevExplorer)
--   Commands    -- every command as a card, with a picker per argument
--   Performance -- live graphs (UI/DevMonitor)
--   Output      -- every reply, and everything the game prints
--
-- Quick and Commands are drawn from the registry (Content/DevCommands), so a
-- new entry there appears here with no change to this file. The command bar in
-- the header autocompletes names AND argument values (Core/DevCore): click a
-- suggestion or press Tab; Up/Down walk the suggestions, or your history when
-- the bar is empty; Enter runs.
--
-- While the panel is closed, whatever is switched on stays listed beside the
-- DEV button; clicking one switches it off.
--
-- Open with GameConfig.Debug.PanelKey (F4), the DEV button, or /panel.
-- Built from UIKit, UITheme and Sigil, like every other screen, so it reads as
-- the same game.

local LogService = game:GetService("LogService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local DevCommands = require(Root.Content.DevCommands)
local DevCore = require(Root.Core.DevCore)
local GameConfig = require(Root.Core.GameConfig)
local UITheme = require(Root.Core.UITheme)

local DebugCommands = require(script.Parent.Parent.Controllers.DebugCommands)
local DevTools = require(script.Parent.Parent.Controllers.DevTools)
local DevExplorer = require(script.Parent.DevExplorer)
local DevMonitor = require(script.Parent.DevMonitor)
local DevTeleport = require(script.Parent.DevTeleport)
local DevWidgets = require(script.Parent.DevWidgets)
local Style = require(script.Parent.Sigil.SigilStyle)
local UIKit = require(script.Parent.UIKit)

local DevPanel = {}

local player = Players.LocalPlayer
local DEBUG = GameConfig.Debug
local S = UITheme.Space
local MOTION = UITheme.Motion

local HEADER = 50
local RAIL = 136
local STRIP = 34
local FOOTER = 28
local LIVE = 220 -- the footer's position and frame rate
local DEV_EDGE = 72 -- the DEV button stands left of the menu's emblem, not on it

local gui: ScreenGui
local window: Frame
local body: Frame
local bar: TextBox
local suggestFrame: Frame
local isOpen = false

type Entry = { Text: string, Kind: string, Count: number }

-- === output =========================================================

local entries: { Entry } = {}
local onEntry: () -> () = function() end
local footerText: TextLabel? = nil

local function log(text: string, kind: string)
	local last = entries[#entries]
	if last and last.Text == text and last.Kind == kind then
		last.Count += 1 -- the same line again is a number, not another row
	else
		table.insert(entries, { Text = text, Kind = kind, Count = 1 })
		if #entries > DEBUG.PanelLogLines then
			table.remove(entries, 1)
		end
	end
	onEntry()
end

local TONES: { [string]: () -> Color3 } = {
	REPLY = function()
		return UITheme.TextPrimary
	end,
	TYPED = function()
		return Style.tone("system")
	end,
	FAILED = function()
		return UITheme.AccentWarn
	end,
	PRINT = function()
		return UITheme.TextSecondary
	end,
	WARNING = function()
		return Style.tone("fate")
	end,
	ERROR = function()
		return UITheme.AccentHealth
	end,
}

--- A reply: into the output, and along the bottom of the window.
local function say(text: string, ok: boolean)
	log(text, if ok then "REPLY" else "FAILED")
	local label = footerText
	if label then
		label.Text = text
		label.TextColor3 = if ok then UITheme.TextPrimary else UITheme.AccentWarn
		label.TextTransparency = 0.7
		UIKit.tween(label, MOTION.Slow, { TextTransparency = 0 })
	end
end

local function buildOutput(parent: Instance): DevWidgets.Page
	local page = DevWidgets.box(parent)
	local only = "ALL"
	local filter = ""
	local shown: { Entry } = {}
	local list: DevWidgets.List
	local picked: Entry? = nil

	local searchFrame = DevWidgets.field(page, "Filter output", function(text)
		filter = text
		onEntry()
	end)
	searchFrame.Size = UDim2.new(1, 0, 0, DevWidgets.FIELD)
	local kinds = DevWidgets.flow(page)
	kinds.Position = UDim2.fromOffset(0, DevWidgets.FIELD + S.XS)
	local chips: { [string]: TextButton } = {}
	local GROUPS: { [string]: { string } } = {
		REPLIES = { "REPLY", "TYPED", "FAILED" },
		PRINTS = { "PRINT" },
		WARNINGS = { "WARNING" },
		ERRORS = { "ERROR", "FAILED" },
	}
	for _, kind in
		{
			{ "ALL", "All" },
			{ "REPLIES", "Commands" },
			{ "PRINTS", "Prints" },
			{ "WARNINGS", "Warnings" },
			{ "ERRORS", "Errors" },
		}
	do
		chips[kind[1]] = DevWidgets.fitted(DevWidgets.chip(kinds, kind[2], nil, function()
			only = kind[1]
			for id, chip in chips do
				DevWidgets.choose(chip, id == only)
			end
			onEntry()
		end))
	end
	DevWidgets.choose(chips.ALL, true)
	DevWidgets.fitted(DevWidgets.chip(kinds, "Clear", "DANGER", function()
		DebugCommands.run("clear", {})
	end))

	local holder = DevWidgets.box(page)
	-- The whole of the line you clicked, in a box you can copy from.
	local full = UIKit.surface(page, "RAISED")
	full.AnchorPoint = Vector2.new(0, 1)
	full.Position = UDim2.fromScale(0, 1)
	full.Size = UDim2.new(1, 0, 0, 74)
	local copy = Instance.new("TextBox")
	copy.BackgroundTransparency = 1
	copy.ClearTextOnFocus = false
	copy.TextEditable = false
	copy.MultiLine = true
	copy.TextWrapped = true
	copy.Font = Enum.Font.Code
	copy.TextSize = 13
	copy.TextColor3 = UITheme.TextPrimary
	copy.TextXAlignment = Enum.TextXAlignment.Left
	copy.TextYAlignment = Enum.TextYAlignment.Top
	copy.Text = "Click a line to read all of it here."
	copy.Position = UDim2.fromOffset(S.SM, S.SM)
	copy.Size = UDim2.new(1, -S.SM * 2, 1, -S.SM * 2)
	copy.ClipsDescendants = true
	copy.Parent = full

	list = DevWidgets.list(holder, 22, function(row)
		local text =
			DevWidgets.text(row, "", 13, nil, UDim2.fromOffset(S.SM, 0), UDim2.new(1, -60, 1, 0))
		text.Name = "Label"
		text.Font = Enum.Font.Code
		local count =
			DevWidgets.text(row, "", 12, "ACCENT", UDim2.new(1, -48, 0, 0), UDim2.new(0, 44, 1, 0))
		count.Name = "Count"
		count.TextXAlignment = Enum.TextXAlignment.Right
		row.Activated:Connect(function()
			local entry = shown[row:GetAttribute("Index") :: number]
			if entry then
				picked = entry
				copy.Text = entry.Text
				list.Paint()
			end
		end)
	end, function(row, index)
		local entry = shown[index]
		if not entry then
			return
		end
		local text = row:FindFirstChild("Label") :: TextLabel
		text.Text = (string.gsub(entry.Text, "%s+", " "))
		text.TextColor3 = (TONES[entry.Kind] or TONES.PRINT)()
		local count = row:FindFirstChild("Count") :: TextLabel
		count.Text = if entry.Count > 1 then `x{DevCore.number(entry.Count)}` else ""
		row.BackgroundTransparency = if entry == picked then 0.86 else 1
	end)

	local function fit()
		local y = DevWidgets.FIELD
			+ S.XS
			+ S.SM
			+ kinds.AbsoluteSize.Y / math.max(UIKit.scaleOf(page), 0.01)
		holder.Position = UDim2.fromOffset(0, y)
		holder.Size = UDim2.new(1, 0, 1, -y - 74 - S.SM)
	end
	kinds:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()

	local queued = false
	local function draw(toEnd: boolean)
		shown = {}
		local wanted = GROUPS[only]
		for _, entry in entries do
			if
				(not wanted or table.find(wanted, entry.Kind) ~= nil)
				and DevCore.matches(entry.Text, filter)
			then
				table.insert(shown, entry)
			end
		end
		list.Count(#shown)
		if toEnd then
			list.Frame.CanvasPosition = Vector2.new(0, 1e6)
		end
	end
	-- A burst of prints is one redraw, and only if anyone is looking.
	onEntry = function()
		if queued or not page.Visible or not isOpen then
			return
		end
		queued = true
		task.defer(function()
			queued = false
			draw(list.AtEnd())
		end)
	end

	return {
		Frame = page,
		Shown = function()
			draw(true)
		end,
	}
end

-- === running ========================================================

local history: { string } = {}
local historyAt = 0

local function runLine(line: string)
	line = string.gsub(line, "^%s+", "")
	if line == "" then
		return
	end
	if string.sub(line, 1, 1) ~= "/" then
		line = "/" .. line
	end
	log("> " .. line, "TYPED")
	if history[#history] ~= line then
		table.insert(history, line)
	end
	historyAt = #history + 1
	DebugCommands.runLine(line)
end

local function runCommand(command: any, args: { string })
	local line = "/" .. command.Name
	if #args > 0 then
		line ..= " " .. table.concat(args, " ")
	end
	runLine(line)
end

-- === autocomplete ===================================================

local suggestions: { DevCore.Suggestion } = {}
local highlighted = 0

local function hideSuggestions()
	suggestFrame.Visible = false
	suggestions = {}
	highlighted = 0
end

local function drawSuggestions()
	DevWidgets.empty(suggestFrame)
	if #suggestions == 0 then
		suggestFrame.Visible = false
		return
	end
	for i, sug in suggestions do
		local on = i == highlighted
		local row = Instance.new("TextButton")
		row.AutoButtonColor = false
		row.BorderSizePixel = 0
		row.Text = ""
		row.LayoutOrder = i
		row.Size = UDim2.new(1, 0, 0, 28)
		row.BackgroundColor3 = Style.tone("fate")
		row.BackgroundTransparency = if on then 0.8 else 1
		row.Parent = suggestFrame
		local left = DevWidgets.text(
			row,
			sug.Label,
			14,
			if sug.Text then "PRIMARY" else "MUTED",
			UDim2.fromOffset(S.SM, 0),
			UDim2.new(0.42, -S.SM, 1, 0)
		)
		left.TextColor3 = if on then Style.tone("fate") else left.TextColor3
		DevWidgets.text(
			row,
			sug.Hint,
			12,
			"MUTED",
			UDim2.new(0.42, S.SM, 0, 0),
			UDim2.new(0.58, -S.SM * 2, 1, 0)
		)
		row.MouseEnter:Connect(function()
			row.BackgroundTransparency = if on then 0.8 else 0.92
		end)
		row.MouseLeave:Connect(function()
			row.BackgroundTransparency = if on then 0.8 else 1
		end)
		row.Activated:Connect(function()
			if sug.Text then
				bar.Text = sug.Text
				bar:CaptureFocus()
				bar.CursorPosition = #bar.Text + 1
			end
		end)
	end
	suggestFrame.Visible = true
end

local function refreshSuggestions()
	suggestions =
		DevCore.complete(bar.Text, DevCommands, DebugCommands.sources(), DEBUG.PanelSuggestions)
	highlighted = if #suggestions > 0 then 1 else 0
	drawSuggestions()
end

local function accept(): boolean
	local sug = suggestions[highlighted]
	if sug and sug.Text then
		bar.Text = sug.Text
		bar.CursorPosition = #bar.Text + 1
		return true
	end
	return false
end

-- === the quick page ==================================================

local function buildQuick(parent: Instance): DevWidgets.Page
	local page = DevWidgets.box(parent)
	local list = DevWidgets.column(page, S.SM)
	local paints: { () -> () } = {}
	local order = 0
	for _, group in DevCommands.QuickGroups do
		order += 10
		DevWidgets.heading(list, group.Label, order)
		local tiles = DevWidgets.grid(list, 190, 66)
		tiles.LayoutOrder = order + 1
		local sliders = DevWidgets.grid(list, 270, 52)
		sliders.LayoutOrder = order + 2
		local buttons = DevWidgets.flow(list, S.SM)
		buttons.LayoutOrder = order + 3
		local used = {}
		for i, command in DevCommands.Commands do
			if command.Quick == group.Id then
				local label = command.Label or command.Name
				if command.Toggle then
					used[tiles] = true
					local toggle = command.Toggle
					local tile, paint = DevWidgets.tile(
						tiles,
						label,
						command.Summary,
						command.Key,
						function()
							runCommand(command, {})
						end
					)
					-- Tools with a key of their own lead; those are the daily ones.
					tile.LayoutOrder = if command.Key then i else i + #DevCommands.Commands
					table.insert(paints, function()
						paint(DevTools.on(toggle))
					end)
				elseif command.Slider then
					used[sliders] = true
					local slider = command.Slider
					local row, paint = DevWidgets.slider(sliders, label, slider, function(value)
						DevTools.setValue(slider.Value, value)
					end)
					row.LayoutOrder = i
					table.insert(paints, function()
						paint(DevTools.value(slider.Value))
					end)
				else
					used[buttons] = true
					local text = if command.Key then `{label}   {command.Key}` else label
					local chip = DevWidgets.fitted(
						DevWidgets.chip(
							buttons,
							text,
							if command.Danger then "DANGER" else nil,
							function()
								runCommand(command, {})
							end
						)
					)
					chip.LayoutOrder = i
				end
			end
		end
		for _, holder in { tiles, sliders, buttons } do
			holder.Visible = used[holder] == true
		end
	end
	local function paint()
		for _, fn in paints do
			fn()
		end
	end
	DevTools.onChanged(function()
		if isOpen and page.Visible then
			paint()
		end
	end)
	return { Frame = page, Shown = paint, Refresh = paint }
end

-- === the command cards ===============================================

local function valueLabel(arg: any, value: string?): string
	if value == nil then
		return if arg.Optional then "(none)" else "choose..."
	end
	if arg.Source == "CHUNKS" then
		return DebugCommands.describeChunk(value)
	end
	return value
end

local function buildCard(parent: Instance, command: any, order: number)
	local card = UIKit.surface(parent, "RAISED")
	card.BackgroundTransparency = 0.15
	card.AutomaticSize = Enum.AutomaticSize.Y
	card.Size = UDim2.new(1, -S.XS, 0, 0)
	card.LayoutOrder = order
	UITheme.pad(card, S.SM + 2)
	UIKit.list(card, S.XS + 2)

	local head = DevWidgets.box(card, UDim2.new(1, 0, 0, 20))
	head.LayoutOrder = 1
	DevWidgets.text(head, DevCore.usage(command), 15, "ACCENT", nil, UDim2.new(1, -70, 1, 0))
	local side = DevWidgets.text(
		head,
		string.lower(command.Side),
		12,
		"MUTED",
		UDim2.new(1, -66, 0, 0),
		UDim2.new(0, 66, 1, 0)
	)
	side.TextXAlignment = Enum.TextXAlignment.Right

	local summary = UIKit.label(card, command.Summary, 13, "SECONDARY")
	summary.RichText = false
	summary.AutomaticSize = Enum.AutomaticSize.Y
	summary.Size = UDim2.new(1, 0, 0, 0)
	summary.LayoutOrder = 2

	local values: { [number]: string? } = {}
	local args = command.Args or {}

	for i, arg in args do
		local row = DevWidgets.box(card, UDim2.new(1, 0, 0, 0))
		row.AutomaticSize = Enum.AutomaticSize.Y
		row.LayoutOrder = 2 + i
		UIKit.list(row, S.XS)
		local line = DevWidgets.box(row, UDim2.new(1, 0, 0, DevWidgets.ROW))
		line.LayoutOrder = 1
		DevWidgets.text(
			line,
			arg.Name .. (if arg.Optional then " (optional)" else ""),
			13,
			"MUTED",
			nil,
			UDim2.new(0, 124, 1, 0)
		)
		local drawer = DevWidgets.flow(row)
		drawer.LayoutOrder = 2
		drawer.Visible = false

		if arg.Type == "choice" then
			local pick: TextButton
			pick = DevWidgets.chip(line, valueLabel(arg, nil), "GHOST", function()
				if drawer.Visible then
					drawer.Visible = false
					return
				end
				DevWidgets.empty(drawer)
				local function option(text: string, value: string?)
					DevWidgets.fitted(DevWidgets.chip(drawer, text, "GHOST", function()
						values[i] = value
						pick.Text = valueLabel(arg, value)
						drawer.Visible = false
					end))
				end
				local opts = DevCore.options(arg, DebugCommands.sources())
				if arg.Optional then
					option("(none)", nil)
				end
				for _, opt in opts do
					option(valueLabel(arg, opt), opt)
				end
				if #opts == 0 then
					DevWidgets.nothing(drawer, "Nothing to choose from right now.")
				end
				drawer.Visible = true
			end)
			pick.Position = UDim2.fromOffset(128, 0)
			pick.Size = UDim2.new(1, -128, 1, 0)
		else
			local field, box = DevWidgets.field(line, arg.Type)
			field.Position = UDim2.fromOffset(128, 0)
			field.Size = UDim2.new(1, -128, 1, 0)
			box.FocusLost:Connect(function()
				values[i] = if box.Text ~= "" then box.Text else nil
			end)
			if arg.Suggest then
				drawer.Visible = true
				for _, v in arg.Suggest do
					DevWidgets.fitted(DevWidgets.chip(drawer, v, "GHOST", function()
						box.Text = v
						values[i] = v
					end))
				end
			end
		end
	end

	-- presets: whole argument lists, run in one click
	local actions = DevWidgets.flow(card)
	actions.LayoutOrder = 100
	local style = if command.Danger then "DANGER" else "PRIMARY"
	DevWidgets.fitted(DevWidgets.chip(actions, "Run", style, function()
		local out = {}
		for i = 1, #args do
			local v = values[i]
			if v == nil then
				break -- optional arguments are trailing
			end
			table.insert(out, v)
		end
		runCommand(command, out)
	end))
	for _, preset in command.Presets or {} do
		DevWidgets.fitted(DevWidgets.chip(actions, preset.Label, "GHOST", function()
			runCommand(command, preset.Args)
		end))
	end
end

local function buildCommands(parent: Instance): DevWidgets.Page
	local page = DevWidgets.box(parent)
	local current = DevCommands.Categories[1].Id
	local filter = ""
	local draw: () -> ()
	local searchFrame = DevWidgets.field(page, "Find a command", function(text)
		filter = text
		draw()
	end)
	searchFrame.Size = UDim2.new(1, 0, 0, DevWidgets.FIELD)
	local tabs = DevWidgets.flow(page)
	tabs.Position = UDim2.fromOffset(0, DevWidgets.FIELD + S.XS)
	local cards = DevWidgets.column(page, S.SM)
	local chips: { [string]: TextButton } = {}
	for i, cat in DevCommands.Categories do
		local chip = DevWidgets.fitted(DevWidgets.chip(tabs, cat.Label, nil, function()
			current = cat.Id
			draw()
		end))
		chip.LayoutOrder = i
		chips[cat.Id] = chip
	end
	local function fit()
		local y = DevWidgets.FIELD
			+ S.XS
			+ S.SM
			+ tabs.AbsoluteSize.Y / math.max(UIKit.scaleOf(page), 0.01)
		cards.Position = UDim2.fromOffset(0, y)
		cards.Size = UDim2.new(1, 0, 1, -y)
	end
	tabs:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	fit()
	draw = function()
		DevWidgets.empty(cards)
		-- Typing looks through every category at once.
		for id, chip in chips do
			DevWidgets.choose(chip, id == current and filter == "")
		end
		local count = 0
		for i, command in DevCommands.Commands do
			local wanted = if filter == ""
				then command.Category == current
				else DevCore.matches(
					`{command.Name} {command.Label or ""} {command.Summary}`,
					filter
				)
			if wanted then
				count += 1
				buildCard(cards, command, i)
			end
		end
		if count == 0 then
			DevWidgets.nothing(cards, "No command does that.")
		end
		cards.CanvasPosition = Vector2.zero
	end
	return { Frame = page, Shown = draw } -- live lists (the map's chunks) refresh on show
end

-- === pages ===========================================================

type Tab = { Id: string, Label: string, Build: (Instance) -> DevWidgets.Page }
local TABS: { Tab }
local pages: { [string]: DevWidgets.Page } = {}
local tabButtons: { { Id: string, Rail: TextButton, Strip: TextButton } } = {}
local currentTab = "QUICK"
local marker: Frame
local curtain: Frame

local function paintTabs()
	for i, tab in tabButtons do
		local on = tab.Id == currentTab
		UIKit.tween(tab.Rail, MOTION.Quick, {
			TextColor3 = if on then Style.tone("fate") else UITheme.TextSecondary,
			BackgroundTransparency = if on then 0.9 else 1,
		})
		DevWidgets.choose(tab.Strip, on)
		if on then
			UIKit.tween(marker, MOTION.Normal, { Position = UDim2.fromOffset(0, (i - 1) * 40) })
		end
	end
end

local function showTab(id: string)
	local before = pages[currentTab]
	if before and before.Frame.Visible then
		before.Frame.Visible = false
		if before.Hidden then
			before.Hidden()
		end
	end
	currentTab = id
	local page = pages[id]
	if not page then
		for _, tab in TABS do
			if tab.Id == id then
				page = tab.Build(body)
				pages[id] = page
			end
		end
	end
	paintTabs()
	page.Frame.Visible = true
	if page.Shown then
		page.Shown()
	end
	-- The page settles into place from behind a curtain the panel's own colour.
	page.Frame.Position = UDim2.fromOffset(0, S.SM)
	UIKit.tween(page.Frame, MOTION.Normal, { Position = UDim2.new() })
	curtain.BackgroundColor3 = window.BackgroundColor3
	curtain.BackgroundTransparency = 0
	UIKit.tween(curtain, MOTION.Normal, { BackgroundTransparency = 1 })
end

-- === the window ======================================================

local devButton: TextButton
local active: Frame
local pop: UIScale
-- Where the window's top-left corner belongs and how big it should be. A small
-- screen shows less of both, but what was asked for is kept for a bigger one.
local rest = Vector2.new(S.LG, 60) -- clear of Roblox's own buttons
local extent = Vector2.new(DEBUG.PanelWidth, DEBUG.PanelHeight)

local function screenSize(): Vector2
	return gui.AbsoluteSize / math.max(UIKit.scaleOf(window), 0.01)
end

--- Keeps the window on the screen, whatever the screen became. Returns the
--- corner and size it really has.
local function settle(): (Vector2, Vector2)
	local screen = screenSize()
	local size = extent:Min(screen)
	local corner = rest:Min(screen - size):Max(Vector2.zero)
	window.Size = UDim2.fromOffset(size.X, size.Y)
	-- Placed by its middle, so it grows from there as it opens.
	window.Position = UDim2.fromOffset(corner.X + size.X / 2, corner.Y + size.Y / 2)
	return corner, size
end

local paintActive: () -> ()

local function setOpen(on: boolean)
	if on == isOpen then
		return
	end
	isOpen = on
	if on then
		if DevTools.on("hideui") then
			DevTools.set("hideui", false)
		end
		settle()
		window.Visible = true
		pop.Scale = 0.96
		UIKit.tween(pop, MOTION.Normal, { Scale = 1 })
		showTab(currentTab)
	else
		hideSuggestions()
		bar:ReleaseFocus()
		local page = pages[currentTab]
		if page then
			page.Frame.Visible = false
			if page.Hidden then
				page.Hidden()
			end
		end
		curtain.BackgroundTransparency = 0
		UIKit.tween(pop, MOTION.Instant, { Scale = 0.96 }, true)
		task.delay(UIKit.duration(MOTION.Instant), function()
			if not isOpen then
				window.Visible = false
			end
		end)
	end
	paintActive()
end

local function toggle()
	setOpen(not isOpen)
end

--- Follows a drag that starts on `handle`; `onDrag` gets how far it has moved,
--- in the units Size and Position are written in.
local function draggable(handle: GuiObject, onStart: () -> (), onDrag: (Vector2) -> ())
	local from: Vector2? = nil
	handle.InputBegan:Connect(function(input)
		if DevWidgets.press(input) then
			from = Vector2.new(input.Position.X, input.Position.Y)
			onStart()
		end
	end)
	UserInputService.InputChanged:Connect(function(input)
		if
			from
			and (
				input.UserInputType == Enum.UserInputType.MouseMovement
				or input.UserInputType == Enum.UserInputType.Touch
			)
		then
			local at = Vector2.new(input.Position.X, input.Position.Y)
			onDrag((at - from) / math.max(UIKit.scaleOf(window), 0.01))
		end
	end)
	UserInputService.InputEnded:Connect(function(input)
		if DevWidgets.press(input) then
			from = nil
		end
	end)
end

local function buildGrip()
	-- Drawn from frames rather than a glyph: the first version was a "◢"
	-- character, which Gotham may not carry and which read as nothing at all.
	local grip = Instance.new("TextButton")
	grip.Name = "ResizeGrip"
	grip.AutoButtonColor = false
	grip.Text = ""
	grip.BackgroundTransparency = 1
	grip.AnchorPoint = Vector2.new(1, 1)
	grip.Position = UDim2.fromScale(1, 1)
	grip.Size = UDim2.fromOffset(26, 26)
	grip.ZIndex = 20
	grip.Parent = window
	-- Three diagonal ridges, the universal "drag me to resize" mark.
	local ridges = {}
	for i, length in { 16, 10, 4 } do
		local ridge = DevWidgets.box(grip, UDim2.fromOffset(length, 2))
		ridge.BackgroundColor3 = Style.tone("fate")
		ridge.BackgroundTransparency = 0.45
		ridge.AnchorPoint = Vector2.new(0.5, 0.5)
		ridge.Rotation = -45
		local offset = 3 + (i - 1) * 4
		ridge.Position = UDim2.new(0.5, offset, 0.5, offset)
		ridge.ZIndex = 21
		table.insert(ridges, ridge)
	end
	local function shine(to: number)
		for _, ridge in ridges do
			UIKit.tween(ridge, MOTION.Quick, { BackgroundTransparency = to })
		end
	end
	grip.MouseEnter:Connect(function()
		shine(0)
	end)
	grip.MouseLeave:Connect(function()
		shine(0.45)
	end)
	local start = extent
	draggable(grip, function()
		rest, start = settle()
	end, function(moved)
		local least = Vector2.new(DEBUG.PanelMinWidth, DEBUG.PanelMinHeight)
		extent = (start + moved):Min(screenSize() - rest):Max(least)
		settle()
	end)
end

--- The chips beside the DEV button: what is switched on while the panel is
--- closed, so nobody wonders why they cannot be hurt or fall.
local function buildActive()
	active =
		DevWidgets.box(gui, UDim2.new(1, -DEV_EDGE - 56 - S.SM, 0, 30), UDim2.fromOffset(0, S.SM))
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.HorizontalAlignment = Enum.HorizontalAlignment.Right
	layout.VerticalAlignment = Enum.VerticalAlignment.Center
	layout.Padding = UDim.new(0, S.XS)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = active

	local drawn = ""
	paintActive = function()
		devButton.Visible = not DevTools.on("hideui") or isOpen
		active.Visible = not isOpen and not DevTools.on("hideui")
		local on = {}
		local names = {}
		for _, command in DevCommands.Commands do
			if command.Toggle and DevTools.on(command.Toggle) then
				table.insert(on, command)
				table.insert(names, command.Name)
			end
		end
		local flying = DevTools.on("fly") or DevTools.on("freecam")
		local now = table.concat(names, "|") .. (if DevTools.picking() then "|pick" else "")
		if now == drawn then
			return
		end
		drawn = now
		DevWidgets.empty(active)
		if DevTools.picking() then
			DevWidgets.fitted(
				DevWidgets.chip(
					active,
					"Click something to inspect it   x",
					"PRIMARY",
					DevTools.stopPicking
				)
			)
		end
		for i, command in on do
			local chip = DevWidgets.fitted(
				DevWidgets.chip(active, `{command.Label}   x`, "PRIMARY", function()
					runCommand(command, {})
				end)
			)
			chip.LayoutOrder = i
		end
		-- A phone has no Space or Shift: hold these to rise and sink.
		if flying and UserInputService.TouchEnabled then
			for i, way in { { "Up", 1 }, { "Down", -1 } } do
				local chip = DevWidgets.fitted(
					DevWidgets.chip(active, way[1] :: string, nil, function() end)
				)
				chip.LayoutOrder = 100 + i
				chip.InputBegan:Connect(function(input)
					if DevWidgets.press(input) then
						DevTools.setLift(way[2] :: number)
					end
				end)
				chip.InputEnded:Connect(function(input)
					if DevWidgets.press(input) then
						DevTools.setLift(0)
					end
				end)
			end
		else
			DevTools.setLift(0)
		end
	end
	DevTools.onChanged(paintActive)
end

local function buildHeader()
	local header = DevWidgets.box(window, UDim2.new(1, 0, 0, HEADER))
	local handle = Instance.new("TextButton")
	handle.BackgroundTransparency = 1
	handle.Text = ""
	handle.AutoButtonColor = false
	handle.Size = UDim2.fromScale(1, 1)
	handle.Parent = header
	local start = Vector2.zero
	draggable(handle, function()
		start = settle()
	end, function(moved)
		rest = start + moved
		rest = settle()
	end)

	local title = DevWidgets.text(
		header,
		"DEVELOPER",
		15,
		"ACCENT",
		UDim2.fromOffset(S.MD + S.XS, 0),
		UDim2.new(0, 130, 1, 0)
	)
	title.Font = Style.Fonts.Display

	local field
	field, bar = DevWidgets.field(header, "Run a command, or describe what you want")
	field.AnchorPoint = Vector2.new(0, 0.5)
	field.Position = UDim2.new(0, RAIL + S.MD * 2, 0.5, 0)
	field.Size = UDim2.new(1, -(RAIL + S.MD * 3) - 40, 0, DevWidgets.FIELD)

	local close = DevWidgets.chip(header, "x", "GHOST", toggle)
	close.AnchorPoint = Vector2.new(1, 0.5)
	close.Position = UDim2.new(1, -S.MD, 0.5, 0)
	close.Size = UDim2.fromOffset(DevWidgets.FIELD, DevWidgets.FIELD)
	close.TextSize = 16

	local rule = UIKit.divider(header)
	rule.AnchorPoint = Vector2.new(0, 1)
	rule.Position = UDim2.fromScale(0, 1)

	-- suggestions float over the page, under the bar
	suggestFrame = UIKit.surface(window, "RAISED")
	suggestFrame.Position = UDim2.fromOffset(RAIL + S.MD * 2, HEADER - S.XS)
	suggestFrame.Size = UDim2.new(1, -(RAIL + S.MD * 3) - 40, 0, 0)
	suggestFrame.AutomaticSize = Enum.AutomaticSize.Y
	suggestFrame.BackgroundTransparency = 0
	suggestFrame.ZIndex = 30
	suggestFrame.Visible = false
	UITheme.pad(suggestFrame, S.XS)
	UIKit.list(suggestFrame, 1)

	bar:GetPropertyChangedSignal("Text"):Connect(function()
		if bar:IsFocused() then
			refreshSuggestions()
		end
	end)
	bar.Focused:Connect(refreshSuggestions)
	bar.FocusLost:Connect(function(enter)
		if enter then
			-- Words that name no command pick the suggestion instead of failing.
			local name = DevCore.parse(bar.Text)
			local best = suggestions[highlighted]
			if name and not DevCore.index(DevCommands)[name] and best and best.Text then
				bar.Text = best.Text
				bar:CaptureFocus()
				bar.CursorPosition = #bar.Text + 1
				refreshSuggestions()
				return
			end
			runLine(bar.Text)
			bar.Text = ""
			hideSuggestions()
		else
			task.delay(0.2, function() -- let a click on a suggestion land first
				if not bar:IsFocused() then
					hideSuggestions()
				end
			end)
		end
	end)
	return function(compact: boolean)
		-- On a narrow panel the bar takes the title's room.
		title.Visible = not compact
		local x = if compact then S.MD else RAIL + S.MD * 2
		field.Position = UDim2.new(0, x, 0.5, 0)
		field.Size = UDim2.new(1, -x - S.MD * 2 - DevWidgets.FIELD, 0, DevWidgets.FIELD)
		suggestFrame.Position = UDim2.fromOffset(x, HEADER - S.XS)
		suggestFrame.Size = UDim2.new(1, -x - S.MD * 2 - DevWidgets.FIELD, 0, 0)
	end
end

local function buildTabs()
	local rail = DevWidgets.box(
		window,
		UDim2.new(0, RAIL, 1, -HEADER - FOOTER - S.SM),
		UDim2.fromOffset(S.MD, HEADER + S.SM)
	)
	marker = DevWidgets.box(rail, UDim2.fromOffset(3, 36))
	marker.BackgroundTransparency = 0
	marker.BackgroundColor3 = Style.tone("fate")
	marker.ZIndex = 3

	local strip = Instance.new("ScrollingFrame")
	strip.BackgroundTransparency = 1
	strip.BorderSizePixel = 0
	strip.ScrollBarThickness = 0
	strip.ScrollingDirection = Enum.ScrollingDirection.X
	strip.AutomaticCanvasSize = Enum.AutomaticSize.X
	strip.CanvasSize = UDim2.new()
	strip.Position = UDim2.fromOffset(S.MD, HEADER + S.XS)
	strip.Size = UDim2.new(1, -S.MD * 2, 0, STRIP - S.XS)
	strip.Parent = window
	local layout = Instance.new("UIListLayout")
	layout.FillDirection = Enum.FillDirection.Horizontal
	layout.Padding = UDim.new(0, S.XS)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = strip

	for i, tab in TABS do
		local button = Instance.new("TextButton")
		button.AutoButtonColor = false
		button.BorderSizePixel = 0
		button.Font = Style.Fonts.Label
		button.Text = tab.Label
		button.TextSize = 15
		button.TextXAlignment = Enum.TextXAlignment.Left
		button.TextColor3 = UITheme.TextSecondary
		button.BackgroundColor3 = Style.tone("fate")
		button.BackgroundTransparency = 1
		button.Position = UDim2.fromOffset(0, (i - 1) * 40)
		button.Size = UDim2.new(1, 0, 0, 36)
		button.Parent = rail
		local pad = Instance.new("UIPadding")
		pad.PaddingLeft = UDim.new(0, S.MD)
		pad.Parent = button
		button.MouseEnter:Connect(function()
			if currentTab ~= tab.Id then
				UIKit.tween(button, MOTION.Quick, {
					TextColor3 = UITheme.TextPrimary,
					BackgroundTransparency = 0.95,
				})
			end
		end)
		button.MouseLeave:Connect(function()
			if currentTab ~= tab.Id then
				UIKit.tween(button, MOTION.Quick, {
					TextColor3 = UITheme.TextSecondary,
					BackgroundTransparency = 1,
				})
			end
		end)
		local function go()
			if currentTab ~= tab.Id then
				showTab(tab.Id)
			end
		end
		button.Activated:Connect(go)
		local chip = DevWidgets.fitted(DevWidgets.chip(strip, tab.Label, nil, go), S.SM)
		chip.LayoutOrder = i
		table.insert(tabButtons, { Id = tab.Id, Rail = button, Strip = chip })
	end
	return rail, strip
end

local function buildFooter(strip: GuiObject): () -> ()
	local footer = DevWidgets.box(window, UDim2.new(1, 0, 0, FOOTER), UDim2.new(0, 0, 1, -FOOTER))
	local rule = UIKit.divider(footer)
	rule.Position = UDim2.new()
	local text = DevWidgets.text(
		footer,
		`{DEBUG.PanelKey} opens and closes this. Drag the top to move it, the corner to resize.`,
		12,
		"MUTED",
		UDim2.fromOffset(S.MD + S.XS, 0),
		UDim2.new(1, -LIVE - 50, 1, 0)
	)
	footerText = text
	-- The last reply is a way into all of them.
	local open = Instance.new("TextButton")
	open.BackgroundTransparency = 1
	open.Text = ""
	open.Position = text.Position
	open.Size = text.Size
	open.Parent = footer
	open.Activated:Connect(function()
		showTab("OUTPUT")
	end)
	local live = DevWidgets.text(
		footer,
		"",
		12,
		"SECONDARY",
		UDim2.new(1, -LIVE - 30, 0, 0),
		UDim2.new(0, LIVE, 1, 0)
	)
	live.TextXAlignment = Enum.TextXAlignment.Right
	return function()
		local at = DevTools.position()
		local place = if at then string.format("%d, %d, %d     ", at.X, at.Y, at.Z) else ""
		-- A narrow window gives the room to what the tools say.
		local narrow = strip.Visible
		text.Size = UDim2.new(1, if narrow then -100 else -LIVE - 50, 1, 0)
		live.Text = `{if narrow then "" else place}{math.round(DevMonitor.fps())} fps`
	end
end

local function build()
	gui = Instance.new("ScreenGui")
	gui.Name = "LuckboundDevPanel"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 50
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	-- Up beside Roblox's own buttons, so the DEV button covers none of the HUD.
	gui.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets
	gui:SetAttribute("DevPanel", true)
	gui.Parent = player:WaitForChild("PlayerGui")

	devButton = DevWidgets.chip(gui, "DEV", "GHOST", toggle)
	devButton.AnchorPoint = Vector2.new(1, 0)
	devButton.Position = UDim2.new(1, -DEV_EDGE, 0, S.SM)
	devButton.Size = UDim2.fromOffset(56, 30)
	buildActive()

	window = UIKit.surface(gui, "PANEL")
	window.AnchorPoint = Vector2.new(0.5, 0.5)
	window.Visible = false
	window.Active = true -- clicks on the panel are not clicks on the world
	pop = Instance.new("UIScale")
	pop.Parent = window
	-- First person holds the mouse; an open panel lets it go.
	local free = Instance.new("TextButton")
	free.Modal = true
	free.BackgroundTransparency = 1
	free.Text = ""
	free.Size = UDim2.fromOffset(1, 1)
	free.Parent = window

	TABS = {
		{ Id = "QUICK", Label = "Quick", Build = buildQuick },
		{
			Id = "TELEPORT",
			Label = "Teleport",
			Build = function(parent)
				return DevTeleport.build(parent, say)
			end,
		},
		{
			Id = "EXPLORER",
			Label = "Explorer",
			Build = function(parent)
				return DevExplorer.build(parent, {
					Say = say,
					Open = function()
						currentTab = "EXPLORER"
						setOpen(true)
					end,
					Close = function()
						setOpen(false)
					end,
				})
			end,
		},
		{ Id = "COMMANDS", Label = "Commands", Build = buildCommands },
		{ Id = "PERFORMANCE", Label = "Performance", Build = DevMonitor.build },
		{ Id = "OUTPUT", Label = "Output", Build = buildOutput },
	}

	local fitHeader = buildHeader()
	local rail, strip = buildTabs()
	local paintFooter = buildFooter(strip)
	body = DevWidgets.box(window)
	body.ClipsDescendants = true
	-- One pixel in, so a border on the page's edge is not clipped away.
	UITheme.pad(body, 1)
	curtain = DevWidgets.box(body)
	curtain.ZIndex = 10
	buildGrip()

	local function fit()
		local width = window.AbsoluteSize.X / math.max(UIKit.scaleOf(window) * pop.Scale, 0.01)
		local compact = width < DEBUG.PanelCompactWidth
		rail.Visible = not compact
		strip.Visible = compact
		fitHeader(compact)
		local x = if compact then S.MD else RAIL + S.MD * 2
		local y = HEADER + S.SM + (if compact then STRIP else 0)
		body.Position = UDim2.fromOffset(x, y)
		body.Size = UDim2.new(1, -x - S.MD, 1, -y - FOOTER - S.SM)
	end
	window:GetPropertyChangedSignal("Size"):Connect(fit)
	settle()
	fit()
	gui:GetPropertyChangedSignal("AbsoluteSize"):Connect(settle)

	-- What the bar's keys do.
	UserInputService.InputBegan:Connect(function(input)
		local key = input.KeyCode
		if key == (Enum.KeyCode :: any)[DEBUG.PanelKey] and not bar:IsFocused() then
			toggle()
			return
		end
		if not bar:IsFocused() then
			return
		end
		if key == Enum.KeyCode.Tab then
			if accept() then
				task.defer(function() -- the Tab itself lands in the box; take it back out
					bar.Text = string.gsub(bar.Text, "\t", "")
					bar.CursorPosition = #bar.Text + 1
				end)
			end
		elseif key == Enum.KeyCode.Down then
			if #suggestions > 0 then
				highlighted = highlighted % #suggestions + 1
				drawSuggestions()
			end
		elseif key == Enum.KeyCode.Up then
			if #suggestions > 0 and bar.Text ~= "" then
				highlighted = (highlighted - 2) % #suggestions + 1
				drawSuggestions()
			elseif #history > 0 then
				historyAt = math.max(1, historyAt - 1)
				bar.Text = history[historyAt]
				bar.CursorPosition = #bar.Text + 1
			end
		end
	end)

	-- Live numbers: only while the panel is open.
	local since = 0
	RunService.RenderStepped:Connect(function(dt)
		if not isOpen then
			return
		end
		DevMonitor.count(dt)
		since += dt
		if since >= 1 / DEBUG.PanelRefreshHz then
			since = 0
			paintFooter()
			local page = pages[currentTab]
			if page and page.Refresh then
				page.Refresh()
			end
		end
	end)

	DebugCommands.onOutput(say)
	DebugCommands.bindPanel(toggle, function()
		table.clear(entries)
		onEntry()
	end)
	DebugCommands.bindPick(function()
		if not pages.EXPLORER then
			-- Built out of sight, so picking works before the page is ever opened.
			for _, tab in TABS do
				if tab.Id == "EXPLORER" then
					pages.EXPLORER = tab.Build(body)
					pages.EXPLORER.Frame.Visible = false
				end
			end
		end
		DevExplorer.pick()
	end)

	-- Everything the game prints on this client, beside the replies.
	local KIND = {
		[Enum.MessageType.MessageOutput] = "PRINT",
		[Enum.MessageType.MessageInfo] = "PRINT",
		[Enum.MessageType.MessageWarning] = "WARNING",
		[Enum.MessageType.MessageError] = "ERROR",
	}
	local function printed(text: string, kind: Enum.MessageType)
		-- A command's reply is printed too; it is already here.
		if string.sub(text, 1, 6) ~= "[cmd] " then
			log(text, KIND[kind] or "PRINT")
		end
	end
	for _, line in LogService:GetLogHistory() do
		printed(line.message, line.messageType)
	end
	LogService.MessageOut:Connect(printed)
	paintActive()
end

function DevPanel.init(): ()
	-- The same gate DebugSystem applies to every SERVER command. Anyone else
	-- never sees the panel at all.
	if DebugCommands.allowed() then
		build()
	end
end

return DevPanel
