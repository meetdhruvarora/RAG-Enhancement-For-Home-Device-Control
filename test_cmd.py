#!/usr/bin/env python3
"""
Simple CLI tool for testing commands (handles missing dependencies gracefully)
Usage: python test_cmd.py "Your command here"
"""
import sys

def test_command(command: str):
    """Test a single command and display results"""
    
    print("\n" + "=" * 80)
    print(f"TESTING COMMAND: {command}")
    print("=" * 80)
    
    try:
        # Import here to catch errors gracefully
        from command_pipeline import CommandPipeline
        
        pipeline = CommandPipeline(use_llm=False)  # Disable LLM to avoid dependency issues
        
        try:
            result = pipeline.process_command(command)
            
            print(f"\n📊 RESULTS:")
            print(f"  Command Type: {result.command_type.upper()}")
            print(f"  Reasoning: {result.reasoning}")
            print(f"  Confidence: {result.similarity:.3f if result.similarity else 'N/A'}")
            
            if result.scenario:
                print(f"  Scenario: {result.scenario}")
            
            print(f"\n  Total Devices Found: {len(result.items)}")
            
            if result.items:
                print(f"\n  📋 DEVICES:")
                for i, item in enumerate(result.items, 1):
                    confidence = item.get('confidence', item.get('score', 0.0))
                    source = item.get('source', 'N/A')
                    
                    print(f"\n  [{i}] {item['device_name']}")
                    print(f"      Type: {item['device_type']}")
                    print(f"      Room: {item.get('room', 'N/A')}")
                    print(f"      Confidence: {confidence:.3f}")
                    
                    if source != 'N/A':
                        print(f"      Source: {source}")
                    
                    if 'action' in item:
                        print(f"      Action: {item['action']}")
                    
                    if 'capability' in item:
                        print(f"      Capability: {item['capability']}")
                    
                    if 'match_type' in item:
                        print(f"      Match Type: {item['match_type']}")
            else:
                print("\n  ❌ NO DEVICES FOUND")
                print(f"     Possible reasons:")
                print(f"     - Command is very ambiguous")
                print(f"     - No matching scenario exists")
                print(f"     - Room doesn't have suitable devices")
            
            print("\n" + "=" * 80)
            print("✅ TEST COMPLETE")
            print("=" * 80 + "\n")
            
            return result
            
        finally:
            pipeline.close()
            
    except ImportError as e:
        print(f"\n❌ IMPORT ERROR: {e}")
        print("\nTip: Make sure all required packages are installed:")
        print("  pip install neo4j sentence-transformers")
        return None
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        return None


if __name__ == "__main__":
    
    if len(sys.argv) < 2:
        print("\n" + "=" * 80)
        print("SMART HOME COMMAND PIPELINE - SIMPLE CLI TESTER")
        print("=" * 80)
        print("\nUsage:")
        print(f"  python test_cmd.py \"Your command here\"")
        print("\nExamples:")
        print(f'  python test_cmd.py "Turn on lights in the living room"')
        print(f'  python test_cmd.py "Check if anyone is in the Trinity Room"')
        print(f'  python test_cmd.py "Make the bedroom comfortable for sleep"')
        print(f'  python test_cmd.py "Check for water damage risks"')
        print(f'  python test_cmd.py "Prepare the living room for movie night"')
        print("\nTest with typos:")
        print(f'  python test_cmd.py "Turn on lights in garag"  (typo in garage)')
        print(f'  python test_cmd.py "Check bedrrom temperature"  (typo in bedroom)')
        print("\n" + "=" * 80 + "\n")
        sys.exit(0)
    
    command = sys.argv[1]
    test_command(command)

