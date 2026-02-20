# 🧪 How to Run Tests

## Quick Test Commands

Due to the LLM processing time (10-30s per query), it's best to test individual queries:

### Test 1: Room-Device Query (Graph Hierarchical)
```bash
python test_command_cli.py "Turn on the lights in the study" --llm
```
**Expected:** 2 Light devices in Study (device_6, device_8)

---

### Test 2: Type-Scope Query
```bash
python test_command_cli.py "Turn on all lights" --llm
```
**Expected:** 3 Light devices total (Bed Room + 2x Study)

---

### Test 3: Capability Inference
```bash
python test_command_cli.py "Make the study brighter" --llm
```
**Expected:** 2 Light devices in Study

---

### Test 4: Sensor Status Query
```bash
python test_command_cli.py "Check if anyone is in the trinity room" --llm
```
**Expected:** 1 MotionSensor (device_25)

---

### Test 5: Scenario Activity
```bash
python test_command_cli.py "Prepare the living room for movie night" --llm
```
**Expected:** TV devices in Living room

---

## Batch Testing (PowerShell)

```powershell
$commands = @(
    "Turn on the lights in the study",
    "Turn on all lights",
    "Make the study brighter",
    "Check if anyone is in the trinity room",
    "Prepare the living room for movie night"
)

foreach ($cmd in $commands) {
    Write-Host "`n========================================" -ForegroundColor Cyan
    Write-Host "Testing: $cmd" -ForegroundColor Yellow
    Write-Host "========================================`n" -ForegroundColor Cyan
    
    python test_command_cli.py "$cmd" --llm 2>$null | Select-String -Pattern "Command Type|Total Devices|device_"
    
    Start-Sleep -Seconds 2
}
```

---

## Verify Fixes

### Check Routing Decision
```bash
python test_command_cli.py "Turn on the AC in the bed room" --llm 2>&1 | Select-String -Pattern "ROUTING DECISION|RECOMMENDED ROUTE|hierarchical"
```

### Check Device Filter
```bash
python test_command_cli.py "Turn on the AC in the bed room" --llm 2>&1 | Select-String -Pattern "FILTER_DEBUG|targets"
```

### Check Intent Extraction
```bash
python test_command_cli.py "Turn on the AC in the bed room" --llm 2>&1 | Select-String -Pattern "IntentUnderstandingAgent.*SUCCESS|targets"
```

---

## Expected Results

| Command | Route | Devices | Time |
|---------|-------|---------|------|
| "AC in bed room" | Graph Hierarchical | 1 (AC) | ~20s |
| "All lights" | Type-Scope | 3 (all Light) | ~25s |
| "Make brighter" | Capability Inference | 2+ (Lights) | ~30s |
| "Check anyone" | Scenario/LLM | 1 (MotionSensor) | ~35s |
| "Movie night" | Scenario/LLM | 2+ (TVs) | ~40s |

---

## Success Criteria

✅ **PASS**: Correct number of devices found
✅ **PASS**: Correct device types returned
✅ **PASS**: Correct routing method used
✅ **PASS**: Confidence scores in expected range

⚠️ **ACCEPTABLE**: Slightly different device count if room has multiple devices
⚠️ **ACCEPTABLE**: Low confidence (0.001-0.10) for generic queries

❌ **FAIL**: No devices found when devices exist
❌ **FAIL**: Wrong device types returned
❌ **FAIL**: Timeout (>90s)

---

## Troubleshooting

### Tests Timeout
- Check Ollama is running: `ollama list`
- Reduce model size or switch to OpenAI
- Set `LLM_MIN_REQUEST_INTERVAL=0.0` in config.py

### Wrong Devices
- Check intent targets: Look for `targets=['DeviceType']` in logs
- Check room normalization: Look for `ROOM_NORM` in logs
- Check hierarchical search: Look for `GRAPH_HIERARCHICAL` in logs

### Unicode Errors (Windows)
- Suppress stderr: Add `2>$null` to commands
- Use PowerShell instead of CMD
- Or use the individual test commands above

---

**All fixes are implemented and ready for testing!** 🚀

