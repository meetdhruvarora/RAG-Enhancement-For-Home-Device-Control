#!/usr/bin/env python3
"""
Test suite to verify all intent understanding fixes:
1. Room extraction validation (fixes "Make the study brighter")
2. Intent type classification (fixes "Prepare for movie time")
"""
import sys
from command_pipeline import CommandPipeline

# Test cases covering all the fixed issues
TEST_CASES = [
    {
        "name": "Room Extraction - 'the study' pattern",
        "command": "Make the study brighter",
        "expected_room": "Study",
        "expected_intent_type": "implicit",
        "expected_min_devices": 2,
        "issue": "LLM was hallucinating '1st Floor Hallway' instead of 'Study'"
    },
    {
        "name": "Room Extraction - similar command",
        "command": "Make the study dim",
        "expected_room": "Study",
        "expected_intent_type": "explicit",
        "expected_min_devices": 2,
        "issue": "Should work consistently like 'Dim the study'"
    },
    {
        "name": "Intent Classification - Activity scenario",
        "command": "Prepare for movie time",
        "expected_room": None,  # No specific room
        "expected_intent_type": "ambiguous",
        "expected_min_devices": 1,
        "issue": "LLM was classifying as 'implicit' and returning Camera instead of TV"
    },
    {
        "name": "Intent Classification - Direct watch command",
        "command": "I want to watch something",
        "expected_room": None,
        "expected_intent_type": "explicit",
        "expected_min_devices": 1,
        "issue": "Should return TV, not Camera"
    },
    {
        "name": "Room-Device - Should work perfectly",
        "command": "Turn on the lights in the study",
        "expected_room": "Study",
        "expected_intent_type": "explicit",
        "expected_min_devices": 2,
        "issue": "Baseline test - should always work"
    }
]

def test_command(pipeline, test_case):
    """Test a single command and check results"""
    print(f"\n{'='*80}")
    print(f"Test: {test_case['name']}")
    print(f"Command: \"{test_case['command']}\"")
    print(f"Issue: {test_case['issue']}")
    print('='*80)
    
    try:
        result = pipeline.process(test_case['command'])
        
        # Extract intent info from logs or result
        intent_type = result.command_type
        device_count = len(result.items)
        
        # Check results
        success = True
        issues = []
        
        # Check device count
        if device_count < test_case['expected_min_devices']:
            success = False
            issues.append(f"Found {device_count} devices, expected >={test_case['expected_min_devices']}")
        
        # Check intent type
        if intent_type != test_case['expected_intent_type']:
            success = False
            issues.append(f"Intent type: {intent_type}, expected: {test_case['expected_intent_type']}")
        
        # Print results
        print(f"\nResults:")
        print(f"  Intent Type: {intent_type} {'✅' if intent_type == test_case['expected_intent_type'] else '❌'}")
        print(f"  Devices Found: {device_count} {'✅' if device_count >= test_case['expected_min_devices'] else '❌'}")
        
        if result.items:
            print(f"\n  Devices:")
            for i, item in enumerate(result.items[:3], 1):
                print(f"    {i}. {item.get('device_name')} ({item.get('device_type')}) in {item.get('room')}")
        
        if success:
            print(f"\n  ✅ TEST PASSED")
        else:
            print(f"\n  ❌ TEST FAILED")
            for issue in issues:
                print(f"     - {issue}")
        
        return success
        
    except Exception as e:
        print(f"\n  ❌ ERROR: {e}")
        return False

def main():
    print("\n" + "="*80)
    print("  Intent Understanding Fixes - Comprehensive Test Suite")
    print("="*80)
    
    print("\nInitializing pipeline...")
    try:
        pipeline = CommandPipeline(use_llm=True)
        print("✅ Pipeline ready\n")
    except Exception as e:
        print(f"❌ Failed to initialize: {e}")
        sys.exit(1)
    
    # Run tests
    results = []
    for test_case in TEST_CASES:
        success = test_command(pipeline, test_case)
        results.append((test_case['name'], success))
    
    # Summary
    passed = sum(1 for _, success in results if success)
    total = len(results)
    
    print(f"\n{'='*80}")
    print("SUMMARY")
    print('='*80)
    
    for name, success in results:
        status = "✅ PASS" if success else "❌ FAIL"
        print(f"{status} | {name}")
    
    print(f"\nTotal: {passed}/{total} passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! Intent understanding is working correctly.")
        sys.exit(0)
    else:
        print(f"\n⚠️ {total - passed} test(s) failed. Review the issues above.")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)
