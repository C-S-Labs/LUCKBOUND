#!/usr/bin/env python3
"""Bundles the real src/ modules + tests/cases.luau into one runnable Luau file.

Tests run against the actual source files, not copies. Roblox-only globals are
shimmed; Roblox-only modules (SaveSystem, FateSystem, EventSystem, the Worlds
registry's script:GetChildren loop) are excluded -- their pure logic lives in
Core/*Core.luau and ProfileSchema, which ARE tested here.
"""
import re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

PURE_MODULES = [
    ("Freeze",           "src/shared/Core/Freeze.luau"),
    ("Types",            "src/shared/Core/Types.luau"),
    ("Constants",        "src/shared/Core/Constants.luau"),
    ("GameConfig",       "src/shared/Core/GameConfig.luau"),
    ("Result",           "src/shared/Core/Result.luau"),
    ("WeightedRandom",   "src/shared/Util/WeightedRandom.luau"),
    ("FateCore",         "src/shared/Core/FateCore.luau"),
    ("ProgressionCore",  "src/shared/Core/ProgressionCore.luau"),
    ("ProfileSchema",    "src/shared/Core/ProfileSchema.luau"),
    ("EventCore",        "src/shared/Core/EventCore.luau"),
    ("AssetManifest",    "src/shared/Content/AssetManifest.luau"),
    ("ChunkCore",        "src/shared/Util/ChunkCore.luau"),
    ("ChunkKitCore",     "src/shared/Util/ChunkKitCore.luau"),
    ("ChunkRuntimeCore", "src/shared/Core/ChunkRuntimeCore.luau"),
    ("ChunkAssetCore", "src/shared/Util/ChunkAssetCore.luau"),
    ("Scenarios",        "src/shared/Content/Scenarios/init.luau"),
    ("ScenarioCore",     "src/shared/Util/ScenarioCore.luau"),
    ("ExpeditionCore",   "src/shared/Core/ExpeditionCore.luau"),
    ("RiftCore",         "src/shared/Core/RiftCore.luau"),
    ("EntranceCore",     "src/shared/Core/EntranceCore.luau"),
    ("PartyCore",        "src/shared/Core/PartyCore.luau"),
    ("AmbienceCore",     "src/shared/Core/AmbienceCore.luau"),
    ("PropCore",         "src/shared/Core/PropCore.luau"),
    ("SkyLayout",        "src/shared/Core/SkyLayout.luau"),
    ("FlightCore",       "src/shared/Core/FlightCore.luau"),
    ("CreatureMotionCore", "src/shared/Core/CreatureMotionCore.luau"),
    ("SkyCreatures",     "src/shared/Content/Hub/SkyCreatures.luau"),
    ("FixtureCore",      "src/shared/Core/FixtureCore.luau"),
    ("LootCore",         "src/shared/Core/LootCore.luau"),
    ("KeyCore",          "src/shared/Core/KeyCore.luau"),
    ("AnimationCore",    "src/shared/Core/AnimationCore.luau"),
    ("CombatCore",       "src/shared/Core/CombatCore.luau"),
    ("HitDeliveryCore",  "src/shared/Core/HitDeliveryCore.luau"),
    ("DamageCore",       "src/shared/Core/DamageCore.luau"),
    ("EquipmentCore",    "src/shared/Core/EquipmentCore.luau"),
    ("PlayerAnimations", "src/shared/Content/Animations/Player.luau"),
    ("Schema",           "src/shared/Util/Schema.luau"),
    ("UITheme",          "src/shared/Core/UITheme.luau"),
    ("Crossroads",       "src/shared/Content/Hub/Crossroads.luau"),
    ("SettingsCore",     "src/shared/Core/SettingsCore.luau"),
    ("HubMenuCore",      "src/shared/Core/HubMenuCore.luau"),
    ("CodeCore",         "src/shared/Core/CodeCore.luau"),
    ("LocomotionCore",   "src/shared/Core/LocomotionCore.luau"),
    ("LockOnCore",   "src/shared/Core/LockOnCore.luau"),
    ("CameraCore",   "src/shared/Core/CameraCore.luau"),
    ("LensCore",     "src/shared/Core/LensCore.luau"),
    ("FeelCore",     "src/shared/Core/FeelCore.luau"),
    ("Menu",             "src/shared/Content/Hub/Menu.luau"),
    ("Cinematics",       "src/shared/Content/Hub/Cinematics.luau"),
    ("Codes",            "src/shared/Content/Codes.luau"),
    ("ThemeCore",        "src/shared/Core/ThemeCore.luau"),
    ("Palettes",         "src/shared/Content/Hub/Palettes.luau"),
    ("LedgerCore",       "src/shared/Core/LedgerCore.luau"),
    ("DevCore",          "src/shared/Core/DevCore.luau"),
    ("DevCommands",      "src/shared/Content/DevCommands.luau"),
]

# Folders already bundled verbatim through PURE_MODULES must not also be
# rebuilt as registries -- Scenarios is a single init.luau with a literal list.
PURE_MODULE_NAMES = {name for name, _ in PURE_MODULES}

REQUIRE_RE = re.compile(r'require\(\s*script[\w.]*?\.(\w+)\s*\)')

def transform(src: str) -> str:
    # require(script.Parent.Parent.Core.Constants) -> __require("Constants")
    return REQUIRE_RE.sub(lambda m: f'__require("{m.group(1)}")', src)

SHIM = '''
-- === Roblox global shims ===========================================
-- A Color3 that BEHAVES like one. It carries R/G/B as 0..1 floats (which is
-- what the real datatype exposes and what every contrast and tint calculation
-- reads), answers :Lerp, and compares by value. The earlier shim carried only
-- the raw arguments, so any code doing colour MATHS could not be tested at all
-- -- the same trap the Vector3 shim fell into.
local Color3 = {}
local __c3meta = {}
__c3meta.__index = {
	Lerp = function(self, other, alpha)
		return Color3.new(
			self.R + (other.R - self.R) * alpha,
			self.G + (other.G - self.G) * alpha,
			self.B + (other.B - self.B) * alpha
		)
	end,
	ToHex = function(self)
		return string.format("%02X%02X%02X",
			math.round(self.R * 255), math.round(self.G * 255), math.round(self.B * 255))
	end,
}
__c3meta.__eq = function(a, b)
	-- Roblox compares Color3 by value, and float equality is exact there too.
	return a.R == b.R and a.G == b.G and a.B == b.B
end
__c3meta.__tostring = function(c)
	return string.format("%.3f, %.3f, %.3f", c.R, c.G, c.B)
end

local function makeColor(red, green, blue, hex)
	return setmetatable({
		__c3 = true,
		R = red, G = green, B = blue,
		-- 0..255 mirrors, kept because content and older tests read them.
		r = math.round(red * 255), g = math.round(green * 255), b = math.round(blue * 255),
		hex = hex or string.format("%02X%02X%02X",
			math.round(red * 255), math.round(green * 255), math.round(blue * 255)),
	}, __c3meta)
end

function Color3.new(red, green, blue)
	return makeColor(red or 0, green or 0, blue or 0)
end
function Color3.fromHex(hex)
	local clean = string.gsub(hex, "^#", "")
	local value = tonumber(clean, 16) or 0
	return makeColor(
		math.floor(value / 65536) / 255,
		(math.floor(value / 256) % 256) / 255,
		(value % 256) / 255,
		string.upper(clean)
	)
end
function Color3.fromRGB(red, green, blue)
	return makeColor((red or 0) / 255, (green or 0) / 255, (blue or 0) / 255)
end

-- typeof() must distinguish Roblox datatypes the way the real engine does.
-- Shimming these as plain tables is what let a type()-vs-typeof() bug reach
-- Studio: type() on a real Vector3 returns "vector", never "table".
local _luatype = type
local function typeof(v)
	if _luatype(v) == "table" then
		if rawget(v, "__v3") then return "Vector3" end
		if rawget(v, "__c3") then return "Color3" end
		if rawget(v, "__udim") then return "UDim" end
	end
	return _luatype(v)
end

local UDim = {}
function UDim.new(scale, offset) return { __udim = true, Scale = scale, Offset = offset } end

-- A Vector3 that ADDS like one. The first shim was a plain table, so
-- `anchor + landing` -- which is how the hub menu states where a traveller
-- lands -- would have raised in the harness while working in Studio, and the
-- test would have been deleted rather than the bug found. AGENTS.md: a shim
-- that does not behave like the real type is worse than no test.
local Vector3 = {}
local __v3meta = {}
__v3meta.__index = function(v, key)
	if key == "Magnitude" then
		return math.sqrt(rawget(v, "X") ^ 2 + rawget(v, "Y") ^ 2 + rawget(v, "Z") ^ 2)
	end
	return nil
end
__v3meta.__add = function(a, b) return Vector3.new(a.X + b.X, a.Y + b.Y, a.Z + b.Z) end
__v3meta.__sub = function(a, b) return Vector3.new(a.X - b.X, a.Y - b.Y, a.Z - b.Z) end
__v3meta.__mul = function(a, b)
	if type(b) == "number" then return Vector3.new(a.X * b, a.Y * b, a.Z * b) end
	return Vector3.new(a.X * b.X, a.Y * b.Y, a.Z * b.Z)
end
-- Roblox Vector3 compares BY VALUE. Two separately constructed anchors at the
-- same point are equal there, so they must be equal here.
__v3meta.__eq = function(a, b) return a.X == b.X and a.Y == b.Y and a.Z == b.Z end
__v3meta.__tostring = function(v) return string.format("%g, %g, %g", v.X, v.Y, v.Z) end
function Vector3.new(x, y, z)
	return setmetatable({ __v3 = true, X = x or 0, Y = y or 0, Z = z or 0 }, __v3meta)
end
Vector3.zero = Vector3.new(0, 0, 0)
Vector3.one = Vector3.new(1, 1, 1)

-- Enum values only need to be distinct and comparable here.
-- Roblox EnumItems are SINGLETONS: Enum.Material.Neon == Enum.Material.Neon.
-- The first version of this shim built a fresh table on every access, so that
-- comparison was always false and any test asserting a material silently could
-- not pass. Same class of bug as the Vector3-as-table shim recorded in
-- AGENTS.md -- an unfaithful shim is worse than no test. Each item is now
-- cached, so identity behaves the way the real engine does.
local Enum = setmetatable({}, { __index = function(t, category)
	local items = {}
	local c = setmetatable({}, { __index = function(_, name)
		if items[name] == nil then
			items[name] = { __enum = true, Category = category, Name = name }
		end
		return items[name]
	end })
	rawset(t, category, c)
	return c
end })

local __modules = {}
local __cache = {}
function __require(name)
	if __cache[name] ~= nil then return __cache[name] end
	local factory = __modules[name]
	if not factory then error("test harness: no module registered named " .. name, 2) end
	local value = factory()
	__cache[name] = value
	return value
end

local function __define(name, factory) __modules[name] = factory end
'''

def main():
    out = [SHIM]

    for name, rel in PURE_MODULES:
        src = transform((ROOT / rel).read_text(encoding="utf-8"))
        out.append(f'\n-- === {rel} ===\n__define("{name}", function()\n{src}\nend)\n')

    # CONTENT REGISTRIES, discovered rather than enumerated.
    #
    # The real Content/<Kind>/init.luau modules walk script:GetChildren(),
    # which has no headless equivalent, so the harness has to rebuild them.
    # It used to do that with one bespoke block per kind -- Worlds, Chunks,
    # Events -- which meant a new content kind needed an edit here for reasons
    # that had nothing to do with the content. Now every folder under
    # Content/ that has an init.luau is rebuilt by the same rule, so adding a
    # kind needs no change to this file at all.
    #
    # The one rule that has to match the real init.luau: a module returns
    # either a single Id-bearing table (Worlds, Events) or a LIST of them
    # (Chunks, one file per kit). Detected at runtime rather than configured.
    registries = 0
    # Registries one level down (Content/Animations/Stances) are listed here:
    # Content/Animations itself is not a registry folder.
    nested = [ROOT / "src/shared/Content/Animations/Stances"]
    for folder in sorted((ROOT / "src/shared/Content").iterdir()) + nested:
        if not folder.is_dir() or not (folder / "init.luau").exists():
            continue
        name = folder.name
        if name in PURE_MODULE_NAMES:
            continue  # already bundled verbatim, e.g. Scenarios
        entries = []
        for f in sorted(folder.glob("*.luau")):
            if f.name == "init.luau":
                continue
            entries.append(
                '\tdo\n\t\tlocal m = (function()\n%s\n\t\tend)()\n'
                '\t\tlocal items = if m.Id ~= nil then { m } else m\n'
                '\t\tfor _, item in items do\n'
                '\t\t\tassert(registry[item.Id] == nil, "duplicate %s Id: " .. item.Id)\n'
                '\t\t\tregistry[item.Id] = item\n'
                '\t\tend\n\tend' % (transform(f.read_text(encoding="utf-8")), name)
            )
        out.append(
            '\n-- === %s registry (rebuilt for headless) ===\n'
            '__define("%s", function()\n\tlocal registry = {}\n%s\n\treturn registry\nend)\n'
            % (name, name, "\n".join(entries))
        )
        registries += 1

    out.append("\n-- === test cases ===\n")
    out.append((ROOT / "tests/cases.luau").read_text(encoding="utf-8"))

    target = ROOT / "tests/generated_suite.luau"
    target.write_text("".join(out), encoding="utf-8")
    print(f"wrote {target.relative_to(ROOT)} ({len(''.join(out))} bytes, {len(PURE_MODULES)} modules, {registries} content registries)")

if __name__ == "__main__":
    sys.exit(main())
