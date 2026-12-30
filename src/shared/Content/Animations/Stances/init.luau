--!strict
-- Stance registry, keyed by StanceSet Id (docs/COMBAT_FOUNDATION.md section 7).
-- Each module returns a list of stances; a weapon names one by StanceId.

local registry: { [string]: any } = {}

for _, module in script:GetChildren() do
	if module:IsA("ModuleScript") then
		for _, stance in require(module) :: any do
			assert(registry[stance.Id] == nil, `duplicate stance: {stance.Id}`)
			registry[stance.Id] = stance
		end
	end
end

return registry
