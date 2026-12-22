--!strict
-- Weapon definition registry, keyed by WeaponDefinition Id (build spec §7.9,
-- docs/COMBAT_FOUNDATION.md). Each module returns a list of definitions.
-- Adding a weapon is a content edit in this folder: no System changes.

local registry: { [string]: any } = {}

for _, module in script:GetChildren() do
	if module:IsA("ModuleScript") then
		for _, weapon in require(module) :: any do
			assert(registry[weapon.Id] == nil, `duplicate weapon: {weapon.Id}`)
			registry[weapon.Id] = weapon
		end
	end
end

return registry
