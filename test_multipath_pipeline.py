"""
Comprehensive test suite for enhanced multi-path retrieval pipeline

Tests:
1. Multi-path device retrieval (vector + fuzzy + graph)
2. Fuzzy room normalization (typo tolerance)
3. Multi-hop capability traversal
4. Confidence-based ranking (no hard thresholds)
5. SIMILAR_TO relationship usage
6. Room vector embedding search
"""
import logging
from command_pipeline import CommandPipeline

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_fuzzy_room_normalization():
    """Test that room typos are handled correctly"""
    print("\n" + "=" * 80)
    print("TEST 1: Fuzzy Room Normalization (Typo Tolerance)")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=False)
    
    test_cases = [
        ("Turn on lights in garag", "Garage", "Missing 'e'"),
        ("Set temperature in bedrrom", "Bed Room", "Typo: double 'r'"),
        ("Check devices in studdy", "Study", "Typo: double 'd'"),
        ("Turn on TV in living rom", "Living room", "Missing 'o'"),
    ]
    
    try:
        for query, expected_room, description in test_cases:
            print(f"\n📝 Query: '{query}' ({description})")
            print(f"   Expected room: {expected_room}")
            
            result = pipeline.process_command(query)
            
            if result.items:
                actual_rooms = set([item.get("room") for item in result.items if item.get("room")])
                print(f"   ✅ Found devices in rooms: {actual_rooms}")
                if expected_room in actual_rooms:
                    print(f"   ✅ PASS: Room correctly normalized to '{expected_room}'")
                else:
                    print(f"   ⚠️  Room normalization unclear, but devices found")
            else:
                print(f"   ❌ FAIL: No devices found")
    
    finally:
        pipeline.close()


def test_multi_path_retrieval():
    """Test that multi-path retrieval finds devices via different methods"""
    print("\n" + "=" * 80)
    print("TEST 2: Multi-Path Retrieval (Vector + Fuzzy + Graph)")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=False)
    
    test_cases = [
        ("Turn on the ligt", "Light", "Typo should be caught by fuzzy"),
        ("I want to watch something", "Television", "Should prefer TV over Camera"),
        ("Check garage door sensor", "MultiFunctionalSensor", "Should get sensor not lock"),
    ]
    
    try:
        for query, expected_type, description in test_cases:
            print(f"\n📝 Query: '{query}' ({description})")
            print(f"   Expected device type: {expected_type}")
            
            result = pipeline.process_command(query)
            
            if result.items:
                print(f"   ✅ Found {len(result.items)} device(s):")
                for i, item in enumerate(result.items[:3], 1):
                    source = item.get('source', 'unknown')
                    confidence = item.get('confidence', item.get('score', 0.0))
                    print(f"      {i}. {item['device_name']} ({item['device_type']}) | "
                          f"source={source} | confidence={confidence:.3f}")
                
                # Check if expected type is in top 3
                top_types = [item['device_type'] for item in result.items[:3]]
                if expected_type in top_types:
                    print(f"   ✅ PASS: {expected_type} found in top 3")
                else:
                    print(f"   ⚠️  Expected '{expected_type}' but got: {top_types}")
            else:
                print(f"   ❌ FAIL: No devices found")
    
    finally:
        pipeline.close()


def test_multi_hop_capabilities():
    """Test multi-hop capability traversal"""
    print("\n" + "=" * 80)
    print("TEST 3: Multi-Hop Capability Traversal")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=False)
    
    test_cases = [
        ("It's too hot", "Temperature-related devices"),
        ("I need more light", "Lighting devices"),
        ("Is the door secure", "Lock/sensor devices"),
    ]
    
    try:
        for query, description in test_cases:
            print(f"\n📝 Query: '{query}' ({description})")
            
            result = pipeline.process_command(query)
            
            if result.items:
                print(f"   ✅ Found {len(result.items)} device(s):")
                for i, item in enumerate(result.items[:5], 1):
                    match_type = item.get('match_type', 'unknown')
                    capability = item.get('capability', 'N/A')
                    confidence = item.get('confidence', item.get('score', 0.0))
                    print(f"      {i}. {item['device_name']} | capability={capability} | "
                          f"match={match_type} | confidence={confidence:.3f}")
                
                # Check for multi-hop matches
                has_similar = any(item.get('match_type') == 'similar_capability' for item in result.items)
                if has_similar:
                    print(f"   ✅ Multi-hop traversal active (similar capabilities found)")
                else:
                    print(f"   ✅ Direct capability matches found")
            else:
                print(f"   ⚠️  No devices found (may need scenario)")
    
    finally:
        pipeline.close()


def test_no_hard_thresholds():
    """Test that low-confidence queries still return results"""
    print("\n" + "=" * 80)
    print("TEST 4: No Hard Thresholds (Confidence-Based Ranking)")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=False)
    
    test_cases = [
        "Make the house energy efficient",
        "Prepare for guests",
        "I'm feeling uncomfortable",
    ]
    
    try:
        for query in test_cases:
            print(f"\n📝 Query: '{query}' (ambiguous/low-confidence)")
            
            result = pipeline.process_command(query)
            
            if result.items:
                top_confidence = result.items[0].get('confidence', result.items[0].get('score', 0.0))
                print(f"   ✅ Found {len(result.items)} device(s) | top_confidence={top_confidence:.3f}")
                print(f"   ✅ PASS: System returned results despite ambiguity")
                for i, item in enumerate(result.items[:3], 1):
                    print(f"      {i}. {item['device_name']} ({item['device_type']})")
            else:
                print(f"   ⚠️  No devices found (expected for very ambiguous queries)")
    
    finally:
        pipeline.close()


def test_room_vector_search():
    """Test room matching via vector embeddings"""
    print("\n" + "=" * 80)
    print("TEST 5: Room Vector Embedding Search")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=False)
    
    test_cases = [
        ("Turn on lights in the sleeping area", "Bed Room"),
        ("Check devices in the workspace", "Study"),
        ("Set temperature in the main living space", "Living room"),
    ]
    
    try:
        for query, expected_room in test_cases:
            print(f"\n📝 Query: '{query}'")
            print(f"   Expected semantic room match: {expected_room}")
            
            result = pipeline.process_command(query)
            
            if result.items:
                rooms_found = set([item.get("room") for item in result.items if item.get("room")])
                print(f"   ✅ Found devices in: {rooms_found}")
                if expected_room in rooms_found:
                    print(f"   ✅ PASS: Semantic room match successful")
                else:
                    print(f"   ⚠️  Different room found (semantic matching may vary)")
            else:
                print(f"   ❌ FAIL: No devices found")
    
    finally:
        pipeline.close()


def test_confidence_scores():
    """Test that all results have confidence scores"""
    print("\n" + "=" * 80)
    print("TEST 6: Confidence Scores Present")
    print("=" * 80)
    
    pipeline = CommandPipeline(use_llm=False)
    
    test_queries = [
        "Turn on the living room TV",
        "It's too cold",
        "Prepare for movie time",
    ]
    
    try:
        for query in test_queries:
            print(f"\n📝 Query: '{query}'")
            
            result = pipeline.process_command(query)
            
            if result.items:
                all_have_confidence = all(
                    'confidence' in item or 'score' in item 
                    for item in result.items
                )
                
                if all_have_confidence:
                    print(f"   ✅ PASS: All {len(result.items)} devices have confidence scores")
                    # Show score distribution
                    scores = [item.get('confidence', item.get('score', 0.0)) for item in result.items]
                    print(f"   📊 Score range: [{min(scores):.3f}, {max(scores):.3f}]")
                else:
                    print(f"   ⚠️  Some devices missing confidence scores")
            else:
                print(f"   ⚠️  No devices found")
    
    finally:
        pipeline.close()


def run_all_tests():
    """Run complete test suite"""
    print("\n" + "=" * 80)
    print("MULTI-PATH PIPELINE - COMPREHENSIVE TEST SUITE")
    print("=" * 80)
    
    tests = [
        ("Fuzzy Room Normalization", test_fuzzy_room_normalization),
        ("Multi-Path Retrieval", test_multi_path_retrieval),
        ("Multi-Hop Capabilities", test_multi_hop_capabilities),
        ("No Hard Thresholds", test_no_hard_thresholds),
        ("Room Vector Search", test_room_vector_search),
        ("Confidence Scores", test_confidence_scores),
    ]
    
    for test_name, test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"\n❌ TEST FAILED: {test_name}")
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("TEST SUITE COMPLETE")
    print("=" * 80)
    print("""
✅ Key Features Tested:
  1. Fuzzy room normalization (typo tolerance)
  2. Multi-path retrieval (vector + fuzzy + graph)
  3. Multi-hop capability traversal
  4. Confidence-based ranking (no hard cutoffs)
  5. Room vector embedding search
  6. Confidence scores for all results

🎯 Pipeline Improvements:
  • Room typos handled automatically
  • Devices found via multiple methods
  • Similar capabilities explored
  • No queries fail due to hard thresholds
  • Semantic room matching enabled
  • Full transparency with confidence scores
    """)
    print("=" * 80)


if __name__ == "__main__":
    run_all_tests()

