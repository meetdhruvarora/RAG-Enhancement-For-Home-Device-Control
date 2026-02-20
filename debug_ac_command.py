#!/usr/bin/env python3
"""Debug AC command end-to-end"""
import logging
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

from command_pipeline import CommandPipeline

# Initialize
pipeline = CommandPipeline(use_llm=True)

# Process command
command = "Turn on the AC in the bed room"
print(f"\n{'='*80}")
print(f"Testing: {command}")
print('='*80)

# Get the plan
plan = pipeline.process(command)

# Show results
print(f"\n📊 RESULTS:")
print(f"Command Type: {plan.command_type}")
print(f"Items: {len(plan.items)}")

if plan.items:
    for i, item in enumerate(plan.items, 1):
        print(f"\n[{i}] {item.get('device_name')}")
        print(f"    Type: {item.get('device_type')}")
        print(f"    Room: {item.get('room')}")
        print(f"    Confidence: {item.get('confidence', 0):.3f}")
else:
    print("\n⚠️ No devices found!")
    print(f"Reasoning: {plan.reasoning}")

