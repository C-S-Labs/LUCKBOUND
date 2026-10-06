--!strict
-- Input names from config -> the Enum items to bind. A name resolves against
-- Enum.UserInputType first ("MouseButton1"), then Enum.KeyCode ("Z",
-- "ButtonR1"); one that matches neither is skipped, so a typo in config
-- loses one binding instead of throwing. Client-side only (it reads Enum).

local InputNames = {}

function InputNames.resolve(names: { string }): { any }
	local out: { any } = {}
	for _, name in names do
		local okType, userInput = pcall(function()
			return (Enum.UserInputType :: any)[name]
		end)
		if okType and userInput then
			table.insert(out, userInput)
		else
			local okKey, key = pcall(function()
				return (Enum.KeyCode :: any)[name]
			end)
			if okKey and key then
				table.insert(out, key)
			end
		end
	end
	return out
end

return InputNames
