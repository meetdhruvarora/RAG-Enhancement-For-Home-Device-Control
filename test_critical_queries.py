#!/usr/bin/env python3
"""
Quick test of the most critical query types
Tests the 5 most important routing scenarios
"""
import subprocess
import sys

# ANSI colors
GREEN = '\033[92m'
RED = '\033[91m'
CYAN = '\033[96m'
RESET = '\033[0m'
BOLD = '\033[1m'

CRITICAL_TESTS = [
    {
        "name": "Room-Device Query (Graph Hierarchical)",
        "command": "Turn on the lights in the study",
        "expected_route": "Graph Hierarchical",
        "expected_min_devices": 2  # Should find 2 lights in study
    },
    {
        "name": "Type-Scope Query (All devices)",
        "command": "Turn on all lights",
        "expected_route": "Type-Scope",
        "expected_min_devices": 3  # All 3 lights in house
    },
    {
        "name": "Capability Inference (Implicit)",
        "command": "Make the study brighter",
        "expected_route": "Capability Inference",
        "expected_min_devices": 1  # Lights in study
    },
    {
        "name": "Sensor Status Query",
        "command": "Check if anyone is in the trinity room",
        "expected_route": "Scenario Composition",
        "expected_min_devices": 1  # MotionSensor
    },
    {
        "name": "Scenario Activity Query",
        "command": "Prepare the living room for movie night",
        "expected_route": "Scenario Composition",
        "expected_min_devices": 1  # At least TVs
    }
]

def run_test(test_info):
    """Run a single test"""
    print(f"\n{BOLD}{CYAN}{'='*80}{RESET}")
    print(f"{BOLD}Testing: {test_info['name']}{RESET}")
    print(f"Command: \"{test_info['command']}\"")
    print(f"Expected Route: {test_info['expected_route']}")
    print(f"{CYAN}{'='*80}{RESET}\n")
    
    try:
        result = subprocess.run(
            ["python", "test_command_cli.py", test_info['command'], "--llm"],
            capture_output=True,
            text=True,
            timeout=90
        )
        
        output = result.stdout
        
        # Count devices found
        device_count = output.count("[DEVICES]:")
        if device_count > 0:
            # Count individual device entries
            device_count = output.count("Type:")
        
        # Check for routing decision
        route_found = test_info['expected_route'] in output
        
        # Determine success
        success = device_count >= test_info['expected_min_devices']
        
        # Print results
        if success:
            print(f"{GREEN}✓ SUCCESS{RESET}")
            print(f"  Found {device_count} device(s) (expected ≥{test_info['expected_min_devices']})")
        else:
            print(f"{RED}✗ FAILED{RESET}")
            print(f"  Found {device_count} device(s) (expected ≥{test_info['expected_min_devices']})")
        
        if route_found:
            print(f"  {GREEN}✓{RESET} Used expected route: {test_info['expected_route']}")
        else:
            print(f"  {RED}✗{RESET} Did not use expected route")
        
        return success
        
    except subprocess.TimeoutExpired:
        print(f"{RED}✗ TIMEOUT (>90s){RESET}")
        return False
    except Exception as e:
        print(f"{RED}✗ ERROR: {e}{RESET}")
        return False

def main():
    print(f"\n{BOLD}{CYAN}")
    print("="*80)
    print("  GraphRAG-Prism Critical Query Tests")
    print("  5 Essential Query Types")
    print("="*80)
    print(f"{RESET}\n")
    
    results = []
    for test in CRITICAL_TESTS:
        success = run_test(test)
        results.append(success)
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print(f"\n{BOLD}{CYAN}{'='*80}{RESET}")
    print(f"{BOLD}SUMMARY{RESET}")
    print(f"{CYAN}{'='*80}{RESET}\n")
    
    if passed == total:
        print(f"{GREEN}{BOLD}✓ ALL TESTS PASSED ({passed}/{total}){RESET}")
    elif passed > total / 2:
        print(f"{CYAN}{BOLD}PARTIAL SUCCESS ({passed}/{total} passed){RESET}")
    else:
        print(f"{RED}{BOLD}✗ MOST TESTS FAILED ({passed}/{total} passed){RESET}")
    
    print(f"\n{CYAN}{'='*80}{RESET}\n")
    
    sys.exit(0 if passed == total else 1)

if __name__ == "__main__":
    main()

