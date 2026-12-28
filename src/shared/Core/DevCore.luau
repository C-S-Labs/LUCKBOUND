--!strict
-- The pure half of the developer tools: parsing a command line, checking the
-- registry (Content/DevCommands), and autocompleting names AND argument
-- values. No Instances, so the headless suite tests all of it.
--
-- Argument values that depend on content or on the live map (world ids, the
-- chunks of the map you are on) come in as `sources`: a map of source name to
-- a list, or to a function returning one, so a live list is read at the moment
-- you type rather than when the panel was built.

local DevCore = {}

-- Every Source a registry argument may name. The client supplies each one
-- (Controllers/DebugCommands.sources); the registry test fails on any other.
DevCore.SOURCES = {
	WORLDS = true, -- rollable world ids
	EVENTS = true, -- Content/Events ids
	ATMOSPHERES = true, -- BASE, RANDOM and every scenario atmosphere id
	BOSSES = true, -- Content/BossPreviews ids
	KEYS = true, -- vault key ids
	LEDGERS = true, -- unique ledger ids
	DESTINATIONS = true, -- hub anchor aliases and tagged places, for /tp
	PLAYERS = true, -- everyone else on this server (live)
	CHUNKS = true, -- the current map's chunks (live)
	COLOSSALS = true, -- the sky's colossal species (Content/Hub/SkyCreatures, class COLOSSAL)
}

DevCore.SIDES = { CLIENT = true, SERVER = true }
DevCore.TYPES = { choice = true, number = true, text = true }

export type Suggestion = {
	Text: string?, -- the whole line to put in the bar, or nil for a hint only
	Label: string,
	Hint: string,
}

--- "/Roll  sky_citadel test" -> "roll", { "sky_citadel", "test" }.
function DevCore.parse(line: string): (string?, { string })
	local words = {}
	for word in string.gmatch(line, "%S+") do
		table.insert(words, word)
	end
	if #words == 0 then
		return nil, {}
	end
	local name = string.lower((string.gsub(table.remove(words, 1) :: string, "^/", "")))
	if name == "" then
		return nil, words
	end
	return name, words
end

function DevCore.index(registry: any): { [string]: any }
	local byName = {}
	for _, c in registry.Commands do
		byName[c.Name] = c
	end
	return byName
end

--- "/showboss <boss> [height]"
function DevCore.usage(command: any): string
	local parts = { "/" .. command.Name }
	for _, a in command.Args or {} do
		table.insert(parts, if a.Optional then `[{a.Name}]` else `<{a.Name}>`)
	end
	return table.concat(parts, " ")
end

--- The values an argument can take, if it is a choice (or its Suggest list).
function DevCore.options(arg: any, sources: { [string]: any }?): { string }
	if arg.Options then
		return arg.Options
	end
	if arg.Source and sources then
		local src = sources[arg.Source]
		if type(src) == "function" then
			local ok, list = pcall(src)
			return if ok and type(list) == "table" then list else {}
		end
		if type(src) == "table" then
			return src
		end
	end
	return arg.Suggest or {}
end

--- Checks a typed argument list against a command: missing required
--- arguments, and choices that are not one of the options (case-insensitive).
--- Returns nil when fine, else a message with the usage.
function DevCore.check(command: any, args: { string }, _sources: { [string]: any }?): string?
	for i, a in command.Args or {} do
		local v = args[i]
		if v == nil then
			if not a.Optional then
				return `missing <{a.Name}> -- {DevCore.usage(command)}`
			end
		elseif a.Type == "number" then
			if tonumber(v) == nil then
				return `<{a.Name}> must be a number -- {DevCore.usage(command)}`
			end
		elseif a.Type == "choice" and a.Options then
			local found = false
			for _, o in a.Options do
				if string.lower(o) == string.lower(v) then
					found = true
				end
			end
			if not found then
				return `<{a.Name}> must be one of {table.concat(a.Options, ", ")}`
			end
		end
	end
	return nil
end

local function startsWith(s: string, prefix: string): boolean
	return string.sub(string.lower(s), 1, #prefix) == string.lower(prefix)
end

--- Whether every word of `query` appears somewhere in `text`, in any order and
--- any case. An empty query matches everything.
function DevCore.matches(text: string, query: string): boolean
	local hay = string.lower(text)
	for word in string.gmatch(string.lower(query), "%S+") do
		if not string.find(hay, word, 1, true) then
			return false
		end
	end
	return true
end

--- An explorer search: "class:part tag:glow big tree" -> what to look for.
--- "is:" is the same as "class:". Everything else must appear in the name.
export type Search = { Name: string, Class: string?, Tag: string?, Empty: boolean }
function DevCore.search(query: string): Search
	local words, class, tag = {}, nil, nil
	for word in string.gmatch(query, "%S+") do
		local key, value = string.match(word, "^(%a+):(.*)$")
		key = if key then string.lower(key) else nil
		if key == "class" or key == "is" then
			class = if value ~= "" then string.lower(value :: string) else class
		elseif key == "tag" then
			tag = if value ~= "" then value else tag
		else
			table.insert(words, word)
		end
	end
	local name = table.concat(words, " ")
	return { Name = name, Class = class, Tag = tag, Empty = name == "" and not class and not tag }
end

--- "Part2" before "Part10": digits compare as numbers, letters without case.
function DevCore.naturalLess(a: string, b: string): boolean
	local x, y = string.lower(a), string.lower(b)
	local i, j = 1, 1
	while i <= #x and j <= #y do
		local dx, dy = string.match(x, "^%d+", i), string.match(y, "^%d+", j)
		if dx and dy then
			local nx, ny = tonumber(dx) :: number, tonumber(dy) :: number
			if nx ~= ny then
				return nx < ny
			end
			i += #dx
			j += #dy
		else
			local cx, cy = string.byte(x, i), string.byte(y, j)
			if cx ~= cy then
				return cx < cy
			end
			i += 1
			j += 1
		end
	end
	if #x - i ~= #y - j then
		return #x - i < #y - j
	end
	return a < b
end

--- The two letters that stand for a class: MeshPart -> "MP", Folder -> "Fo".
function DevCore.classMark(class: string): string
	local capitals = string.gsub(class, "[^A-Z]", "")
	return if #capitals >= 2 then string.sub(capitals, 1, 2) else string.sub(class, 1, 2)
end

--- The rows of a long list that are on screen, first and last (1-based).
function DevCore.visible(
	scroll: number,
	height: number,
	row: number,
	count: number
): (number, number)
	local first = math.clamp(math.floor(scroll / row) + 1, 1, math.max(count, 1))
	local last = math.clamp(math.ceil((scroll + height) / row) + 1, 0, count)
	return first, last
end

--- Where along a slider (0-1) a value sits, and back. Curve above 1 gives low
--- values more of the track: a flying speed of 10-1200 needs that.
function DevCore.toTrack(value: number, slider: any): number
	local t = (value - slider.Min) / math.max(slider.Max - slider.Min, 1e-6)
	return math.clamp(t, 0, 1) ^ (1 / (slider.Curve or 1))
end
function DevCore.fromTrack(track: number, slider: any): number
	local value = slider.Min
		+ (slider.Max - slider.Min) * math.clamp(track, 0, 1) ^ (slider.Curve or 1)
	local step = slider.Step
	if step then
		value = math.floor(value / step + 0.5) * step
	end
	return math.clamp(value, slider.Min, slider.Max)
end

--- A number as a person would write it: 12, 3.5, 0.02, 1,204,233.
function DevCore.number(value: number): string
	if value ~= value or math.abs(value) == math.huge then
		return tostring(value)
	end
	local size = math.abs(value)
	if size >= 1000 then
		local text = string.format("%.0f", size)
		text = string.gsub(string.reverse(text), "(%d%d%d)", "%1,")
		text = string.gsub(string.reverse(text), "^,", "")
		return (if value < 0 then "-" else "") .. text
	end
	local text =
		string.format(if size >= 100 then "%.1f" elseif size >= 1 then "%.2f" else "%.3f", value)
	text = string.gsub(string.gsub(text, "0+$", ""), "%.$", "")
	return if text == "-0" or text == "" then "0" else text
end

--- The numbers in "12, -4.5 30", or nil unless there are exactly `count`.
function DevCore.numbers(text: string, count: number): { number }?
	local out = {}
	for piece in string.gmatch(text, "[^%s,;]+") do
		local n = tonumber(piece)
		if not n or n ~= n or math.abs(n) == math.huge then
			return nil
		end
		table.insert(out, n)
	end
	return if #out == count then out else nil
end

--- Autocomplete for a command line. While the name is being typed: the
--- commands that start with it (then any that contain it). After the name: the
--- values of the argument being typed, each as the whole line to put back in
--- the bar. A number/text argument with nothing to offer gives one hint.
function DevCore.complete(
	line: string,
	registry: any,
	sources: { [string]: any }?,
	limit: number?
): { Suggestion }
	local max = limit or 12
	local out: { Suggestion } = {}
	local body = string.gsub(line, "^%s*/?", "")
	local trailing = string.match(line, "%s$") ~= nil
	local words = {}
	for word in string.gmatch(body, "%S+") do
		table.insert(words, word)
	end

	-- the command name, or a few words that start with no command's name
	local command = DevCore.index(registry)[string.lower(words[1] or "")]
	if #words == 0 or (#words == 1 and not trailing) or not command then
		local typed = string.lower(table.concat(words, " "))
		local first, rest = {}, {}
		for _, c in registry.Commands do
			if startsWith(c.Name, typed) then
				table.insert(first, c)
			elseif typed ~= "" and string.find(c.Name, typed, 1, true) then
				table.insert(rest, c)
			end
		end
		-- Nothing by name: look in what the commands say they do, so "invisible"
		-- or "camera" still leads somewhere.
		if #first == 0 and #rest == 0 then
			for _, c in registry.Commands do
				if DevCore.matches(`{c.Label or ""} {c.Summary}`, typed) then
					table.insert(rest, c)
				end
			end
		end
		for _, list in { first, rest } do
			for _, c in list do
				if #out >= max then
					return out
				end
				local spaced = if c.Args and #c.Args > 0 then " " else ""
				table.insert(
					out,
					{ Text = "/" .. c.Name .. spaced, Label = DevCore.usage(c), Hint = c.Summary }
				)
			end
		end
		return out
	end

	-- an argument
	local done = if trailing then #words - 1 else #words - 2 -- arguments already finished
	local arg = (command.Args or {})[done + 1]
	if not arg then
		return out
	end
	local typed = if trailing then "" else words[#words]
	local head = { "/" .. command.Name }
	for i = 2, done + 1 do
		table.insert(head, words[i])
	end
	local prefix = table.concat(head, " ") .. " "
	for _, value in DevCore.options(arg, sources) do
		if #out >= max then
			break
		end
		if startsWith(value, typed) then
			local more = (command.Args or {})[done + 2] ~= nil
			table.insert(out, {
				Text = prefix .. value .. (if more then " " else ""),
				Label = value,
				Hint = arg.Name,
			})
		end
	end
	if #out == 0 and arg.Type ~= "choice" then
		local range = if arg.Min and arg.Max then ` ({arg.Min}-{arg.Max})` else ""
		table.insert(out, {
			Text = nil,
			Label = `<{arg.Name}>{range}`,
			Hint = (if arg.Optional then "optional " else "") .. arg.Type,
		})
	end
	return out
end

--- Everything wrong with a registry, as messages (empty when it is sound).
function DevCore.validate(registry: any): { string }
	local errors = {}
	local cats = {}
	for _, c in registry.Categories or {} do
		if type(c.Id) ~= "string" or type(c.Label) ~= "string" then
			table.insert(errors, "a category needs a string Id and Label")
		elseif cats[c.Id] then
			table.insert(errors, `duplicate category {c.Id}`)
		else
			cats[c.Id] = true
		end
	end
	local groups = {}
	for _, g in registry.QuickGroups or {} do
		groups[g.Id] = true
	end
	local seen = {}
	local keys = {}
	for i, c in registry.Commands or {} do
		local at = `command #{i} ({tostring(c.Name)})`
		if type(c.Name) ~= "string" or not string.match(c.Name, "^[a-z][a-z0-9]*$") then
			table.insert(errors, `{at}: Name must be lower-case letters/digits`)
		elseif seen[c.Name] then
			table.insert(errors, `{at}: duplicate name`)
		else
			seen[c.Name] = true
		end
		if not cats[c.Category] then
			table.insert(errors, `{at}: unknown category {tostring(c.Category)}`)
		end
		if not DevCore.SIDES[c.Side] then
			table.insert(errors, `{at}: Side must be CLIENT or SERVER`)
		end
		if type(c.Summary) ~= "string" or c.Summary == "" then
			table.insert(errors, `{at}: needs a Summary`)
		end
		local optional = false
		for j, a in c.Args or {} do
			local aat = `{at} arg {j}`
			if type(a.Name) ~= "string" then
				table.insert(errors, `{aat}: needs a Name`)
			end
			if not DevCore.TYPES[a.Type] then
				table.insert(errors, `{aat}: Type must be choice, number or text`)
			end
			if
				a.Type == "choice"
				and not a.Options
				and not (a.Source and DevCore.SOURCES[a.Source])
			then
				table.insert(errors, `{aat}: a choice needs Options or a known Source`)
			end
			if a.Optional then
				optional = true
			elseif optional then
				table.insert(errors, `{aat}: a required argument after an optional one`)
			end
		end
		if c.Quick then
			if not groups[c.Quick] then
				table.insert(errors, `{at}: unknown Quick group {tostring(c.Quick)}`)
			end
			if type(c.Label) ~= "string" then
				table.insert(errors, `{at}: a Quick entry needs a Label`)
			end
			if c.Args and c.Args[1] and not c.Args[1].Optional and not c.Slider then
				table.insert(errors, `{at}: a Quick button cannot need an argument`)
			end
		end
		local s = c.Slider
		if s and not (type(s.Value) == "string" and s.Min < s.Max) then
			table.insert(errors, `{at}: a Slider needs a Value and Min below Max`)
		end
		if c.Key then
			if keys[c.Key] then
				table.insert(errors, `{at}: {c.Key} is already the key of /{keys[c.Key]}`)
			end
			keys[c.Key] = c.Name
		end
		for _, pr in c.Presets or {} do
			if type(pr.Label) ~= "string" or type(pr.Args) ~= "table" then
				table.insert(errors, `{at}: a preset needs a Label and Args`)
			end
		end
	end
	return errors
end

return DevCore
