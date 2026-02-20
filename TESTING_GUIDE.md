# GraphRAG-Prism Testing Guide

## 🧪 Comprehensive Test Suites

This guide covers all available test suites for validating the GraphRAG-Prism command pipeline.

---

## 📋 Quick Reference

| Test Suite | Tests | Duration | Purpose |
|------------|-------|----------|---------|
| **test_critical_queries.py** | 5 tests | ~5-8 min | Quick validation of core functionality |
| **test_all_query_types.py** | 18 tests | ~20-30 min | Comprehensive coverage of all 8 query types |
| **test_command_cli.py** | 1 test | ~20-40 sec | Single command testing |

---

## 🚀 Running the Tests

### Option 1: Quick Critical Tests (RECOMMENDED for validation)

Test the 5 most important query types:

```bash
python test_critical_queries.py
```

**Tests:**
1. ✅ Room-Device Query (Graph Hierarchical)
2. ✅ Type-Scope Query (All devices)
3. ✅ Capability Inference (Implicit)
4. ✅ Sensor Status Query
5. ✅ Scenario Activity Query

**Expected Time:** 5-8 minutes

---

### Option 2: Comprehensive Test Suite

Test all 18 query variations across 8 categories:

```bash
python test_all_query_types.py
```

**Tests All 8 Query Types:**
1. ROOM-DEVICE (4 tests)
2. ROOM-SCOPE (1 test)
3. TYPE-SCOPE (2 tests)
4. CAPABILITY-INFERENCE (2 tests)
5. SENSOR-STATUS (2 tests)
6. SCENARIO-ACTIVITY (2 tests)
7. SECURITY-AUTOMATION (2 tests)
8. DEVICE-BY-NAME (2 tests)

**Expected Time:** 20-30 minutes

---

### Option 3: Single Command Testing

Test individual commands:

```bash
# Basic syntax
python test_command_cli.py "Your command here" --llm

# Examples
python test_command_cli.py "Turn on the AC in the bed room" --llm
python test_command_cli.py "Turn on all lights" --llm
python test_command_cli.py "Check if anyone is in the trinity room" --llm
```

---

## 📊 Understanding Test Results

### Success Indicators

✅ **PASS**: Device count matches expectations AND correct route used

⚠️ **PARTIAL**: Devices found but may not match exact expectations

❌ **FAIL**: No devices found OR wrong route used

---

## 🎯 Test Categories Explained

### 1. ROOM-DEVICE Queries
**Pattern:** `[Action] + [Device Type] + in + [Room]`

**Examples:**
- "Turn on the AC in the bed room"
- "Turn on the lights in the study"

**Expected Behavior:**
- ✅ Uses **Graph Hierarchical** route (Room→CONTAINS→Device)
- ✅ High confidence (0.95)
- ✅ Returns only devices in specified room

---

### 2. ROOM-SCOPE Queries
**Pattern:** `[Action] + all devices + in + [Room]`

**Example:**
- "Turn off all devices in the Study"

**Expected Behavior:**
- ✅ Returns ALL devices in that room
- ✅ No device type filtering

---

### 3. TYPE-SCOPE Queries
**Pattern:** `[Action] + all + [Device Type]`

**Examples:**
- "Turn on all lights"
- "Turn off all TVs in the house"

**Expected Behavior:**
- ✅ Searches ALL rooms (scope_all_rooms=True)
- ✅ Returns all devices of specified type

---

### 4. CAPABILITY-INFERENCE Queries
**Pattern:** `[Implicit action] + [Room]`

**Examples:**
- "Make the study brighter"
- "I'm feeling hot in the living room"

**Expected Behavior:**
- ✅ Uses **Capability Inference**
- ✅ Maps implicit action to capability (brighter → Light)
- ✅ Multi-hop capability traversal

---

### 5. SENSOR-STATUS Queries
**Pattern:** `[Check/Monitor] + [Condition] + [Room]`

**Examples:**
- "Check if anyone is in the Trinity Room"
- "Check for water leaks in the kitchen"

**Expected Behavior:**
- ✅ Uses **Sensor Mapping**
- ✅ "anyone" → MotionSensor
- ✅ "water leak" → LeakSensor

---

### 6. SCENARIO-ACTIVITY Queries
**Pattern:** `[Prepare/Make] + [Room] + for + [Activity]`

**Examples:**
- "Make the bedroom comfortable for sleep"
- "Prepare the living room for movie night"

**Expected Behavior:**
- ✅ LLM **composes scenario** with device_actions
- ✅ Searches for each device type
- ✅ Multi-device coordination

---

### 7. SECURITY-AUTOMATION Scenarios
**Pattern:** `[Secure/Automate] + [the house]`

**Examples:**
- "Secure the house"
- "Check for water damage risks"

**Expected Behavior:**
- ✅ Uses **Scenario Composition**
- ✅ House-wide scope (no room filter)
- ✅ Multiple device types

---

### 8. DEVICE-BY-NAME Queries
**Pattern:** `[Action] + [Specific Device Name]`

**Examples:**
- "Turn on the Philips Light"
- "Turn off Samsung TV"

**Expected Behavior:**
- ✅ Fuzzy name matching
- ✅ Returns exact device(s) with matching name

---

## 🔍 Debugging Failed Tests

### Check Logs

For detailed routing information:

```bash
python test_command_cli.py "Your command" --llm 2>&1 | grep "ROUTING DECISION\|RECOMMENDED ROUTE"
```

### Check Device Types

Verify device types in Neo4j:

```bash
python check_ac_type.py
```

### Check Hierarchical Search

Verify graph relationships:

```bash
python check_contains.py
```

---

## 📈 Expected Results by Query Type

| Query Type | Success Rate | Avg Confidence | Primary Route |
|------------|--------------|---------------|---------------|
| Room-Device | >90% | 0.95 | Graph Hierarchical |
| Type-Scope | >85% | 0.70-0.90 | Multi-path |
| Capability-Inference | >75% | 0.60-0.80 | Capability Vector |
| Sensor-Status | >80% | 0.85-0.95 | Sensor Mapping + Graph |
| Scenario-Activity | >70% | 0.70-0.90 | LLM Composition |
| Security-Automation | >75% | 0.75-0.90 | LLM Composition |
| Device-By-Name | >85% | 0.80-0.95 | Fuzzy Search |

---

## 🛠️ Troubleshooting

### Issue: Tests Timeout

**Solution:**
- Increase timeout in test script (default: 90s)
- Check Ollama service is running: `ollama list`
- Reduce LLM model size in `config.py`

### Issue: Low Confidence Scores

**Expected:**
- Generic queries ("turn on lights") → Low confidence (0.001-0.10) is CORRECT
- Specific queries ("AC in bedroom") → High confidence (0.80-0.95) expected

### Issue: Wrong Devices Returned

**Check:**
1. Intent Agent's target extraction: `grep "targets=" test.log`
2. Room normalization: `grep "ROOM_NORM" test.log`
3. Hierarchical search results: `grep "GRAPH_HIERARCHICAL" test.log`

---

## 📝 Creating Custom Tests

### Single Command Test

```python
from command_pipeline import CommandPipeline

pipeline = CommandPipeline(use_llm=True)
plan = pipeline.process("Your command here")

print(f"Devices found: {len(plan.items)}")
for item in plan.items:
    print(f"  - {item['device_name']} ({item['device_type']})")
```

### Batch Test

```python
commands = [
    "Turn on the lights",
    "Check the motion sensor",
    "Secure the house"
]

for cmd in commands:
    plan = pipeline.process(cmd)
    print(f"{cmd} → {len(plan.items)} devices")
```

---

## 🎓 Research Validation

For research publication, run:

```bash
# 1. Comprehensive test suite
python test_all_query_types.py > test_results.log 2>&1

# 2. Generate evaluation report
python evaluate_system.py

# 3. Analyze results
cat evaluation_report.json | jq '.summary'
```

---

## 📞 Support

For issues or questions:
1. Check logs in `test_results.log`
2. Review `ARCHITECTURE.md` for system design
3. See `MULTIPATH_PIPELINE_IMPLEMENTATION.md` for technical details

---

**Last Updated:** 2024-11-21
**Version:** 1.0.0

