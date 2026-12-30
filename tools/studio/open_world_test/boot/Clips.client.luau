--!strict
-- TEST PLACE ONLY. Runs from ReplicatedFirst, before any character arrives.
-- The player clips are not uploaded, so each computer registers them for
-- itself (CharacterAnimator does it again later and gets the same ids: they
-- must be the same instances, a copy gets other ids). When
-- another player's animation came in before that, Roblox took the clip for
-- missing and never looked again: a player who joined second saw nobody
-- move, themselves included (2026-12-30). Goes once the clips are uploaded.

local KeyframeSequenceProvider = game:GetService("KeyframeSequenceProvider")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local clips = script:WaitForChild("LuckboundAnimations")
if RunService:IsStudio() then
	local done, failed = 0, 0
	for _, clip in clips:GetDescendants() do
		if clip:IsA("KeyframeSequence") then
			local ok = pcall(function()
				return KeyframeSequenceProvider:RegisterKeyframeSequence(clip)
			end)
			done += if ok then 1 else 0
			failed += if ok then 0 else 1
		end
	end
	print(`[OpenWorldTest] {done} clips ready, {failed} refused`)
end
clips.Parent = ReplicatedStorage -- where the game looks for them
