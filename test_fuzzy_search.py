"""
Test script for Lucene fuzzy search implementation
Tests typo tolerance, relevance scoring, and hybrid search
"""
from neo4j import GraphDatabase
import config
import logging
from agents.get_cypher_agent import GetCypherAgent

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def test_fuzzy_capability_search():
    """Test fuzzy capability search with typos"""
    print("\n" + "=" * 80)
    print("TEST 1: Fuzzy Capability Search (Typo Tolerance)")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    agent = GetCypherAgent(driver)
    
    test_cases = [
        ("temperature", "Exact match"),
        ("temprature", "1 typo"),
        ("temparture", "2 typos"),
        ("lightin", "Missing 'g'"),
        ("lockng", "Extra 'n'"),
    ]
    
    try:
        for query, description in test_cases:
            print(f"\nQuery: '{query}' ({description})")
            results = agent.devices_for_capability(query, room=None)
            
            if results:
                print(f"  ✅ Found {len(results)} device(s):")
                for r in results[:3]:  # Show top 3
                    print(f"    - {r['device_name']} | capability: {r['matched_capability']} | score: {r.get('relevance_score', 'N/A'):.3f}")
            else:
                print(f"  ❌ No matches found")
    finally:
        driver.close()


def test_fuzzy_room_search():
    """Test fuzzy room search"""
    print("\n" + "=" * 80)
    print("TEST 2: Fuzzy Room Search")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    agent = GetCypherAgent(driver)
    
    test_cases = [
        ("Garage", "Exact match"),
        ("garag", "Missing 'e'"),
        ("garrage", "Extra 'r'"),
        ("bedroom", "Lowercase variant"),
        ("bedrrom", "Typo in bedroom"),
    ]
    
    try:
        for query, description in test_cases:
            print(f"\nQuery: '{query}' ({description})")
            result = agent.fuzzy_search_room(query)
            
            if result:
                print(f"  ✅ Matched: {result}")
            else:
                print(f"  ❌ No match found")
    finally:
        driver.close()


def test_fuzzy_device_search():
    """Test fuzzy device search"""
    print("\n" + "=" * 80)
    print("TEST 3: Fuzzy Device Search")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    agent = GetCypherAgent(driver)
    
    test_cases = [
        ("smart light", "Exact match"),
        ("smar ligt", "Multiple typos"),
        ("camera", "Exact device type"),
        ("camra", "Typo in camera"),
    ]
    
    try:
        for query, description in test_cases:
            print(f"\nQuery: '{query}' ({description})")
            results = agent.fuzzy_search_devices(query)
            
            if results:
                print(f"  ✅ Found {len(results)} device(s):")
                for r in results[:3]:
                    print(f"    - {r['device_name']} ({r['device_type']}) | score: {r['relevance_score']:.3f}")
            else:
                print(f"  ❌ No matches found")
    finally:
        driver.close()


def test_hybrid_search():
    """Test hybrid search (full-text + vector embeddings)"""
    print("\n" + "=" * 80)
    print("TEST 4: Hybrid Search (Full-Text + Vector)")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    agent = GetCypherAgent(driver)
    
    # Generate a simple embedding (normally from embedding_generator)
    # For testing, we'll use vector search to get a real embedding
    try:
        # Get embedding from a known device
        with driver.session() as session:
            result = session.run("""
                MATCH (d:Device)
                WHERE d.embedding IS NOT NULL
                RETURN d.embedding AS embedding, d.name AS name
                LIMIT 1
            """)
            record = result.single()
            
            if record:
                test_embedding = record["embedding"]
                device_name = record["name"]
                
                print(f"\nUsing embedding from device: {device_name}")
                print(f"Testing hybrid search with query: '{device_name}'")
                
                results = agent.hybrid_search_devices(
                    query_text=device_name,
                    embedding=test_embedding,
                    text_weight=0.5,
                    vector_weight=0.5,
                    limit=5
                )
                
                if results:
                    print(f"\n✅ Found {len(results)} device(s) via hybrid search:")
                    for r in results:
                        print(f"    - {r['device_name']}")
                        print(f"      Combined score: {r['score']:.3f} (text: {r['text_score']:.3f}, vector: {r['vector_score']:.3f})")
                else:
                    print("  ❌ No results from hybrid search")
            else:
                print("  ⚠️  No devices with embeddings found")
                
    finally:
        driver.close()


def test_relevance_scoring():
    """Test relevance scoring with different query types"""
    print("\n" + "=" * 80)
    print("TEST 5: Relevance Scoring")
    print("=" * 80)
    
    driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))
    
    try:
        with driver.session() as session:
            # Test with various Lucene query syntaxes
            test_queries = [
                ("temperature", "Exact term"),
                ("temperature~1", "Fuzzy ~1"),
                ("temperature~2", "Fuzzy ~2"),
                ("temp*", "Wildcard"),
                ("temperature control", "Multi-term"),
            ]
            
            for query, description in test_queries:
                print(f"\nQuery: '{query}' ({description})")
                
                cypher = """
                CALL db.index.fulltext.queryNodes('capability_fulltext', $query) 
                YIELD node, score
                RETURN node.name AS name, score
                ORDER BY score DESC
                LIMIT 3
                """
                
                result = session.run(cypher, {"query": query})
                records = list(result)
                
                if records:
                    print(f"  ✅ Found {len(records)} result(s):")
                    for r in records:
                        print(f"    - {r['name']}: score={r['score']:.3f}")
                else:
                    print(f"  ❌ No results")
    finally:
        driver.close()


def run_all_tests():
    """Run all fuzzy search tests"""
    print("\n" + "=" * 80)
    print("LUCENE FUZZY SEARCH - COMPREHENSIVE TEST SUITE")
    print("=" * 80)
    
    tests = [
        test_fuzzy_capability_search,
        test_fuzzy_room_search,
        test_fuzzy_device_search,
        test_hybrid_search,
        test_relevance_scoring,
    ]
    
    for test_func in tests:
        try:
            test_func()
        except Exception as e:
            print(f"\n❌ TEST FAILED: {e}")
            import traceback
            traceback.print_exc()
    
    print("\n" + "=" * 80)
    print("TEST SUITE COMPLETE")
    print("=" * 80)
    print("\n✅ Lucene Fuzzy Search Features:")
    print("  1. Typo tolerance with edit distance (~1, ~2)")
    print("  2. Relevance scoring (0.0-1.0)")
    print("  3. Tokenization and word boundary matching")
    print("  4. Wildcard searches (temp*)")
    print("  5. Multi-term queries")
    print("  6. Hybrid search (full-text + vector embeddings)")
    print("  7. Room fuzzy matching")
    print("  8. Capability fuzzy matching")
    print("  9. Device fuzzy matching")
    print("\n" + "=" * 80)


if __name__ == "__main__":
    run_all_tests()

