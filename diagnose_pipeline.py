#!/usr/bin/env python3
"""
Quick diagnostic to check if the pipeline is working
"""
import sys
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)

print("="*80)
print("PIPELINE DIAGNOSTIC")
print("="*80)

try:
    print("\n1. Checking imports...")
    from command_pipeline import CommandPipeline
    print("   ✓ CommandPipeline imported")
    
    print("\n2. Initializing pipeline...")
    pipeline = CommandPipeline(use_llm=True)
    print("   ✓ Pipeline initialized")
    
    print("\n3. Testing simple command (without full processing)...")
    print("   Command: 'Turn on the lights'")
    
    # Try a simple test
    print("\n4. Processing command...")
    result = pipeline.process("Turn on the lights")
    
    print(f"\n5. RESULTS:")
    print(f"   Command Type: {result.command_type}")
    print(f"   Items Found: {len(result.items)}")
    
    if result.items:
        print(f"\n   Devices:")
        for item in result.items[:3]:  # Show first 3
            print(f"   - {item.get('device_name')} ({item.get('device_type')})")
    
    print("\n✓ PIPELINE IS WORKING!")
    sys.exit(0)
    
except KeyboardInterrupt:
    print("\n\n✗ INTERRUPTED - Pipeline may be hanging")
    print("  Check Ollama service: ollama list")
    sys.exit(1)
    
except Exception as e:
    print(f"\n✗ ERROR: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

