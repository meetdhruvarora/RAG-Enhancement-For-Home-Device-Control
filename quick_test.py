#!/usr/bin/env python3
"""Quick test of key commands"""
import subprocess
import sys

test_commands = [
    "Turn on the AC in the bed room",
    "Turn on the lights in the living room",
    "Check if anyone is in the trinity room",
]

for cmd in test_commands:
    print(f"\n{'='*80}")
    print(f"Testing: {cmd}")
    print('='*80)
    
    result = subprocess.run(
        ["python", "test_command_cli.py", cmd, "--llm"],
        capture_output=True,
        text=True,
        timeout=120
    )
    
    # Extract key information
    lines = result.stdout.split('\n')
    in_results = False
    for line in lines:
        if '[RESULTS]:' in line:
            in_results = True
        if in_results:
            print(line)
        if '[TEST COMPLETE]' in line:
            break
    
    print()

