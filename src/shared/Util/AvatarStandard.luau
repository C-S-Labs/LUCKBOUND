--!strict
-- THE STANDARD BODY (owner 2026-10-13: keep R15, every player on the same proportions).
--
-- Every character is loaded on the default blocky R15 body at standard scales, so weapon grips, reach and clipping
-- (authored against that exact body, tools/r15_body.py) hold for everyone. What makes the avatar theirs is kept:
-- their head (headless included), accessories (hats, hair, faces), 2D and layered clothing, the face and skin colours. Armour, capes, helmets and
-- rings will ride the same R15 attachments later.
--
-- Server only (Players:LoadCharacterWithHumanoidDescription). standardize is pure on the description it is given.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Root = ReplicatedStorage:WaitForChild("Luckbound")
local GameConfig = require(Root.Core.GameConfig)

local AvatarStandard = {}

-- The head is never replaced (owner 2026-10-13: their own head, headless included, stays theirs).
local BODY_PARTS = { "Torso", "LeftArm", "RightArm", "LeftLeg", "RightLeg" }

--- The description with the standard body: body-part meshes cleared (the default blocky R15 parts) and every scale
--- set from GameConfig.Avatar.Scales. Everything else on it is left alone.
function AvatarStandard.standardize(description: HumanoidDescription): HumanoidDescription
	local cfg = GameConfig.Avatar
	if cfg.ResetBodyParts then
		for _, name in BODY_PARTS do
			(description :: any)[name] = 0
		end
	end
	for property, value in cfg.Scales do
		(description :: any)[property] = value
	end
	return description
end

--- Spawns the player on the standard body. Falls back to a plain LoadCharacter when the avatar cannot be fetched
--- (a Studio test player has no real user id; the web call can fail).
function AvatarStandard.load(player: Player): ()
	if not GameConfig.Avatar.Standardize then
		player:LoadCharacter()
		return
	end
	local ok, description = pcall(function()
		return Players:GetHumanoidDescriptionFromUserId(math.max(player.UserId, 1))
	end)
	if ok and description then
		player:LoadCharacterWithHumanoidDescription(AvatarStandard.standardize(description))
	else
		player:LoadCharacter()
	end
end

return AvatarStandard
