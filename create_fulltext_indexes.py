"""
Create Lucene full-text indexes for fuzzy search capabilities
Run this once to set up the indexes in Neo4j
"""
from neo4j import GraphDatabase
import config
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def create_fulltext_indexes():
    """Create all full-text indexes for fuzzy search"""
    
    driver = GraphDatabase.driver(
        config.NEO4J_URI,
        auth=(config.NEO4J_USER, config.NEO4J_PASSWORD)
    )
    
    indexes = [
        {
            "name": "device_fulltext",
            "labels": ["Device"],
            "properties": ["name", "type", "room_name"],
            "description": "Fuzzy search on device names, types, and rooms"
        },
        {
            "name": "capability_fulltext",
            "labels": ["Capability"],
            "properties": ["name", "description"],
            "description": "Fuzzy search on capability names and descriptions"
        },
        {
            "name": "command_fulltext",
            "labels": ["Command"],
            "properties": ["name", "description"],
            "description": "Fuzzy search on command names and descriptions"
        },
        {
            "name": "scenario_fulltext",
            "labels": ["Scenario"],
            "properties": ["name", "description"],
            "description": "Fuzzy search on scenario names and descriptions"
        },
        {
            "name": "room_fulltext",
            "labels": ["Room"],
            "properties": ["name"],
            "description": "Fuzzy search on room names"
        }
    ]
    
    try:
        with driver.session() as session:
            logger.info("Creating full-text indexes in Neo4j...")
            
            for index in indexes:
                logger.info(f"Creating index: {index['name']}")
                logger.info(f"  Description: {index['description']}")
                
                # Build the query
                label = index['labels'][0]
                props = ", ".join([f"n.{prop}" for prop in index['properties']])
                
                query = f"""
                CREATE FULLTEXT INDEX {index['name']} IF NOT EXISTS
                FOR (n:{label}) 
                ON EACH [{props}]
                """
                
                try:
                    session.run(query)
                    logger.info(f"  ✅ Successfully created: {index['name']}")
                except Exception as e:
                    logger.warning(f"  ⚠️  Index {index['name']} may already exist: {e}")
            
            logger.info("\n" + "=" * 80)
            logger.info("Full-text index creation complete!")
            logger.info("=" * 80)
            
            # Verify indexes
            logger.info("\nVerifying indexes...")
            result = session.run("SHOW INDEXES WHERE type = 'FULLTEXT'")
            fulltext_indexes = list(result)
            
            logger.info(f"Found {len(fulltext_indexes)} full-text indexes:")
            for idx in fulltext_indexes:
                logger.info(f"  - {idx.get('name')}: {idx.get('labelsOrTypes')} on {idx.get('properties')}")
            
            # Test a sample query
            logger.info("\nTesting full-text search with typo...")
            test_query = """
            CALL db.index.fulltext.queryNodes('capability_fulltext', 'temprature~1') 
            YIELD node, score
            RETURN node.name AS name, score
            ORDER BY score DESC
            LIMIT 3
            """
            result = session.run(test_query)
            results = list(result)
            
            if results:
                logger.info("✅ Full-text search is working!")
                logger.info("Test query: 'temprature~1' (with typo)")
                for r in results:
                    logger.info(f"  - {r.get('name')}: score={r.get('score'):.3f}")
            else:
                logger.warning("⚠️  Test query returned no results (may be expected if no temperature capability exists)")
                
    except Exception as e:
        logger.error(f"❌ Error creating indexes: {e}")
        import traceback
        traceback.print_exc()
    finally:
        driver.close()


if __name__ == "__main__":
    create_fulltext_indexes()

