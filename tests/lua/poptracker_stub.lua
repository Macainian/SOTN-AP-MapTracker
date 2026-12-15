-- Minimal stand-ins for the PopTracker Lua API, so the pack's scripts can run under plain Lua.
-- Only what the pack's scripts call is provided. Run from the repo root.

local stub = {}

-- Item counts returned by Tracker:ProviderCountForCode, keyed by code.
stub.owned = {}
-- Objects returned by Tracker:FindObjectForCode, created on first use.
stub.objects = {}
-- Codes Tracker:FindObjectForCode should treat as missing.
stub.missing = {}
-- Watches and handlers the scripts registered.
stub.watches = {}
stub.handlers = {}

function stub.reset()
    stub.owned = {}
    stub.objects = {}
    stub.missing = {}
end

local function new_object(code)
    return {
        code = code,
        Active = false,
        CurrentStage = 0,
        AcquiredCount = 0,
        Increment = 1,
        ChestCount = 1,
        AvailableChestCount = 1,
    }
end

Tracker = { ActiveVariantUID = "standard" }

function Tracker:ProviderCountForCode(code)
    return stub.owned[code] or 0
end

function Tracker:FindObjectForCode(code)
    if stub.missing[code] then
        return nil
    end
    if not stub.objects[code] then
        stub.objects[code] = new_object(code)
    end
    return stub.objects[code]
end

function Tracker:AddItems(_) end
function Tracker:AddMaps(_) end
function Tracker:AddLocations(_) end
function Tracker:AddLayouts(_) end

ScriptHost = {}

function ScriptHost:LoadScript(path)
    dofile(path)
end

function ScriptHost:AddWatchForCode(name, code, callback)
    stub.watches[name] = { code = code, callback = callback }
end

Archipelago = { PlayerNumber = 1 }

local function add_handler(kind)
    return function(_, name, callback)
        stub.handlers[kind] = stub.handlers[kind] or {}
        stub.handlers[kind][name] = callback
    end
end

Archipelago.AddClearHandler = add_handler("clear")
Archipelago.AddItemHandler = add_handler("item")
Archipelago.AddLocationHandler = add_handler("location")
Archipelago.AddSetReplyHandler = add_handler("reply")

function Archipelago:SetNotify(_) end
function Archipelago:Get(_) end

-- Tiny test runner -----------------------------------------------------------

local tests = {}

function stub.test(name, fn)
    tests[#tests + 1] = { name = name, fn = fn }
end

function stub.eq(actual, expected, what)
    if actual ~= expected then
        error(string.format("%s: expected %s, got %s", what or "value", tostring(expected), tostring(actual)), 2)
    end
end

function stub.run()
    local failed = 0
    for _, t in ipairs(tests) do
        stub.reset()
        local ok, err = pcall(t.fn)
        if ok then
            print("ok   " .. t.name)
        else
            failed = failed + 1
            print("FAIL " .. t.name .. ": " .. tostring(err))
        end
    end
    print(string.format("%d test(s), %d failed", #tests, failed))
    os.exit(failed == 0 and 0 or 1)
end

return stub
