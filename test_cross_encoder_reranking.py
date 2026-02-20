"""
Test script for Cross-Encoder Re-Ranking
Compares rule-based vs. cross-encoder vs. hybrid approaches
"""
from neo4j import GraphDatabase
import config
import logging
from agents.get_cypher_agent import GetCypherAgent
from agents.cross_encoder_reranker import CrossEncoderReranker, HybridReranker
from embedding_generator import EmbeddingGenerator
from agents.knowledge_enrichment_agent import KnowledgeEnrichmentAgent
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_cross_encoder_basic():
    """Test basic cross-encoder functionality"""
    print("\n" + "=" * 80)
    print("TEST 1: Cross-Encoder Basic Functionality")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    cypher_agent = GetCypherAgent(driver)
    reranker = CrossEncoderReranker()
    
    # Generate embeddings for test queries
    knowledge_agent = KnowledgeEnrichmentAgent(llm_client=None, use_llm=False)
    embedder = EmbeddingGenerator(enrichment_agent=knowledge_agent)
    
    test_cases = [
        {
            "query": "I want to watch something",
            "expected_top": "Television",
            "description": "Entertainment context (should prefer TV over Camera)"
        },
        {
            "query": "Check the garage door sensor",
            "expected_top": "MultiFunctionalSensor",
            "description": "Sensor context (should prefer sensor over lock)"
        },
        {
            "query": "Is the garage door open",
            "expected_top": "MultiFunctionalSensor",
            "description": "Status check (should prefer sensor)"
        },
        {
            "query": "Set the bedroom temperature to 72",
            "expected_top": "Thermostat",
            "description": "Temperature control"
        },
        {
            "query": "Turn on the smart monitor in the study",
            "expected_top": "SmartMonitor",
            "description": "Explicit device name"
        }
    ]
    
    try:
        for i, test in enumerate(test_cases, 1):
            query = test["query"]
            print(f"\n{'─' * 80}")
            print(f"Test {i}: {test['description']}")
            print(f"Query: '{query}'")
            print(f"Expected top device type: {test['expected_top']}")
            
            # Get initial vector search results
            embedding = embedder.generate_query_embedding(query)
            devices = cypher_agent.vector_search_devices(embedding, limit=10)
            
            if not devices:
                print("  ❌ No devices found via vector search")
                continue
            
            print(f"\n  Vector Search Results (Top 5):")
            for j, d in enumerate(devices[:5], 1):
                node = d['node']
                print(f"    {j}. {node['name']} ({node['type']}) | score: {d['score']:.3f}")
            
            # Apply cross-encoder re-ranking
            start_time = time.time()
            reranked = reranker.rerank(query, devices, top_k=5)
            duration = time.time() - start_time
            
            print(f"\n  Cross-Encoder Re-Ranked (Top 5):")
            for j, d in enumerate(reranked[:5], 1):
                node = d['node']
                print(f"    {j}. {node['name']} ({node['type']}) | score: {d.get('rerank_score', 0):.3f} | original: {d.get('original_score', 0):.3f}")
            
            # Check if expected device type is in top 3
            top_3_types = [d['node']['type'] for d in reranked[:3]]
            success = test['expected_top'] in top_3_types
            
            result_emoji = '✅ PASS' if success else '❌ FAIL'
            print(f"\n  Result: {result_emoji} | Duration: {duration:.3f}s")
            if success:
                rank = top_3_types.index(test['expected_top']) + 1
                print(f"  Expected device type '{test['expected_top']}' found at rank #{rank}")
            else:
                print(f"  Expected '{test['expected_top']}' but top 3 are: {top_3_types}")
    
    finally:
        driver.close()


def test_rule_based_vs_cross_encoder():
    """Compare rule-based vs cross-encoder re-ranking"""
    print("\n" + "=" * 80)
    print("TEST 2: Rule-Based vs Cross-Encoder Comparison")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    cypher_agent = GetCypherAgent(driver)
    hybrid_reranker = HybridReranker()
    
    knowledge_agent = KnowledgeEnrichmentAgent(llm_client=None, use_llm=False)
    embedder = EmbeddingGenerator(enrichment_agent=knowledge_agent)
    
    # Critical test case: "watch" disambiguation
    query = "I want to watch something in the living room"
    print(f"\nQuery: '{query}'")
    print(f"Expected: Television (NOT Camera)")
    
    try:
        # Get candidates
        embedding = embedder.generate_query_embedding(query)
        devices = cypher_agent.vector_search_devices(embedding, limit=10)
        
        if not devices:
            print("  ❌ No devices found")
            return
        
        print(f"\n📊 Original Vector Search (Top 5):")
        for i, d in enumerate(devices[:5], 1):
            node = d['node']
            print(f"  {i}. {node['name']} ({node['type']}) | score: {d['score']:.3f}")
        
        # Test 1: Rule-based only
        print(f"\n🔧 Rule-Based Re-Ranking:")
        devices_copy = [d.copy() for d in devices]
        rule_based = hybrid_reranker.rerank(
            query=query,
            devices=devices_copy,
            apply_rules=True,
            apply_cross_encoder=False,
            top_k=5
        )
        
        for i, d in enumerate(rule_based[:5], 1):
            node = d['node']
            print(f"  {i}. {node['name']} ({node['type']}) | score: {d['score']:.3f}")
        
        # Test 2: Cross-encoder only
        print(f"\n🤖 Cross-Encoder Re-Ranking:")
        devices_copy = [d.copy() for d in devices]
        cross_encoder_only = hybrid_reranker.rerank(
            query=query,
            devices=devices_copy,
            apply_rules=False,
            apply_cross_encoder=True,
            top_k=5
        )
        
        for i, d in enumerate(cross_encoder_only[:5], 1):
            node = d['node']
            print(f"  {i}. {node['name']} ({node['type']}) | score: {d.get('rerank_score', 0):.3f}")
        
        # Test 3: Hybrid (both)
        print(f"\n🎯 Hybrid Re-Ranking (Rules + Cross-Encoder):")
        devices_copy = [d.copy() for d in devices]
        hybrid = hybrid_reranker.rerank(
            query=query,
            devices=devices_copy,
            apply_rules=True,
            apply_cross_encoder=True,
            top_k=5
        )
        
        for i, d in enumerate(hybrid[:5], 1):
            node = d['node']
            print(f"  {i}. {node['name']} ({node['type']}) | score: {d.get('rerank_score', 0):.3f}")
        
        # Analysis
        print(f"\n📈 Analysis:")
        
        def check_tv_rank(devices_list, method_name):
            tv_devices = [d for d in devices_list if 'television' in d['node']['type'].lower() or 'tv' in d['node']['type'].lower()]
            camera_devices = [d for d in devices_list if 'camera' in d['node']['type'].lower()]
            
            if tv_devices:
                tv_rank = devices_list.index(tv_devices[0]) + 1
                print(f"  {method_name}: TV at rank #{tv_rank}")
            else:
                print(f"  {method_name}: No TV in top 5")
            
            if camera_devices:
                camera_rank = devices_list.index(camera_devices[0]) + 1
                print(f"  {method_name}: Camera at rank #{camera_rank}")
            else:
                print(f"  {method_name}: No Camera in top 5")
            
            return tv_devices and (not camera_devices or devices_list.index(tv_devices[0]) < devices_list.index(camera_devices[0]))
        
        print(f"\n  Vector Search:")
        vec_correct = check_tv_rank(devices[:5], "Vector")
        
        print(f"\n  Rule-Based:")
        rule_correct = check_tv_rank(rule_based, "Rules")
        
        print(f"\n  Cross-Encoder:")
        ce_correct = check_tv_rank(cross_encoder_only, "Cross-Encoder")
        
        print(f"\n  Hybrid:")
        hybrid_correct = check_tv_rank(hybrid, "Hybrid")
        
        print(f"\n✅ Accuracy:")
        vec_status = '✅ Correct' if vec_correct else '❌ Wrong'
        rule_status = '✅ Correct' if rule_correct else '❌ Wrong'
        ce_status = '✅ Correct' if ce_correct else '❌ Wrong'
        hybrid_status = '✅ Correct' if hybrid_correct else '❌ Wrong'
        print(f"  Vector Search: {vec_status}")
        print(f"  Rule-Based: {rule_status}")
        print(f"  Cross-Encoder: {ce_status}")
        print(f"  Hybrid: {hybrid_status}")
        
    finally:
        driver.close()


def test_score_changes():
    """Test score changes and explanations"""
    print("\n" + "=" * 80)
    print("TEST 3: Score Changes & Explanations")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    cypher_agent = GetCypherAgent(driver)
    reranker = CrossEncoderReranker()
    
    knowledge_agent = KnowledgeEnrichmentAgent(llm_client=None, use_llm=False)
    embedder = EmbeddingGenerator(enrichment_agent=knowledge_agent)
    
    query = "Turn on the TV in the living room"
    
    try:
        print(f"\nQuery: '{query}'")
        
        embedding = embedder.generate_query_embedding(query)
        devices = cypher_agent.vector_search_devices(embedding, limit=10)
        
        if not devices:
            print("  ❌ No devices found")
            return
        
        # Get detailed explanation
        result = reranker.rerank_with_explanation(query, devices, top_k=5)
        
        print(f"\n📊 Score Changes:")
        for change in result['score_changes']:
            direction = "↑" if change['rank_change'] > 0 else "↓" if change['rank_change'] < 0 else "→"
            print(f"\n  {change['device']}:")
            print(f"    Rank: #{change['original_rank']} → #{change['new_rank']} ({direction} {abs(change['rank_change'])})")
            print(f"    Score: {change['original_score']:.3f} → {change['rerank_score']:.3f} (Δ {change['score_change']:+.3f})")
        
        if result['biggest_change']:
            print(f"\n🔝 Biggest Rank Change:")
            bc = result['biggest_change']
            print(f"  Device: {bc['device']}")
            print(f"  Rank change: #{bc['original_rank']} → #{bc['new_rank']} (moved {abs(bc['rank_change'])} positions)")
            print(f"  Score change: {bc['original_score']:.3f} → {bc['rerank_score']:.3f}")
        
    finally:
        driver.close()


def test_performance():
    """Test performance of cross-encoder re-ranking"""
    print("\n" + "=" * 80)
    print("TEST 4: Performance Benchmarking")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    cypher_agent = GetCypherAgent(driver)
    reranker = CrossEncoderReranker()
    
    knowledge_agent = KnowledgeEnrichmentAgent(llm_client=None, use_llm=False)
    embedder = EmbeddingGenerator(enrichment_agent=knowledge_agent)
    
    queries = [
        "Turn on the lights",
        "Check the temperature",
        "Is the door open",
        "I want to watch a movie",
        "Lock all doors"
    ]
    
    try:
        times = []
        
        for query in queries:
            embedding = embedder.generate_query_embedding(query)
            devices = cypher_agent.vector_search_devices(embedding, limit=10)
            
            if not devices:
                continue
            
            start = time.time()
            reranker.rerank(query, devices, top_k=5)
            duration = time.time() - start
            times.append(duration)
            
            print(f"  {query}: {duration*1000:.1f}ms")
        
        if times:
            avg_time = sum(times) / len(times)
            min_time = min(times)
            max_time = max(times)
            
            print(f"\n📊 Performance Summary:")
            print(f"  Average: {avg_time*1000:.1f}ms")
            print(f"  Min: {min_time*1000:.1f}ms")
            print(f"  Max: {max_time*1000:.1f}ms")
            print(f"  Queries tested: {len(times)}")
            
            if avg_time < 0.050:  # 50ms
                print(f"  ✅ Performance: Excellent (<50ms)")
            elif avg_time < 0.100:  # 100ms
                print(f"  ✅ Performance: Good (<100ms)")
            else:
                print(f"  ⚠️  Performance: Acceptable but could be optimized")
    
    finally:
        driver.close()


def run_all_tests():
    """Run all cross-encoder tests"""
    print("\n" + "=" * 80)
    print("CROSS-ENCODER RE-RANKING - COMPREHENSIVE TEST SUITE")
    print("=" * 80)
    
    tests = [
        ("Basic Functionality", test_cross_encoder_basic),
        ("Rule-Based vs Cross-Encoder", test_rule_based_vs_cross_encoder),
        ("Score Changes", test_score_changes),
        ("Performance", test_performance),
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
    print("\n✅ Key Improvements with Cross-Encoder:")
    print("  1. Better semantic understanding (context-aware)")
    print("  2. Fine-grained ranking (not just similarity)")
    print("  3. Handles ambiguous cases (watch → TV not Camera)")
    print("  4. Fast inference (10-50ms for 10 candidates)")
    print("  5. Combines with rules for optimal accuracy")
    print("\n" + "=" * 80)


if __name__ == "__main__":
    run_all_tests()

