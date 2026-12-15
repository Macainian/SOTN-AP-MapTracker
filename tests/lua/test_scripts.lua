-- Tests for scripts/logic.lua and scripts/autotracking/*.lua.
-- Run from the repo root:  lua tests/lua/test_scripts.lua

package.path = "tests/lua/?.lua;" .. package.path
local t = require("poptracker_stub")

-- Silence the scripts' start-up prints.
local real_print = print
print = function() end
dofile("scripts/init.lua")
print = real_print

local function own(...)
    for _, code in ipairs({ ... }) do
        t.owned[code] = 1
    end
end

-- Logic ----------------------------------------------------------------------

t.test("nothing owned: no movement abilities", function()
    t.eq(canFly(), false, "canFly")
    t.eq(canHighJump(), false, "canHighJump")
    t.eq(canJump(), false, "canJump")
    t.eq(canDash(), false, "canDash")
    t.eq(canTransform(), false, "canTransform")
    t.eq(canAccessInvertedCastle(), false, "canAccessInvertedCastle")
end)

t.test("Soul of Bat gives flight", function()
    own("soulofbat")
    t.eq(canFly(), true, "canFly")
    t.eq(canHighJump(), true, "canHighJump")
    t.eq(canJump(), true, "canJump")
    t.eq(canTransform(), true, "canTransform")
end)

t.test("Form of Mist needs Power of Mist to fly", function()
    own("formofmist")
    t.eq(canFly(), false, "mist alone")
    t.eq(canTransform(), true, "canTransform")
    own("powerofmist")
    t.eq(canFly(), true, "mist + power")
end)

t.test("Gravity Boots need Leap Stone to fly", function()
    own("gravityboots")
    t.eq(canFly(), false, "boots alone")
    t.eq(canHighJump(), true, "boots high jump")
    own("leapstone")
    t.eq(canFly(), true, "boots + leap stone")
end)

t.test("Leap Stone alone jumps but does not high jump", function()
    own("leapstone")
    t.eq(canJump(), true, "canJump")
    t.eq(canHighJump(), false, "canHighJump")
end)

t.test("wolf dash needs Soul and Power of Wolf", function()
    own("soulofwolf")
    t.eq(canDash(), false, "soul only")
    own("powerofwolf")
    t.eq(canDash(), true, "soul + power")
end)

t.test("inverted castle needs flight and Holy Glasses", function()
    own("holyglasses")
    t.eq(canAccessInvertedCastle(), false, "glasses only")
    own("soulofbat")
    t.eq(canAccessInvertedCastle(), true, "glasses + bat")
end)

t.test("Dracula needs all five Vlad relics and enough bosses", function()
    t.owned.pieceofvlad = 4
    t.owned.bosses_killed = 10
    t.owned.bosses_need = 10
    t.eq(canFightDracula(), false, "four relics")
    t.owned.pieceofvlad = 5
    t.eq(canFightDracula(), true, "five relics, enough bosses")
    t.owned.bosses_killed = 9
    t.eq(canFightDracula(), false, "too few bosses")
end)

t.test("boss watch updates the bosses killed counter", function()
    local watch = t.watches["Boss killed"]
    t.eq(watch ~= nil, true, "watch registered")
    t.eq(watch.code, "boss", "watched code")
    t.owned.boss = 3
    watch.callback("boss")
    t.eq(t.objects.bosses_killed.AcquiredCount, 3, "bosses_killed")
end)

-- Auto-tracking --------------------------------------------------------------

t.test("handlers are registered", function()
    t.eq(t.handlers.clear["clear handler"], onClear, "clear")
    t.eq(t.handlers.item["item handler"], onItem, "item")
    t.eq(t.handlers.location["location handler"], onLocation, "location")
end)

t.test("relic item IDs map to the right codes", function()
    t.eq(ITEM_MAPPING[300][1], "soulofbat", "300")
    t.eq(ITEM_MAPPING[322][1], "swordcard", "322")
    t.eq(ITEM_MAPPING[323][1], "", "323 (unused Japan-only card)")
    t.eq(ITEM_MAPPING[325][1], "heartofvlad", "325, first Vlad relic after the gap")
    t.eq(ITEM_MAPPING[329][1], "eyeofvlad", "329")
    t.eq(ITEM_MAPPING[203][1], "holyglasses", "203")
end)

t.test("onItem turns on a toggle and ignores replayed indexes", function()
    onClear({})
    onItem(0, 300, "Soul of Bat", 1)
    t.eq(t.objects.soulofbat.Active, true, "soulofbat active")
    t.objects.soulofbat.Active = false
    onItem(0, 300, "Soul of Bat", 1)
    t.eq(t.objects.soulofbat.Active, false, "same index ignored")
    onItem(1, 241, "Gold Ring", 1)
    t.eq(t.objects.goldring.Active, true, "goldring active")
end)

t.test("onItem ignores unknown item IDs", function()
    onClear({})
    onItem(0, 999999, "Mystery", 1)
end)

t.test("onClear resets items and applies slot data settings", function()
    t.objects.soulofbat = { Active = true }
    onClear({ open_no4 = 1, open_are = 0, item_pool = 2, boss_locations = 1, enemysanity = 0 })
    t.eq(t.objects.soulofbat.Active, false, "item reset")
    t.eq(t.objects.open_no4.CurrentStage, 1, "open_no4")
    t.eq(t.objects.open_are.CurrentStage, 0, "open_are")
    t.eq(t.objects.item_pool.CurrentStage, 2, "item_pool")
    t.eq(t.objects.boss_locations.CurrentStage, 1, "boss_locations")
    t.eq(t.objects.enemysanity.CurrentStage, 0, "enemysanity")
end)

t.test("onLocation clears one check and never goes below zero", function()
    local code = LOCATIONS_MAPPING[32]
    onClear({})
    local loc = t.objects[code]
    loc.ChestCount = 1
    loc.AvailableChestCount = 1
    onLocation(32, "Left Item")
    t.eq(loc.AvailableChestCount, 0, "after check")
    onLocation(32, "Left Item")
    t.eq(loc.AvailableChestCount, 0, "stays at zero")
end)

t.test("onClear restores location check counts", function()
    local code = LOCATIONS_MAPPING[32]
    local loc = Tracker:FindObjectForCode(code)
    loc.ChestCount = 2
    loc.AvailableChestCount = 0
    onClear({})
    t.eq(loc.AvailableChestCount, 2, "restored")
end)

-- Enemysanity ------------------------------------------------------------------

t.test("enemy checks need Faerie Scroll only when that option is on", function()
    t.eq(canCheckEnemies(), true, "option off")
    own("enemy_scroll")
    t.eq(canCheckEnemies(), false, "option on, no scroll")
    own("faeriescroll")
    t.eq(canCheckEnemies(), true, "option on, scroll")
end)

t.test("every enemy ID maps to at least one square", function()
    for id = 400, 540 do
        local codes = getLocationCodes(id)
        t.eq(#codes > 0, true, "codes for " .. id)
    end
end)

t.test("hitting an enemy clears it in every area it appears in", function()
    onClear({})
    local codes = getLocationCodes(401)  -- Bat
    t.eq(#codes > 1, true, "bat is in several areas")
    onLocation(401, "Enemysanity - Bat")
    for _, code in ipairs(codes) do
        t.eq(t.objects[code].AvailableChestCount, 0, code)
    end
    onClear({})
    for _, code in ipairs(codes) do
        t.eq(t.objects[code].AvailableChestCount, 1, code .. " after clear")
    end
end)

t.test("enemy_scroll is read from slot data", function()
    onClear({ enemysanity = 1, enemy_scroll = 1 })
    t.eq(t.objects.enemysanity.CurrentStage, 1, "enemysanity")
    t.eq(t.objects.enemy_scroll.CurrentStage, 1, "enemy_scroll")
end)

t.run()
