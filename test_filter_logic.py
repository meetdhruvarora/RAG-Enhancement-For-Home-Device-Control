#!/usr/bin/env python3
"""Test the filter logic directly"""

# Simulate a hierarchical device result
hierarchical_device = {
    'device_id': 'device_11',
    'device_name': 'AC',
    'device_type': 'AirConditioner',
    'room_name': 'Bed Room',
    'status': 'off',
    'score': 0.95,
    'source': 'graph_hierarchical',
    'confidence': 0.95,
    'rerank_score': 0.95
}

# Test the filter logic
targets = ['AirConditioner']
target_types_lower = [t.lower() for t in targets]

print(f"Target types (lower): {target_types_lower}")
print(f"Device type: '{hierarchical_device['device_type']}'")
print(f"Device type (lower): '{hierarchical_device['device_type'].lower()}'")
print()

# Test exact match
type_exact_match = hierarchical_device['device_type'].lower() in target_types_lower
print(f"Type exact match: {type_exact_match}")

# Test contains match
type_contains_match = any(target in hierarchical_device['device_type'].lower() for target in target_types_lower)
print(f"Type contains match: {type_contains_match}")

print()
print(f"RESULT: Should match = {type_exact_match or type_contains_match}")

