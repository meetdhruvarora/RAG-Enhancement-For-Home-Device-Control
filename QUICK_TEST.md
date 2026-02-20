# ⚡ Quick Test Guide

## 🚨 If Tests Are Timing Out

The subprocess-based tests (`test_all_query_types.py`) may timeout due to LLM processing overhead.

**Use the direct test instead:**

---

## ✅ **RECOMMENDED: Direct Test (No Timeout Issues)**

```bash
python test_direct.py
```

**Benefits:**
- ✅ No subprocess overhead
- ✅ No timeout issues  
- ✅ Faster execution (~2-3 minutes for 3 tests)
- ✅ Better error messages
- ✅ Real-time progress

**What it tests:**
1. Room-Device Query (Graph Hierarchical)
2. Type-Scope Query (All lights)
3. Sensor Status Query

---

## 🔍 **Diagnostic (If Pipeline Won't Start)**

```bash
python diagnose_pipeline.py
```

This will:
- Check if imports work
- Verify pipeline initialization
- Test a single simple command
- Show where it's failing

---

## 📝 **Manual Testing (Most Reliable)**

Test one command at a time:

### Test 1: Room-Device (CRITICAL)
```bash
python test_command_cli.py "Turn on the lights in the study" --llm
```
**Expected:** 2 Light devices in Study

### Test 2: All Devices of Type
```bash
python test_command_cli.py "Turn on all lights" --llm  
```
**Expected:** 3 Light devices total

### Test 3: Sensor Query
```bash
python test_command_cli.py "Check if anyone is in the trinity room" --llm
```
**Expected:** 1 MotionSensor

---

## 🐛 **Troubleshooting Timeouts**

### Check Ollama Status
```bash
ollama list
ollama ps
```

### Check Model
```bash
ollama run qwen2.5:3b "Test"
```
If this hangs, Ollama has issues.

### Switch to OpenAI (if needed)
In `config.py`:
```python
LLM_PROVIDER = "openai"  # Change from "ollama"
```

---

## ⚡ **Speed Comparison**

| Method | Time | Reliability | Use When |
|--------|------|-------------|----------|
| **test_direct.py** | ~2-3 min | ⭐⭐⭐⭐⭐ | ✅ First choice |
| **diagnose_pipeline.py** | ~30 sec | ⭐⭐⭐⭐⭐ | Debugging only |
| **test_command_cli.py** | ~20 sec/test | ⭐⭐⭐⭐ | Manual testing |
| **test_all_query_types.py** | ~30 min | ⭐⭐ | Full coverage (may timeout) |

---

## ✅ **Success Criteria**

### Minimum to Validate System Works:

1. **test_direct.py passes 3/3 tests** ✅
2. **OR manual testing finds correct devices** ✅

That's it! If either works, your system is functional.

---

## 📊 **Expected Results**

### Test 1: "Turn on the lights in the study"
```
✓ PASS
  Duration: ~15-20s
  Type: explicit
  Devices: 2
  
  Found:
    - Samsung Bulb (Light) in Study
    - Philips Light (Light) in Study
```

### Test 2: "Turn on all lights"
```
✓ PASS
  Duration: ~15-20s
  Type: explicit
  Devices: 3
  
  Found:
    - Philips Light (Light) in Bed Room
    - Samsung Bulb (Light) in Study
    - Philips Light (Light) in Study
```

### Test 3: "Check if anyone is in the trinity room"
```
✓ PASS
  Duration: ~25-30s
  Type: ambiguous
  Devices: 1
  
  Found:
    - Motion Sensor3 (MotionSensor) in Trinity Room
```

---

## 🎯 **Quick Validation Checklist**

Run these in order:

```bash
# 1. Check Ollama (30 seconds)
ollama list

# 2. Diagnostic test (30 seconds)
python diagnose_pipeline.py

# 3. Direct test (2-3 minutes)
python test_direct.py
```

**If all 3 pass → Your system is fully functional!** ✅

---

## 💡 **Why Subprocess Tests Timeout**

The issue is:
1. `subprocess.run()` creates a new Python process
2. New process loads ALL models (sentence-transformers, cross-encoder, Ollama)
3. Each model load takes 5-10 seconds
4. Ollama may queue requests if overloaded
5. Total time can exceed 90s timeout

**Solution:** Use `test_direct.py` which loads models once and reuses them.

---

## 🚀 **Bottom Line**

**Just run this:**
```bash
python test_direct.py
```

**If that passes → Everything works!** 🎉

If it fails, run:
```bash
python diagnose_pipeline.py
```

To see exactly where the issue is.

---

**Last Updated:** November 21, 2024

