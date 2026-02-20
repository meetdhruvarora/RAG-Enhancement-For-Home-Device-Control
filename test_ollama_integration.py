"""
Test Ollama integration with LLM client
"""
import logging
from agents.llm_client import create_llm_client

logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')

def test_ollama_basic():
    """Test basic Ollama connection and generation"""
    print("\n" + "="*80)
    print("TEST 1: Basic Ollama Connection")
    print("="*80)
    
    try:
        client = create_llm_client(provider="ollama")
        print(f"[OK] Client initialized: {client.config.provider}/{client.config.model_name}")
        
        # Test simple generation
        prompt = "Say 'Hello from Ollama!' in exactly those words."
        response = client.generate(prompt)
        print(f"\nPrompt: {prompt}")
        print(f"Response: {response}")
        print(f"[OK] Basic generation works")
        
        return True
    except Exception as e:
        print(f"[FAIL] Test failed: {e}")
        return False

def test_ollama_json():
    """Test JSON-structured output"""
    print("\n" + "="*80)
    print("TEST 2: JSON Structured Output")
    print("="*80)
    
    try:
        client = create_llm_client(provider="ollama")
        
        prompt = """Extract room and device type from this command: 'Turn on the lights in the living room'
        
Return JSON with these fields:
{
  "room": "room name",
  "device_type": "device type",
  "confidence": 0.0-1.0
}"""
        
        result = client.generate_structured(prompt)
        print(f"\nPrompt: Extract room and device from command")
        print(f"Response: {result}")
        print(f"[OK] JSON generation works")
        print(f"  Room: {result.get('room')}")
        print(f"  Device: {result.get('device_type')}")
        print(f"  Confidence: {result.get('confidence')}")
        
        return True
    except Exception as e:
        print(f"[FAIL] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def test_ollama_intent_understanding():
    """Test intent understanding scenario (like in the pipeline)"""
    print("\n" + "="*80)
    print("TEST 3: Intent Understanding (Pipeline Simulation)")
    print("="*80)
    
    try:
        client = create_llm_client(provider="ollama")
        
        system_prompt = """You are an intent understanding agent for a smart home automation system.
Your task is to analyze user commands and extract structured information:
1. Intent type: "explicit" (direct device control), "implicit" (needs inference), or "ambiguous" (multi-device scenario)
2. Target room: The room mentioned or implied in the command
3. Target devices: Device types or names mentioned in the command
4. Confidence: How confident you are in the interpretation"""

        prompt = """Analyze this smart home command and extract intent information:

Command: "Prepare the living room for movie night"

Provide a JSON response with:
{
    "intent_type": "explicit" | "implicit" | "ambiguous",
    "room": room name or null,
    "targets": ["list", "of", "device", "types"],
    "confidence": 0.0-1.0,
    "reasoning": "brief explanation of your analysis"
}"""
        
        result = client.generate_structured(prompt, system_prompt=system_prompt)
        print(f"\nCommand: 'Prepare the living room for movie night'")
        print(f"Response:")
        print(f"  Intent Type: {result.get('intent_type')}")
        print(f"  Room: {result.get('room')}")
        print(f"  Targets: {result.get('targets')}")
        print(f"  Confidence: {result.get('confidence')}")
        print(f"  Reasoning: {result.get('reasoning')}")
        print(f"[OK] Intent understanding works")
        
        return True
    except Exception as e:
        print(f"[FAIL] Test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    print("\n" + "="*80)
    print("OLLAMA INTEGRATION TEST SUITE")
    print("Testing Qwen2.5:3b with GraphRAG-Prism LLM Client")
    print("="*80)
    
    results = []
    
    # Run tests
    results.append(("Basic Connection", test_ollama_basic()))
    results.append(("JSON Output", test_ollama_json()))
    results.append(("Intent Understanding", test_ollama_intent_understanding()))
    
    # Summary
    print("\n" + "="*80)
    print("TEST SUMMARY")
    print("="*80)
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "[OK] PASS" if result else "[FAIL] FAIL"
        print(f"{status}: {name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n[OK] All tests passed! Ollama integration is working correctly.")
        print("You can now use 'ollama' provider in your command pipeline.")
    else:
        print(f"\n[FAIL] {total - passed} test(s) failed. Please check the errors above.")
    
    print("="*80 + "\n")

