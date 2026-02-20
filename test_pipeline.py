"""
Test script to verify individual components before full ingestion
"""
import logging
from parser import HouseContextParser
from embedding_generator import EmbeddingGenerator
from capability_mapper import CapabilityMapper
import numpy as np

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def test_parser():
    """Test the parser component"""
    logger.info("\n" + "="*70)
    logger.info("Testing Parser")
    logger.info("="*70)
    
    parser = HouseContextParser("House Context.txt")
    data = parser.parse()
    
    stats = parser.get_statistics()
    logger.info(f"✓ Parsed {stats['total_rooms']} rooms")
    logger.info(f"✓ Parsed {stats['total_devices']} devices")
    logger.info(f"✓ Found {stats['unique_device_types']} device types")
    
    # Show sample devices
    logger.info("\nSample devices:")
    for device in data['devices'][:3]:
        logger.info(f"  - {device['id']}: {device['name']} ({device['type']}) in {device['room_name']}")
    
    return data


def test_embeddings(data):
    """Test the embedding generator"""
    logger.info("\n" + "="*70)
    logger.info("Testing Embedding Generator")
    logger.info("="*70)
    
    generator = EmbeddingGenerator()
    logger.info(f"✓ Model loaded: {generator.embedding_dim} dimensions")
    
    # Test device embedding
    test_device = data['devices'][0]
    embedding = generator.generate_device_embedding(test_device)
    logger.info(f"✓ Device embedding generated: {len(embedding)} dims")
    logger.info(f"  Normalized: {np.linalg.norm(embedding):.6f} (should be ~1.0)")
    
    # Test room embedding
    test_room = data['rooms'][0]
    room_embedding = generator.generate_room_embedding(test_room)
    logger.info(f"✓ Room embedding generated: {len(room_embedding)} dims")
    
    # Test capability embedding
    cap_embedding = generator.generate_capability_embedding("cooling")
    logger.info(f"✓ Capability embedding generated: {len(cap_embedding)} dims")
    
    # Test similarity
    query1 = "turn off the AC in bedroom"
    query2 = "turn on the light in kitchen"
    
    query1_emb = generator.generate_query_embedding(query1)
    query2_emb = generator.generate_query_embedding(query2)
    device_emb = embedding
    
    sim1 = np.dot(query1_emb, device_emb)
    sim2 = np.dot(query2_emb, device_emb)
    
    logger.info(f"\n✓ Similarity Test:")
    logger.info(f"  Device: {test_device['name']} ({test_device['type']}) in {test_device['room_name']}")
    logger.info(f"  Query 1: '{query1}' → Similarity: {sim1:.4f}")
    logger.info(f"  Query 2: '{query2}' → Similarity: {sim2:.4f}")
    
    if test_device['type'] in ['AirConditioner', 'Thermostat'] and 'Bed' in test_device['room_name']:
        if sim1 > sim2:
            logger.info("  ✓ Correct: Query 1 has higher similarity (as expected)")
        else:
            logger.warning("  ⚠ Unexpected: Query 2 has higher similarity")


def test_capability_mapper():
    """Test the capability mapper"""
    logger.info("\n" + "="*70)
    logger.info("Testing Capability Mapper")
    logger.info("="*70)
    
    # Test device capabilities
    ac_caps = CapabilityMapper.get_capabilities_for_device('AirConditioner')
    logger.info(f"✓ AirConditioner capabilities: {ac_caps}")
    
    # Test synonyms
    ac_synonyms = CapabilityMapper.get_type_synonyms('AirConditioner')
    logger.info(f"✓ AirConditioner synonyms: {ac_synonyms[:5]}...")
    
    # Test room aliases
    bedroom_aliases = CapabilityMapper.get_room_aliases('Bed Room')
    logger.info(f"✓ Bed Room aliases: {bedroom_aliases}")
    
    # Test scenarios
    scenarios = CapabilityMapper.get_all_scenarios()
    logger.info(f"✓ Loaded {len(scenarios)} scenarios")
    for scenario in scenarios[:3]:
        logger.info(f"  - {scenario['name']}: {len(scenario['actions'])} actions")
    
    # Test all capabilities
    all_caps = CapabilityMapper.get_all_unique_capabilities()
    logger.info(f"✓ Total unique capabilities: {len(all_caps)}")


def main():
    """Run all tests"""
    logger.info("="*70)
    logger.info("Knowledge Graph Pipeline Component Tests")
    logger.info("="*70)
    
    try:
        # Test 1: Parser
        data = test_parser()
        
        # Test 2: Capability Mapper
        test_capability_mapper()
        
        # Test 3: Embeddings
        test_embeddings(data)
        
        logger.info("\n" + "="*70)
        logger.info("✓ All Tests Passed!")
        logger.info("="*70)
        logger.info("\nYou can now run the full ingestion:")
        logger.info("  python main.py")
        
    except Exception as e:
        logger.error("\n" + "="*70)
        logger.error("✗ Tests Failed!")
        logger.error("="*70)
        logger.error(f"Error: {str(e)}", exc_info=True)
        return 1
    
    return 0


if __name__ == "__main__":
    import sys
    sys.exit(main())

