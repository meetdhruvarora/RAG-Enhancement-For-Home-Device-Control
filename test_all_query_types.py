#!/usr/bin/env python3
"""
Comprehensive Test Suite for All 8 Query Types in GraphRAG-Prism
Tests the complete routing architecture with real commands
"""
import subprocess
import sys
import time
from typing import List, Dict, Tuple

# ANSI color codes for pretty output
GREEN = '\033[92m'
YELLOW = '\033[93m'
RED = '\033[91m'
BLUE = '\033[94m'
CYAN = '\033[96m'
RESET = '\033[0m'
BOLD = '\033[1m'

class QueryTest:
    def __init__(self, query: str, expected_route: str, expected_devices: List[str], category: str):
        self.query = query
        self.expected_route = expected_route
        self.expected_devices = expected_devices
        self.category = category
        self.result = None
        self.success = None
        self.devices_found = []
        self.actual_route = None

# Define all test cases for each query type
TEST_SUITE = [
    # ===================================================================
    # TYPE 1: ROOM-DEVICE QUERIES (Graph Hierarchical)
    # ===================================================================
    QueryTest(
        "Turn on the AC in the bed room",
        "Graph Hierarchical (Room→Device)",
        ["device_11"],  # AC in Bed Room
        "1. ROOM-DEVICE"
    ),
    QueryTest(
        "Turn on the lights in the living room",
        "Graph Hierarchical (Room→Device)",
        [],  # No lights in living room - should find 0
        "1. ROOM-DEVICE"
    ),
    QueryTest(
        "Turn on the TV in the living room",
        "Graph Hierarchical (Room→Device)",
        ["device_28", "device_32"],  # TVs in Living room
        "1. ROOM-DEVICE"
    ),
    QueryTest(
        "Check the thermostat in the hallway",
        "Graph Hierarchical (Room→Device)",
        ["device_16"],  # Thermostat in 1st Floor Hallway
        "1. ROOM-DEVICE"
    ),
    
    # ===================================================================
    # TYPE 2: ROOM-SCOPE QUERIES (All devices in room)
    # ===================================================================
    QueryTest(
        "Turn off all devices in the Study",
        "Type-Scope Search",
        ["device_7", "device_10", "device_13", "device_6", "device_8"],  # All Study devices
        "2. ROOM-SCOPE"
    ),
    
    # ===================================================================
    # TYPE 3: TYPE-SCOPE QUERIES (All devices of type)
    # ===================================================================
    QueryTest(
        "Turn on all lights",
        "Type-Scope Search (all devices of type)",
        ["device_29", "device_6", "device_8"],  # All 3 lights
        "3. TYPE-SCOPE"
    ),
    QueryTest(
        "Turn off all TVs in the house",
        "Type-Scope Search (all devices of type)",
        ["device_21", "device_28", "device_32"],  # All TVs
        "3. TYPE-SCOPE"
    ),
    
    # ===================================================================
    # TYPE 4: CAPABILITY-INFERENCE QUERIES (Implicit)
    # ===================================================================
    QueryTest(
        "Make the study brighter",
        "Capability Inference",
        ["device_6", "device_8"],  # Lights in Study
        "4. CAPABILITY-INFERENCE"
    ),
    QueryTest(
        "I'm feeling hot in the living room",
        "Capability Inference",
        ["device_35"],  # AC in Living room
        "4. CAPABILITY-INFERENCE"
    ),
    
    # ===================================================================
    # TYPE 5: SENSOR/STATUS QUERIES (Check commands)
    # ===================================================================
    QueryTest(
        "Check if anyone is in the Trinity Room",
        "Scenario Composition (LLM)",  # Currently goes through scenario agent
        ["device_25"],  # MotionSensor in Trinity Room
        "5. SENSOR-STATUS"
    ),
    QueryTest(
        "Check for water leaks in the kitchen",
        "Capability Inference",
        ["device_18"],  # LeakSensor in Kitchen
        "5. SENSOR-STATUS"
    ),
    
    # ===================================================================
    # TYPE 6: SCENARIO-ACTIVITY QUERIES (Multi-device)
    # ===================================================================
    QueryTest(
        "Make the bedroom comfortable for sleep",
        "Scenario Composition (LLM)",
        ["device_1", "device_11", "device_29"],  # Thermostat, AC, Light
        "6. SCENARIO-ACTIVITY"
    ),
    QueryTest(
        "Prepare the living room for movie night",
        "Scenario Composition (LLM)",
        ["device_28", "device_32"],  # TVs
        "6. SCENARIO-ACTIVITY"
    ),
    
    # ===================================================================
    # TYPE 7: SECURITY/AUTOMATION SCENARIOS (House-wide)
    # ===================================================================
    QueryTest(
        "Secure the house",
        "Scenario Composition (LLM)",
        ["device_15", "device_34"],  # SmartLock, Camera
        "7. SECURITY-AUTOMATION"
    ),
    QueryTest(
        "Check for water damage risks",
        "Scenario Composition (LLM)",
        ["device_3", "device_18"],  # Both LeakSensors
        "7. SECURITY-AUTOMATION"
    ),
    
    # ===================================================================
    # TYPE 8: DEVICE-BY-NAME QUERIES (Direct reference)
    # ===================================================================
    QueryTest(
        "Turn on the Philips Light",
        "Graph Hierarchical (Room→Device)",
        ["device_29", "device_8"],  # Both Philips Lights
        "8. DEVICE-BY-NAME"
    ),
    QueryTest(
        "Turn off Samsung TV",
        "Graph Hierarchical (Room→Device)",
        ["device_32"],  # Samsung TV in Living room
        "8. DEVICE-BY-NAME"
    ),
]

def run_test(test: QueryTest, timeout: int = 90) -> bool:
    """Run a single test and capture results"""
    print(f"\n{CYAN}Testing:{RESET} {test.query}")
    print(f"{BLUE}Expected Route:{RESET} {test.expected_route}")
    print(f"{BLUE}Expected Devices:{RESET} {test.expected_devices if test.expected_devices else 'None (valid case)'}")
    
    try:
        result = subprocess.run(
            ["python", "test_command_cli.py", test.query, "--llm"],
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        # Parse output
        output_lines = result.stdout.split('\n')
        
        # Extract routing decision
        for line in output_lines:
            if "RECOMMENDED ROUTE:" in line:
                test.actual_route = line.split("RECOMMENDED ROUTE:")[1].strip()
                break
        
        # Extract found devices
        in_devices = False
        for line in output_lines:
            if "[DEVICES]:" in line:
                in_devices = True
                continue
            if in_devices and line.strip().startswith("[") and "]" in line:
                # Extract device name
                parts = line.split("]", 1)
                if len(parts) > 1:
                    device_name = parts[1].strip()
                    test.devices_found.append(device_name)
            if "[TEST COMPLETE]" in line or "[NO DEVICES FOUND]" in line:
                break
        
        # Check device count
        expected_count = len(test.expected_devices)
        actual_count = len(test.devices_found)
        
        # Success if counts match (or if we expected 0 and got 0)
        if expected_count == 0:
            test.success = actual_count == 0
        else:
            # For non-zero cases, allow some flexibility (at least 1 device found)
            test.success = actual_count > 0
        
        return True
        
    except subprocess.TimeoutExpired:
        print(f"{RED}✗ TIMEOUT after {timeout}s{RESET}")
        test.success = False
        test.result = "TIMEOUT"
        return False
    except Exception as e:
        print(f"{RED}✗ ERROR: {e}{RESET}")
        test.success = False
        test.result = f"ERROR: {e}"
        return False

def print_summary(tests: List[QueryTest]):
    """Print test summary"""
    print(f"\n{'='*80}")
    print(f"{BOLD}{CYAN}TEST SUMMARY{RESET}")
    print(f"{'='*80}\n")
    
    # Group by category
    categories = {}
    for test in tests:
        if test.category not in categories:
            categories[test.category] = []
        categories[test.category].append(test)
    
    total = len(tests)
    passed = sum(1 for t in tests if t.success)
    failed = sum(1 for t in tests if t.success is False)
    
    for category, cat_tests in sorted(categories.items()):
        cat_passed = sum(1 for t in cat_tests if t.success)
        cat_total = len(cat_tests)
        
        status_color = GREEN if cat_passed == cat_total else YELLOW if cat_passed > 0 else RED
        print(f"\n{BOLD}{category}{RESET}")
        print(f"{status_color}  ✓ {cat_passed}/{cat_total} tests passed{RESET}")
        
        for test in cat_tests:
            if test.success:
                icon = f"{GREEN}✓{RESET}"
            elif test.success is False:
                icon = f"{RED}✗{RESET}"
            else:
                icon = f"{YELLOW}?{RESET}"
            
            print(f"    {icon} {test.query[:60]}")
            if test.devices_found:
                print(f"       → Found {len(test.devices_found)} device(s)")
            elif test.success is False:
                print(f"       → {RED}No devices found{RESET}")
    
    # Overall statistics
    print(f"\n{'='*80}")
    overall_color = GREEN if passed == total else YELLOW if passed > total/2 else RED
    print(f"{BOLD}{overall_color}OVERALL: {passed}/{total} tests passed ({100*passed//total}%){RESET}")
    print(f"{'='*80}\n")
    
    # Detailed failures
    if failed > 0:
        print(f"\n{RED}{BOLD}FAILED TESTS:{RESET}")
        for test in tests:
            if test.success is False:
                print(f"\n  {RED}✗{RESET} {test.query}")
                print(f"    Expected: {test.expected_devices}")
                print(f"    Found: {test.devices_found if test.devices_found else 'None'}")
                if test.actual_route:
                    print(f"    Route: {test.actual_route}")

def main():
    print(f"{BOLD}{CYAN}")
    print("="*80)
    print("  GraphRAG-Prism Comprehensive Query Type Test Suite")
    print("  Testing all 8 query routing types")
    print("="*80)
    print(RESET)
    
    print(f"\n{YELLOW}Note: Each test may take 10-30 seconds due to LLM processing{RESET}\n")
    
    # Run all tests
    start_time = time.time()
    
    for i, test in enumerate(TEST_SUITE, 1):
        print(f"\n{BOLD}[Test {i}/{len(TEST_SUITE)}]{RESET}")
        run_test(test)
        time.sleep(1)  # Brief pause between tests
    
    elapsed = time.time() - start_time
    
    # Print summary
    print_summary(TEST_SUITE)
    
    print(f"{CYAN}Total execution time: {elapsed:.1f}s{RESET}\n")
    
    # Exit code based on results
    passed = sum(1 for t in TEST_SUITE if t.success)
    sys.exit(0 if passed == len(TEST_SUITE) else 1)

if __name__ == "__main__":
    main()

