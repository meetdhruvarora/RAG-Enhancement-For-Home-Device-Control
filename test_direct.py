#!/usr/bin/env python3
"""
Direct testing without subprocess - much faster and more reliable
Tests the pipeline directly in the same process
"""
import sys
import time
from command_pipeline import CommandPipeline

# Test cases
TESTS = [
    {
        "name": "1. Room-Device (Graph Hierarchical)",
        "command": "Turn on the lights in the study",
        "expected_min": 2
    },
    {
        "name": "2. Type-Scope (All lights)",
        "command": "Turn on all lights",
        "expected_min": 3
    },
    {
        "name": "3. Sensor Status",
        "command": "Check if anyone is in the trinity room",
        "expected_min": 1
    }
]

def test_command(pipeline, test_info):
    """Test a single command"""
    print(f"\n{'='*70}")
    print(f"Test: {test_info['name']}")
    print(f"Command: \"{test_info['command']}\"")
    print('='*70)
    
    try:
        start = time.time()
        result = pipeline.process(test_info['command'])
        duration = time.time() - start
        
        device_count = len(result.items)
        expected = test_info['expected_min']
        
        print(f"\nResults:")
        print(f"  Duration: {duration:.1f}s")
        print(f"  Type: {result.command_type}")
        print(f"  Devices: {device_count}")
        
        if result.items:
            print(f"\n  Found:")
            for item in result.items[:5]:  # Show first 5
                print(f"    - {item.get('device_name')} ({item.get('device_type')}) in {item.get('room')}")
        
        # Check success
        if device_count >= expected:
            print(f"\n  ✓ PASS (found {device_count} >= {expected})")
            return True
        else:
            print(f"\n  ✗ FAIL (found {device_count} < {expected})")
            return False
            
    except Exception as e:
        print(f"\n  ✗ ERROR: {e}")
        return False

def main():
    print("\n" + "="*70)
    print("  GraphRAG-Prism Direct Test Suite")
    print("  Fast, reliable, no subprocess overhead")
    print("="*70)
    
    print("\nInitializing pipeline...")
    try:
        pipeline = CommandPipeline(use_llm=True)
        print("✓ Pipeline ready\n")
    except Exception as e:
        print(f"✗ Failed to initialize: {e}")
        sys.exit(1)
    
    # Run tests
    results = []
    for test in TESTS:
        success = test_command(pipeline, test)
        results.append(success)
        time.sleep(1)  # Brief pause between tests
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print(f"\n{'='*70}")
    print("SUMMARY")
    print('='*70)
    print(f"Passed: {passed}/{total}")
    print(f"Failed: {total - passed}/{total}")
    
    if passed == total:
        print("\n✓ ALL TESTS PASSED!")
        sys.exit(0)
    elif passed > 0:
        print("\n⚠ SOME TESTS PASSED")
        sys.exit(1)
    else:
        print("\n✗ ALL TESTS FAILED")
        sys.exit(1)

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nInterrupted by user")
        sys.exit(1)

