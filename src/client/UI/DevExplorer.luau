--!strict
-- The developer panel's EXPLORER page: everything in the running game as this
-- client sees it. A searchable tree on the left; on the right, the selected
-- object's properties, attributes and tags, live, and editable where the
-- engine allows.
--
-- EVERY CHANGE HERE IS LOCAL. It is this client's copy: nobody else sees an
-- edit, and server-only containers (ServerStorage and so on) are not listed
-- because they never reach a client.
--
-- Only rows on screen exist (DevWidgets.list), so a folder of five thousand
-- parts opens as fast as one of five. Search walks the game a few
-- milliseconds a frame and fills in as it goes.

local CollectionService = game:GetService("CollectionService")
local Players = game:GetService("Players")
local ReflectionService = game:GetService("ReflectionService")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local DevCore = require(Root.Core.DevCore)
local GameConfig = require(Root.Core.GameConfig)
local UITheme = require(Root.Core.UITheme)

local DevTools = require(script.Parent.Parent.Controllers.DevTools)
local DevWidgets = require(script.Parent.DevWidgets)
local Style = require(script.Parent.Sigil.SigilStyle)
local UIKit = require(script.Parent.UIKit)

local DevExplorer = {}

local DEBUG = GameConfig.Debug
local S = UITheme.Space
local QUICK = UITheme.Motion.Quick
local ROW = 24
local INDENT = 14
local player = Players.LocalPlayer

-- What the top of the tree shows, in this order.
local SERVICES = {
	"Workspace",
	"Players",
	"Lighting",
	"MaterialService",
	"ReplicatedFirst",
	"ReplicatedStorage",
	"StarterGui",
	"StarterPack",
	"StarterPlayer",
	"SoundService",
	"TextChatService",
	"Teams",
}

-- A class's colour, by the first of these it is.
local KINDS: { { string | Color3 } } = {
	{ "GuiBase", Color3.fromRGB(176, 148, 255) },
	{ "UIBase", Color3.fromRGB(176, 148, 255) },
	{ "BasePart", Color3.fromRGB(110, 214, 240) },
	{ "LuaSourceContainer", Color3.fromRGB(132, 222, 150) },
	{ "Light", Color3.fromRGB(250, 222, 120) },
	{ "Sound", Color3.fromRGB(244, 148, 190) },
	{ "Model", Color3.fromRGB(232, 184, 92) },
	{ "Folder", Color3.fromRGB(232, 184, 92) },
	{ "ValueBase", Color3.fromRGB(160, 176, 200) },
	{ "Humanoid", Color3.fromRGB(240, 132, 96) },
	{ "Player", Color3.fromRGB(240, 132, 96) },
}
local PLAIN = Color3.fromRGB(150, 144, 184)
local colours: { [string]: Color3 } = {}
local function colourOf(object: Instance): Color3
	local known = colours[object.ClassName]
	if known then
		return known
	end
	local found = PLAIN
	for _, kind in KINDS do
		if object:IsA(kind[1] :: any) then
			found = kind[2] :: Color3
			break
		end
	end
	colours[object.ClassName] = found
	return found
end

-- Property groups worth seeing first; the rest follow by name.
local FIRST =
	{ "Data", "Transform", "Appearance", "Part", "Collision", "Text", "Image", "Behavior" }

type Row = { Object: Instance, Depth: number, Kids: boolean, Where: string? }
type Line = {
	Kind: string, -- "GROUP", "PROPERTY", "ATTRIBUTE" or "TAG"
	Name: string,
	Type: string?,
	Write: boolean?,
}

--- "Workspace.Hub.Gate": the way to an object, as code would write it.
local function pathOf(object: Instance): string
	local names = {}
	local at: Instance? = object
	while at and at ~= game do
		local name = at.Name
		table.insert(
			names,
			1,
			if string.match(name, "^[%a_][%w_]*$") then "." .. name else `["{name}"]`
		)
		at = at.Parent
	end
	return "game" .. table.concat(names)
end

-- === values as text ======================================================

local function n(value: number): string
	return (string.gsub(DevCore.number(value), ",", ""))
end
local function show(value: any): string
	local kind = typeof(value)
	if kind == "number" then
		return n(value)
	elseif kind == "string" then
		return (string.gsub(string.sub(value, 1, 300), "%s+", " "))
	elseif kind == "Vector3" then
		return `{n(value.X)}, {n(value.Y)}, {n(value.Z)}`
	elseif kind == "Vector2" then
		return `{n(value.X)}, {n(value.Y)}`
	elseif kind == "Color3" then
		return `{math.round(value.R * 255)}, {math.round(value.G * 255)}, {math.round(value.B * 255)}`
	elseif kind == "CFrame" then
		local x, y, z = value:ToEulerAnglesYXZ()
		return `{show(value.Position)}  |  {n(math.deg(x))}°, {n(math.deg(y))}°, {n(math.deg(z))}°`
	elseif kind == "EnumItem" then
		return value.Name
	elseif kind == "UDim2" then
		return `{n(value.X.Scale)}, {n(value.X.Offset)}, {n(value.Y.Scale)}, {n(value.Y.Offset)}`
	elseif kind == "UDim" then
		return `{n(value.Scale)}, {n(value.Offset)}`
	elseif kind == "Instance" then
		return value.Name
	elseif value == nil then
		return "-"
	end
	return tostring(value)
end

--- Text back into a value of the same type as `old`, or nil if it is not one.
local function read(text: string, old: any): any
	local kind = typeof(old)
	if kind == "string" then
		return text
	elseif kind == "boolean" then
		local lower = string.lower(text)
		return if lower == "true" then true elseif lower == "false" then false else nil
	elseif kind == "EnumItem" then
		for _, item in old.EnumType:GetEnumItems() do
			if string.lower(item.Name) == string.lower(text) then
				return item
			end
		end
		return nil
	end
	local function take(count: number): { number }?
		return DevCore.numbers(text, count)
	end
	if kind == "number" then
		local v = take(1)
		return if v then v[1] else nil
	elseif kind == "Vector3" then
		local v = take(3)
		return if v then Vector3.new(v[1], v[2], v[3]) else nil
	elseif kind == "Vector2" then
		local v = take(2)
		return if v then Vector2.new(v[1], v[2]) else nil
	elseif kind == "Color3" then
		local v = take(3)
		return if v then Color3.fromRGB(v[1], v[2], v[3]) else nil
	elseif kind == "UDim2" then
		local v = take(4)
		return if v then UDim2.new(v[1], v[2], v[3], v[4]) else nil
	elseif kind == "UDim" then
		local v = take(2)
		return if v then UDim.new(v[1], v[2]) else nil
	end
	return nil
end
local EDITABLE = {
	string = true,
	boolean = true,
	EnumItem = true,
	number = true,
	Vector3 = true,
	Vector2 = true,
	Color3 = true,
	UDim2 = true,
	UDim = true,
}

-- === what an object has ==================================================

local cache: { [string]: { Line } } = {}
local function propertiesOf(class: string): { Line }
	local known = cache[class]
	if known then
		return known
	end
	local groups: { [string]: { Line } } = {}
	local names = {}
	local ok, list = pcall(function()
		return (ReflectionService :: any):GetPropertiesOfClass(class)
	end)
	for _, p in if ok and list then list else {} do
		local display = p.Display or {}
		if p.Permits and p.Permits.Read ~= nil and not display.DeprecationMessage then
			local group = display.Category or "Other"
			if not groups[group] then
				groups[group] = {}
				table.insert(names, group)
			end
			table.insert(groups[group], {
				Kind = "PROPERTY",
				Name = p.Name,
				Type = p.Type and p.Type.ScriptType,
				Write = p.Permits.Write ~= nil,
			})
		end
	end
	table.sort(names, function(a, b)
		local x, y = table.find(FIRST, a) or 99, table.find(FIRST, b) or 99
		return if x == y then a < b else x < y
	end)
	local out: { Line } = {}
	for _, group in names do
		table.insert(out, { Kind = "GROUP", Name = group })
		table.sort(groups[group], function(a, b)
			return a.Name < b.Name
		end)
		for _, line in groups[group] do
			table.insert(out, line)
		end
	end
	cache[class] = out
	return out
end

-- === the page ============================================================

export type Host = {
	Say: (string, boolean) -> (),
	Open: () -> (), -- show the panel on this page
	Close: () -> (), -- get the panel out of the way
}

function DevExplorer.build(parent: Instance, host: Host): DevWidgets.Page
	local page = DevWidgets.box(parent)

	local rows: { Row } = {}
	local open: { [Instance]: { RBXScriptConnection } } = {}
	local selected: Instance? = nil
	local stale = true
	local query: DevCore.Search = DevCore.search("")
	local searching: thread? = nil
	local tree: DevWidgets.List
	local detail: DevWidgets.List
	local lines: { Line } = {}
	local filter = ""
	local removed: { Object: Instance, Parent: Instance }? = nil

	local left = DevWidgets.box(page)
	local right = UIKit.surface(page, "RAISED")
	right.BackgroundTransparency = 0.35

	-- === search and shortcuts ===
	local searchFrame, searchBox = DevWidgets.field(left, "Search:  name   class:part   tag:glow")
	local shortcuts = DevWidgets.flow(left)
	shortcuts.Position = UDim2.fromOffset(0, DevWidgets.FIELD + S.XS)
	local treeHolder = DevWidgets.box(left)
	local counted = DevWidgets.text(left, "", 12, "MUTED")
	counted.AnchorPoint = Vector2.new(0, 1)
	counted.Position = UDim2.fromScale(0, 1)
	counted.Size = UDim2.new(1, 0, 0, 16)

	-- === the tree ===
	local function childrenOf(object: Instance): { Instance }
		local children = object:GetChildren()
		table.sort(children, function(a, b)
			local x, y = a.Name, b.Name
			return if x == y then a.ClassName < b.ClassName else DevCore.naturalLess(x, y)
		end)
		return children
	end
	local function walk(object: Instance, depth: number)
		table.insert(rows, { Object = object, Depth = depth, Kids = #object:GetChildren() > 0 })
		if open[object] then
			for _, child in childrenOf(object) do
				walk(child, depth + 1)
			end
		end
	end
	local function rebuild()
		stale = false
		if not query.Empty then
			return
		end
		rows = {}
		for _, name in SERVICES do
			local ok, service = pcall(game.GetService, game, name)
			if ok and service then
				walk(service, 0)
			end
		end
		tree.Count(#rows)
		counted.Text = `{DevCore.number(#rows)} rows open`
	end
	local function setOpen(object: Instance, on: boolean)
		local held = open[object]
		if on and not held then
			local function touch()
				stale = true
			end
			open[object] = {
				object.ChildAdded:Connect(touch),
				object.ChildRemoved:Connect(touch),
			}
		elseif held and not on then
			for _, connection in held do
				connection:Disconnect()
			end
			open[object] = nil
		end
	end

	local glow: Highlight? = nil
	local outline: Frame? = nil
	local function clearGlow()
		if glow then
			glow:Destroy()
			glow = nil
		end
		if outline then
			outline:Destroy()
			outline = nil
		end
	end
	-- What you select lights up where it is: in the world, or on the screen.
	local function drawGlow(object: Instance)
		clearGlow()
		if object:IsA("BasePart") or object:IsA("Model") then
			if object == Workspace or object:IsA("Terrain") then
				return
			end
			local light = Instance.new("Highlight")
			light.Name = "LuckboundDevGlow"
			light.Adornee = object
			light.DepthMode = Enum.HighlightDepthMode.AlwaysOnTop
			light.FillColor = Style.tone("system")
			light.OutlineColor = Style.tone("system")
			light.FillTransparency = 0.92
			light.Parent = page
			glow = light
		elseif object:IsA("GuiObject") then
			local screen = page:FindFirstAncestorWhichIsA("ScreenGui")
			if screen and not object:IsDescendantOf(screen) then
				local scale = UIKit.scaleOf(page)
				local frame = DevWidgets.box(screen)
				local shift = object.AbsolutePosition - screen.AbsolutePosition
				frame.Position = UDim2.fromOffset(shift.X / scale, shift.Y / scale)
				frame.Size =
					UDim2.fromOffset(object.AbsoluteSize.X / scale, object.AbsoluteSize.Y / scale)
				frame.ZIndex = -1
				UITheme.stroke(frame, Style.tone("system"), 2)
				outline = frame
			end
		end
	end

	-- === the selected object ===
	local title = DevWidgets.text(
		right,
		"Nothing selected",
		17,
		"ACCENT",
		UDim2.fromOffset(S.MD, S.SM),
		UDim2.new(1, -S.MD * 2, 0, 20)
	)
	local class = DevWidgets.text(
		right,
		"Click a row, or pick something in the world.",
		12,
		"MUTED",
		UDim2.fromOffset(S.MD, S.SM + 20),
		UDim2.new(1, -S.MD * 2, 0, 16)
	)
	local path = Instance.new("TextBox")
	path.BackgroundTransparency = 1
	path.ClearTextOnFocus = false
	path.TextEditable = false
	path.Font = Enum.Font.Code
	path.TextSize = 12
	path.TextColor3 = Style.tone("system")
	path.TextXAlignment = Enum.TextXAlignment.Left
	path.TextTruncate = Enum.TextTruncate.AtEnd
	path.Text = ""
	path.Position = UDim2.fromOffset(S.MD, S.SM + 38)
	path.Size = UDim2.new(1, -S.MD * 2, 0, 18)
	path.Parent = right
	-- Clicking the path selects all of it, ready to copy.
	path.Focused:Connect(function()
		path.SelectionStart = 1
		path.CursorPosition = #path.Text + 1
	end)
	local actions = DevWidgets.flow(right)
	actions.Position = UDim2.fromOffset(S.MD, S.SM + 62)
	actions.Size = UDim2.new(1, -S.MD * 2, 0, 0)
	local filterFrame, _ = DevWidgets.field(right, "Filter properties", function(text)
		filter = text
		DevExplorer.refreshLines()
	end)
	filterFrame.Size = UDim2.new(1, -S.MD * 2, 0, 28)
	local detailHolder = DevWidgets.box(right)
	local none = DevWidgets.nothing(detailHolder, "No property by that name.")
	none.Visible = false
	local function fitRight()
		local top = S.SM + 62 + actions.AbsoluteSize.Y / math.max(UIKit.scaleOf(page), 0.01) + S.SM
		filterFrame.Position = UDim2.fromOffset(S.MD, top)
		detailHolder.Position = UDim2.fromOffset(S.MD, top + 28 + S.XS)
		detailHolder.Size = UDim2.new(1, -S.MD - S.XS, 1, -(top + 28 + S.XS + S.SM))
	end
	actions:GetPropertyChangedSignal("AbsoluteSize"):Connect(fitRight)

	local function valueOf(line: Line): any
		local object = selected :: any
		if not object then
			return nil
		end
		if line.Kind == "ATTRIBUTE" then
			return object:GetAttribute(line.Name)
		end
		local ok, value = pcall(function()
			return object[line.Name]
		end)
		return if ok then value else nil
	end
	local function change(line: Line, value: any)
		local object = selected :: any
		if not object or value == nil then
			host.Say(`that is not a value {line.Name} can take`, false)
			return
		end
		local ok, err = pcall(function()
			if line.Kind == "ATTRIBUTE" then
				object:SetAttribute(line.Name, value)
			else
				object[line.Name] = value
			end
		end)
		if ok then
			host.Say(`{object.Name}.{line.Name} = {show(value)} (only on your screen)`, true)
		else
			host.Say(tostring(err), false)
		end
		detail.Paint()
	end

	detail = DevWidgets.list(detailHolder, ROW, function(row)
		local name = DevWidgets.text(row, "", 13, "SECONDARY", nil, UDim2.new(0.42, -S.SM, 1, 0))
		name.Name = "Label"
		local swatch = DevWidgets.box(row, UDim2.fromOffset(12, 12), UDim2.new(0.42, 0, 0.5, -6))
		swatch.Name = "Swatch"
		swatch.BackgroundTransparency = 0
		UITheme.stroke(swatch, Style.Violet, 1)
		local value = Instance.new("TextBox")
		value.Name = "Value"
		value.BackgroundTransparency = 1
		value.ClearTextOnFocus = false
		value.Font = Style.Fonts.Body
		value.TextSize = 13
		value.TextXAlignment = Enum.TextXAlignment.Left
		value.TextTruncate = Enum.TextTruncate.AtEnd
		value.Parent = row
		local rule = UIKit.divider(row)
		rule.AnchorPoint = Vector2.new(0, 1)
		rule.Position = UDim2.fromScale(0, 1)
		rule.BackgroundTransparency = 0.85
		local editing: Line? = nil
		value.Focused:Connect(function()
			local line = lines[row:GetAttribute("Index") :: number]
			editing = if value.TextEditable then line else nil
			value.TextColor3 = Style.tone("fate")
		end)
		value.FocusLost:Connect(function(enter)
			local line = editing
			editing = nil
			if line and enter then
				change(line, read(value.Text, valueOf(line)))
			end
			detail.Paint()
		end)
		-- A true or false needs one click, not a typed word.
		row.Activated:Connect(function()
			local line = lines[row:GetAttribute("Index") :: number]
			local now = if line then valueOf(line) else nil
			if line and line.Write and type(now) == "boolean" then
				change(line, not now)
			elseif typeof(now) == "Instance" then
				DevExplorer.select(now)
			end
		end)
	end, function(row, index)
		local line = lines[index]
		if not line then
			return
		end
		local name = row:FindFirstChild("Label") :: TextLabel
		local value = row:FindFirstChild("Value") :: TextBox
		local swatch = row:FindFirstChild("Swatch") :: Frame
		local group = line.Kind == "GROUP"
		name.Text = if group then string.upper(line.Name) else line.Name
		name.Font = if group then Style.Fonts.Label else Style.Fonts.Body
		name.TextSize = if group then 11 else 13
		name.TextColor3 = if group then Style.tone("fate") else UITheme.TextSecondary
		row.BackgroundTransparency = if group then 0.94 else 1
		value.Visible = not group and line.Kind ~= "TAG"
		if not value.Visible then
			swatch.Visible = false
			return
		end
		if value:IsFocused() then
			return
		end
		local now = valueOf(line)
		local kind = typeof(now)
		local coloured = kind == "Color3"
		swatch.Visible = coloured
		if coloured then
			swatch.BackgroundColor3 = now
		end
		local inset = if coloured then 18 else 0
		value.Position = UDim2.new(0.42, inset, 0, 0)
		value.Size = UDim2.new(0.58, -inset - S.SM, 1, 0)
		value.Text = show(now)
		-- Booleans and links to other objects are clicked, so the click goes
		-- through to the row.
		value.TextEditable = line.Write == true and EDITABLE[kind] == true and kind ~= "boolean"
		value.Active = kind ~= "boolean" and kind ~= "Instance"
		value.Interactable = value.Active
		value.TextColor3 = if kind == "boolean"
			then (if now then Style.tone("system") else UITheme.TextMuted)
			elseif kind == "Instance" then Style.tone("system")
			elseif line.Write then UITheme.TextPrimary
			else UITheme.TextMuted
	end)

	function DevExplorer.refreshLines()
		lines = {}
		local object = selected
		if object then
			local held: Line? = nil
			local function add(line: Line)
				if line.Kind == "GROUP" then
					held = line
				elseif DevCore.matches(line.Name, filter) then
					if held then
						table.insert(lines, held)
						held = nil
					end
					table.insert(lines, line)
				end
			end
			local attributes = {}
			for name in object:GetAttributes() do
				table.insert(attributes, name)
			end
			table.sort(attributes)
			add({ Kind = "GROUP", Name = "Attributes" })
			for _, name in attributes do
				add({ Kind = "ATTRIBUTE", Name = name, Write = true })
			end
			add({ Kind = "GROUP", Name = "Tags" })
			for _, name in object:GetTags() do
				add({ Kind = "TAG", Name = name })
			end
			for _, line in propertiesOf(object.ClassName) do
				add(line)
			end
		end
		detail.Count(#lines)
		none.Visible = object ~= nil and #lines == 0
	end

	-- === what you can do with it ===
	local function middleOf(object: Instance): (Vector3?, number)
		if not object:IsDescendantOf(Workspace) then
			return nil, 0 -- stored, or on a screen: its position is not a place
		end
		if object:IsA("Attachment") then
			return object.WorldPosition, 4
		elseif object:IsA("PVInstance") and object ~= Workspace then
			if object:IsA("Model") then
				local frame, size = object:GetBoundingBox()
				return frame.Position, size.Magnitude / 2
			end
			local size = if object:IsA("BasePart") then object.Size.Magnitude / 2 else 4
			return object:GetPivot().Position, size
		end
		local near = object:FindFirstAncestorWhichIsA("PVInstance")
			or object:FindFirstChildWhichIsA("PVInstance", true)
		if near and near ~= Workspace then
			return middleOf(near)
		end
		return nil, 0
	end
	local function act(text: string, style: string?, fn: (Instance, TextButton) -> ()): TextButton
		local chip: TextButton
		chip = DevWidgets.fitted(DevWidgets.chip(actions, text, style, function()
			if selected then
				fn(selected, chip)
			end
		end))
		return chip
	end
	act("Go to", "PRIMARY", function(object)
		local at, reach = middleOf(object)
		if at then
			local ok, text = DevTools.travelAbove(at, object.Name, reach + 4)
			host.Say(text, ok)
		else
			host.Say(`{object.Name} has no place in the world`, false)
		end
	end)
	act("Look at", nil, function(object)
		local at, reach = middleOf(object)
		if at then
			local ok, text = DevTools.lookAt(at, reach, object.Name)
			host.Say(text, ok)
		else
			host.Say(`{object.Name} has no place in the world`, false)
		end
	end)
	local concealed: { [Instance]: { [Instance]: any } } = {}
	local hide: TextButton
	hide = act("Hide", nil, function(object, chip)
		local held = concealed[object]
		if held then
			for thing, was in held do
				if thing:IsA("BasePart") then
					thing.LocalTransparencyModifier = was
				else
					(thing :: any)[if thing:IsA("GuiObject") then "Visible" else "Enabled"] = was
				end
			end
			concealed[object] = nil
			chip.Text = "Hide"
			return
		end
		local record: { [Instance]: any } = {}
		local function conceal(thing: Instance)
			if thing:IsA("BasePart") then
				record[thing] = thing.LocalTransparencyModifier
				thing.LocalTransparencyModifier = 1
			elseif thing:IsA("GuiObject") then
				record[thing] = thing.Visible
				thing.Visible = false
			elseif
				thing:IsA("LayerCollector")
				or thing:IsA("Light")
				or thing:IsA("ParticleEmitter")
				or thing:IsA("Beam")
				or thing:IsA("Trail")
			then
				record[thing] = (thing :: any).Enabled;
				(thing :: any).Enabled = false
			end
		end
		conceal(object)
		if not object:IsA("GuiObject") then
			for _, thing in object:GetDescendants() do
				conceal(thing)
			end
		end
		concealed[object] = record
		chip.Text = "Show"
	end)
	act("Print path", nil, function(object)
		print(pathOf(object))
		host.Say(pathOf(object), true)
	end)
	local undo: TextButton
	act("Remove", "DANGER", function(object, chip)
		if object.Parent == nil or object.Parent == game then
			host.Say(`{object.Name} cannot be removed`, false)
			return
		end
		if chip.Text ~= "Sure?" then
			chip.Text = "Sure?"
			task.delay(2.5, function()
				chip.Text = "Remove"
			end)
			return
		end
		chip.Text = "Remove"
		local home = object.Parent :: Instance
		local ok, err = pcall(function()
			object.Parent = nil
		end)
		if ok then
			removed = { Object = object, Parent = home }
			undo.Visible = true
			host.Say(`removed {object.Name} on your screen -- Undo brings it back`, true)
			DevExplorer.select(home)
		else
			host.Say(tostring(err), false)
		end
	end)
	undo = act("Undo", nil, function()
		local last = removed
		if not last then
			host.Say("nothing to bring back", false)
			return
		end
		removed = nil
		undo.Visible = false
		host.Say(`{last.Object.Name} is back`, true)
		last.Object.Parent = last.Parent
		DevExplorer.select(last.Object)
	end)

	undo.Visible = false
	-- Nothing to act on until something is chosen.
	actions.Visible, filterFrame.Visible = false, false

	-- === selecting ===
	--- Selects an object, opening the tree down to it.
	function DevExplorer.select(object: Instance, keepSearch: boolean?)
		selected = object
		actions.Visible, filterFrame.Visible = true, true
		title.Text = object.Name
		class.Text = `{object.ClassName}   {DevCore.number(#object:GetChildren())} children`
		path.Text = pathOf(object)
		hide.Text = if concealed[object] then "Show" else "Hide"
		drawGlow(object)
		DevExplorer.refreshLines()
		detail.Frame.CanvasPosition = Vector2.zero
		if not keepSearch then
			if searchBox.Text ~= "" then
				searchBox.Text = "" -- also clears the query, through its listener
			end
			local at = object.Parent
			while at and at ~= game do
				setOpen(at, true)
				at = at.Parent
			end
			rebuild()
			for index, row in rows do
				if row.Object == object then
					tree.Reveal(index)
					break
				end
			end
		end
		tree.Paint()
	end

	tree = DevWidgets.list(treeHolder, ROW, function(row)
		local arrow = DevWidgets.text(row, "›", 17, "MUTED", nil, UDim2.fromOffset(16, ROW))
		arrow.Name = "Arrow"
		arrow.TextXAlignment = Enum.TextXAlignment.Center
		arrow.TextTruncate = Enum.TextTruncate.None
		local mark = DevWidgets.text(row, "", 10, nil, nil, UDim2.fromOffset(20, 16))
		mark.Name = "Mark"
		mark.Font = Style.Fonts.Label
		mark.TextXAlignment = Enum.TextXAlignment.Center
		mark.TextTruncate = Enum.TextTruncate.None
		mark.BackgroundTransparency = 0.82
		local name = DevWidgets.text(row, "", 14)
		name.Name = "Label"
		local count = DevWidgets.text(
			row,
			"",
			12,
			"MUTED",
			UDim2.new(1, -S.XS - 4, 0, 0),
			UDim2.fromOffset(150, ROW)
		)
		count.Name = "Count"
		count.AnchorPoint = Vector2.new(1, 0)
		count.TextXAlignment = Enum.TextXAlignment.Right
		row.MouseEnter:Connect(function()
			row:SetAttribute("Over", true)
			tree.Paint()
		end)
		row.MouseLeave:Connect(function()
			row:SetAttribute("Over", nil)
			tree.Paint()
		end)
		-- The arrow opens; the row selects; clicking what is selected, or a
		-- second click, opens it too.
		local toggle = Instance.new("TextButton")
		toggle.Name = "Toggle"
		toggle.BackgroundTransparency = 1
		toggle.Text = ""
		toggle.Size = UDim2.fromOffset(24, ROW)
		toggle.Parent = row
		local function flip(entry: Row)
			if entry.Kids and query.Empty then
				setOpen(entry.Object, open[entry.Object] == nil)
				rebuild()
			end
		end
		toggle.Activated:Connect(function()
			local entry = rows[row:GetAttribute("Index") :: number]
			if entry then
				flip(entry)
			end
		end)
		row.Activated:Connect(function()
			local entry = rows[row:GetAttribute("Index") :: number]
			if not entry then
				return
			end
			if selected == entry.Object and query.Empty then
				flip(entry)
			else
				DevExplorer.select(entry.Object, true)
			end
		end)
	end, function(row, index)
		local entry = rows[index]
		if not entry then
			return
		end
		local object = entry.Object
		local inset = entry.Depth * INDENT
		local arrow = row:FindFirstChild("Arrow") :: TextLabel
		local mark = row:FindFirstChild("Mark") :: TextLabel
		local name = row:FindFirstChild("Label") :: TextLabel
		local count = row:FindFirstChild("Count") :: TextLabel
		local toggle = row:FindFirstChild("Toggle") :: TextButton
		local on = selected == object
		local isOpen = open[object] ~= nil and query.Empty
		arrow.Position = UDim2.fromOffset(inset, -1)
		arrow.Visible = entry.Kids and query.Empty
		arrow.Rotation = if isOpen then 90 else 0
		arrow.TextColor3 = if isOpen then Style.tone("fate") else UITheme.TextMuted
		toggle.Position = UDim2.fromOffset(inset - 4, 0)
		toggle.Visible = arrow.Visible
		local colour = colourOf(object)
		mark.Position = UDim2.fromOffset(inset + 18, 4)
		mark.Text = DevCore.classMark(object.ClassName)
		mark.TextColor3 = colour
		mark.BackgroundColor3 = colour
		name.Position = UDim2.fromOffset(inset + 44, 0)
		name.Text = object.Name
		name.TextColor3 = if on then Style.tone("fate") else UITheme.TextPrimary
		count.Text = entry.Where
			or (if entry.Kids then DevCore.number(#object:GetChildren()) else "")
		count.Size = UDim2.new(if entry.Where then 0.38 else 0.2, 0, 1, 0)
		name.Size = UDim2.new(if entry.Where then 0.62 else 0.8, -(inset + 52), 1, 0)
		row.BackgroundColor3 = Style.tone(if on then "fate" else "system")
		row.BackgroundTransparency = if on then 0.84 elseif row:GetAttribute("Over") then 0.92 else 1
	end)

	-- === searching ===
	local function find()
		if searching then
			task.cancel(searching)
			searching = nil
		end
		if query.Empty then
			rebuild()
			return
		end
		rows = {}
		tree.Count(0)
		tree.Frame.CanvasPosition = Vector2.zero
		searching = task.spawn(function()
			local waiting: { Instance } = {}
			for i = #SERVICES, 1, -1 do
				local ok, service = pcall(game.GetService, game, SERVICES[i])
				if ok and service then
					table.insert(waiting, service)
				end
			end
			local screen = page:FindFirstAncestorWhichIsA("ScreenGui")
			local since = os.clock()
			local looked = 0
			while #waiting > 0 and #rows < DEBUG.ExplorerResults do
				local object = table.remove(waiting) :: Instance
				looked += 1
				if object ~= screen then -- the panel is not what anyone is looking for
					local children = object:GetChildren()
					for i = #children, 1, -1 do
						table.insert(waiting, children[i])
					end
					local wanted = query.Class
					if
						DevCore.matches(object.Name, query.Name)
						and (not wanted or string.find(
							string.lower(object.ClassName),
							wanted,
							1,
							true
						) ~= nil)
						and (not query.Tag or CollectionService:HasTag(object, query.Tag))
					then
						local home = object.Parent
						table.insert(rows, {
							Object = object,
							Depth = 0,
							Kids = false,
							Where = if home and home ~= game then `in {home.Name}` else nil,
						})
					end
				end
				if os.clock() - since > DEBUG.ExplorerSearchSeconds then
					tree.Count(#rows)
					counted.Text = `{DevCore.number(#rows)} found, looking...`
					RunService.Heartbeat:Wait()
					since = os.clock()
				end
			end
			searching = nil
			tree.Count(#rows)
			counted.Text = if #rows >= DEBUG.ExplorerResults
				then `first {DevCore.number(#rows)} -- add a word to narrow it down`
				else `{DevCore.number(#rows)} found in {DevCore.number(looked)} objects`
		end)
	end
	searchBox:GetPropertyChangedSignal("Text"):Connect(function()
		query = DevCore.search(searchBox.Text)
		find()
	end)

	local function shortcut(text: string, get: () -> Instance?)
		DevWidgets.fitted(DevWidgets.chip(shortcuts, text, nil, function()
			local object = get()
			if object then
				DevExplorer.select(object)
				setOpen(object, true)
				rebuild()
			end
		end))
	end
	local function pick()
		host.Close()
		host.Say("click something in the world -- right mouse to cancel", true)
		DevTools.pick(function(found)
			host.Open()
			if found then
				DevExplorer.select(found)
				host.Say(`picked {found.Name}`, true)
			end
		end)
	end
	DevExplorer.pick = pick
	DevWidgets.fitted(DevWidgets.chip(shortcuts, "Pick in world", "PRIMARY", pick))
	shortcut("Me", function()
		return player.Character
	end)
	shortcut("Screens", function()
		return player:FindFirstChildOfClass("PlayerGui")
	end)
	shortcut("Camera", function()
		return Workspace.CurrentCamera
	end)
	DevWidgets.fitted(DevWidgets.chip(shortcuts, "Close all", nil, function()
		for object in table.clone(open) do
			setOpen(object, false)
		end
		searchBox.Text = ""
		rebuild()
		tree.Frame.CanvasPosition = Vector2.zero
	end))

	-- Arrow keys walk the tree while the mouse is over it.
	UserInputService.InputBegan:Connect(function(input)
		if not page.Visible or UserInputService:GetFocusedTextBox() then
			return
		end
		local mouse = UserInputService:GetMouseLocation()
		local corner, size = treeHolder.AbsolutePosition, treeHolder.AbsoluteSize
		local gui = page:FindFirstAncestorWhichIsA("ScreenGui")
		local top = if gui then gui.AbsolutePosition.Y else 0
		local at = Vector2.new(mouse.X, mouse.Y + top)
		if at.X < corner.X or at.X > corner.X + size.X or at.Y < corner.Y then
			return
		end
		local index = 0
		for i, row in rows do
			if row.Object == selected then
				index = i
				break
			end
		end
		local entry = rows[index]
		local key = input.KeyCode
		if key == Enum.KeyCode.Down and rows[index + 1] then
			DevExplorer.select(rows[index + 1].Object, true)
			tree.Reveal(index + 1)
		elseif key == Enum.KeyCode.Up and rows[index - 1] then
			DevExplorer.select(rows[index - 1].Object, true)
			tree.Reveal(index - 1)
		elseif key == Enum.KeyCode.Right and entry and entry.Kids and query.Empty then
			setOpen(entry.Object, true)
			rebuild()
		elseif key == Enum.KeyCode.Left and entry and query.Empty then
			if open[entry.Object] then
				setOpen(entry.Object, false)
				rebuild()
			elseif entry.Depth > 0 and entry.Object.Parent then
				DevExplorer.select(entry.Object.Parent)
			end
		end
	end)

	-- === laying it out: side by side, or stacked on a narrow panel ===
	local function fit()
		local width = page.AbsoluteSize.X / math.max(UIKit.scaleOf(page), 0.01)
		local narrow = width < 520
		left.Size = if narrow then UDim2.new(1, 0, 0.55, -S.XS) else UDim2.new(0.52, -S.XS, 1, 0)
		right.Position = if narrow then UDim2.new(0, 0, 0.55, S.XS) else UDim2.new(0.52, S.XS, 0, 0)
		right.Size = if narrow then UDim2.new(1, 0, 0.45, -S.XS) else UDim2.new(0.48, -S.XS, 1, 0)
		local top = DevWidgets.FIELD
			+ S.XS * 2
			+ shortcuts.AbsoluteSize.Y / math.max(UIKit.scaleOf(page), 0.01)
		treeHolder.Position = UDim2.fromOffset(0, top)
		treeHolder.Size = UDim2.new(1, 0, 1, -top - 18)
		fitRight()
	end
	page:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	shortcuts:GetPropertyChangedSignal("AbsoluteSize"):Connect(fit)
	searchFrame.LayoutOrder = 0
	fit()
	setOpen(Workspace, true)

	return {
		Frame = page,
		Shown = function()
			rebuild()
			if selected then
				drawGlow(selected)
			end
		end,
		Hidden = clearGlow,
		Refresh = function()
			if stale then
				rebuild()
			else
				tree.Paint()
			end
			if selected then
				title.Text = selected.Name
				detail.Paint()
			end
		end,
	}
end

-- Filled in by build(): the panel and the page's own parts call these.
DevExplorer.select = function(_object: Instance, _keepSearch: boolean?) end
DevExplorer.refreshLines = function() end
DevExplorer.pick = function() end

return DevExplorer
