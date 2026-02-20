#!/usr/bin/env python3
"""
Simple CLI tool for testing individual commands in the pipeline
Usage: python test_command_cli.py "Your command here"
"""
import sys
import json
from command_pipeline import CommandPipeline
import logging

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)

def test_command(command: str, use_llm: bool = False):
    """Test a single command and display results"""
    
    print("\n" + "=" * 80)
    print(f"TESTING COMMAND: {command}")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=use_llm)
    
    try:
        result = pipeline.process_command(command)
        
        print(f"\n[RESULTS]:")
        print(f"  Command Type: {result.command_type.upper()}")
        print(f"  Reasoning: {result.reasoning}")
        confidence_str = f"{result.similarity:.3f}" if result.similarity is not None else "N/A"
        print(f"  Confidence: {confidence_str}")
        
        if result.scenario:
            print(f"  Scenario: {result.scenario}")
        
        print(f"\n  Total Devices Found: {len(result.items)}")
        
        if result.items:
            print(f"\n  [DEVICES]:")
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
            print("\n  [NO DEVICES FOUND]")
            print(f"     This might be expected if:")
            print(f"     - The command is very ambiguous")
            print(f"     - No matching scenario exists")
            print(f"     - The room doesn't have suitable devices")
        
        print("\n" + "=" * 80)
        print("[TEST COMPLETE]")
        print("=" * 80 + "\n")
        
        return result
        
    except Exception as e:
        print(f"\n[ERROR]: {e}")
        import traceback
        traceback.print_exc()
        return None
        
    finally:
        pipeline.close()


def main():
    """Main CLI entry point"""
    
    if len(sys.argv) < 2:
        print("\n" + "=" * 80)
        print("SMART HOME COMMAND PIPELINE - CLI TESTER")
        print("=" * 80)
        print("\nUsage:")
        print(f"  python {sys.argv[0]} \"Your command here\"")
        print(f"  python {sys.argv[0]} \"Your command here\" --llm  (use LLM reasoning)")
        print("\nExamples:")
        print(f'  python {sys.argv[0]} "Turn on lights in the living room"')
        print(f'  python {sys.argv[0]} "Check if anyone is in the Trinity Room"')
        print(f'  python {sys.argv[0]} "Make the bedroom comfortable for sleep"')
        print(f'  python {sys.argv[0]} "Check for water damage risks"')
        print(f'  python {sys.argv[0]} "Prepare the living room for movie night"')
        print("\n" + "=" * 80 + "\n")
        sys.exit(1)
    
    command = sys.argv[1]
    use_llm = '--llm' in sys.argv or '-l' in sys.argv
    
    if use_llm:
        print("\n[LLM MODE] Using LLM reasoning (slower but more accurate)")
    else:
        print("\n[RULE MODE] Using rule-based reasoning (faster)")
    
    test_command(command, use_llm=use_llm)


if __name__ == "__main__":
    main()

