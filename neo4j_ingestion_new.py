"""
Neo4j Knowledge Graph Ingestion Pipeline - Refactored
Uses catalog-based enrichment (no LLM calls during ingestion)
"""
from neo4j import GraphDatabase
from typing import Dict
import logging
import time

# Import new parsers
from parsers import CatalogParser, HouseContextParser, DataMerger

# Import enrichment modules
from enrichment import CapabilityExtractor, CommandExtractor, ScenarioGenerator

# Import graph builders
from graph_builder import (
    NODE_SCHEMAS, RELATIONSHIP_SCHEMAS, VECTOR_INDEX_CONFIG,
    NodeBuilder, RelationshipBuilder, EmbeddingGenerator
)

logger = logging.getLogger(__name__)


class Neo4jIngestionPipeline:
    """Main ingestion pipeline for Knowledge Graph construction"""
    
    def __init__(self, uri: str, user: str, password: str):
        """
        Initialize Neo4j connection and components
        
        Args:
            uri: Neo4j connection URI
            user: Neo4j username
            password: Neo4j password
        """
        logger.info(f"Connecting to Neo4j at {uri}")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        
        # Initialize components (no LLM needed!)
        self.embedding_gen = EmbeddingGenerator()
        self.node_builder = NodeBuilder(self.driver, self.embedding_gen)
        self.relationship_builder = RelationshipBuilder(self.driver)
        
        # Verify connection
        self._verify_connection()
    
    def _verify_connection(self):
        """Verify Neo4j connection"""
        try:
            with self.driver.session() as session:
                result = session.run("RETURN 1 as test")
                result.single()
                logger.info("Neo4j connection verified")
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {e}")
            raise
    
    def close(self):
        """Close Neo4j connection"""
        self.driver.close()
        logger.info("Neo4j connection closed")
    
    def run_full_ingestion(self, house_context_path: str, catalog_path: str):
        """
        Complete ingestion from both data sources
        
        Args:
            house_context_path: Path to House Context.txt (topology)
            catalog_path: Path to smart_home_device_catalog.json (enrichment)
        """
        start_time = time.time()
        
        logger.info("=" * 70)
        logger.info("Starting Knowledge Graph Ingestion Pipeline")
        logger.info("=" * 70)
        
        # ================================================================
        # PHASE 1: Data Parsing & Merging
        # ================================================================
        logger.info("=== PHASE 1: Parsing & Merging Data ===")
        phase_start = time.time()
        
        # Parse topology
        logger.info(f"Parsing topology from: {house_context_path}")
        topology_parser = HouseContextParser(house_context_path)
        topology = topology_parser.parse()
        logger.info(f"  ✓ Parsed {len(topology['rooms'])} rooms, {len(topology['devices'])} devices")
        
        # Parse catalog
        logger.info(f"Parsing catalog from: {catalog_path}")
        catalog_parser = CatalogParser(catalog_path)
        catalog = catalog_parser.parse()
        logger.info(f"  ✓ Parsed catalog with {len(catalog_parser.devices_by_id)} device definitions")
        
        # Merge topology + catalog
        logger.info("Merging topology with catalog enrichment...")
        merger = DataMerger(topology, catalog_parser)
        merged_data = merger.merge()
        logger.info(f"  ✓ Merged data ready")
        
        logger.info(f"Phase 1 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # PHASE 2: Entity Extraction
        # ================================================================
        logger.info("\n=== PHASE 2: Extracting Entities ===")
        phase_start = time.time()
        
        # Extract capabilities
        logger.info("Extracting capabilities...")
        cap_extractor = CapabilityExtractor()
        capabilities = cap_extractor.extract_from_catalog(catalog_parser)
        logger.info(f"  ✓ Extracted {len(capabilities)} capabilities")
        
        # Extract commands
        logger.info("Extracting commands...")
        cmd_extractor = CommandExtractor()
        commands = cmd_extractor.extract_from_catalog(catalog_parser)
        logger.info(f"  ✓ Extracted {len(commands)} commands")
        
        # Generate scenarios
        logger.info("Generating scenarios...")
        scenario_gen = ScenarioGenerator()
        scenarios = scenario_gen.generate_scenarios(merged_data['devices'], capabilities)
        logger.info(f"  ✓ Generated {len(scenarios)} scenarios")
        
        logger.info(f"Phase 2 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # PHASE 3: Database Preparation
        # ================================================================
        logger.info("\n=== PHASE 3: Preparing Database ===")
        phase_start = time.time()
        
        logger.info("Clearing existing data...")
        self.clear_database()
        
        logger.info("Creating indexes...")
        self.create_all_indexes()
        
        logger.info(f"Phase 3 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # PHASE 4: Node Creation
        # ================================================================
        logger.info("\n=== PHASE 4: Creating Nodes ===")
        phase_start = time.time()
        
        # Create nodes in order (dependencies matter!)
        self.node_builder.create_home_node(merged_data['home'])
        self.node_builder.create_room_nodes(merged_data['rooms'], merged_data['devices'])
        self.node_builder.create_capability_nodes(capabilities)
        self.node_builder.create_command_nodes(commands)
        self.node_builder.create_device_nodes(merged_data['devices'])
        self.node_builder.create_scenario_nodes(scenarios)
        
        logger.info(f"Phase 4 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # PHASE 5: Relationship Creation
        # ================================================================
        logger.info("\n=== PHASE 5: Creating Relationships ===")
        phase_start = time.time()
        
        self.relationship_builder.create_all_relationships(
            merged_data, commands, scenarios
        )
        
        logger.info(f"Phase 5 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # PHASE 6: Validation
        # ================================================================
        logger.info("\n=== PHASE 6: Validating Graph ===")
        phase_start = time.time()
        
        stats = self.validate_and_get_statistics()
        logger.info("Graph Statistics:")
        for key, value in stats.items():
            logger.info(f"  {key}: {value}")
        
        logger.info(f"Phase 6 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # PHASE 7: Optional Optimizations
        # ================================================================
        logger.info("\n=== PHASE 7: Computing Similarities (Optional) ===")
        phase_start = time.time()
        
        try:
            self.relationship_builder.create_similarity_relationships(threshold=0.85)
        except Exception as e:
            logger.warning(f"Similarity computation failed (may need GDS plugin): {e}")
        
        logger.info(f"Phase 7 completed in {time.time() - phase_start:.2f}s")
        
        # ================================================================
        # Complete
        # ================================================================
        total_time = time.time() - start_time
        logger.info("=" * 70)
        logger.info(f"Knowledge Graph Ingestion Complete in {total_time:.2f}s")
        logger.info("=" * 70)
    
    def clear_database(self):
        """Clear existing data (for research/testing)"""
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
        logger.info("Database cleared")
    
    def create_all_indexes(self):
        """Create all indexes from schema definition"""
        # Create vector indexes
        for node_type, schema in NODE_SCHEMAS.items():
            if 'vector_index' in schema:
                self._create_vector_index(node_type, schema['vector_index'])
            
            # Create property indexes
            for prop in schema.get('indexes', []):
                self._create_property_index(node_type, prop)
        
        logger.info("All indexes created")
    
    def _create_vector_index(self, node_type: str, index_name: str):
        """Create a vector index for similarity search"""
        query = f"""
        CREATE VECTOR INDEX {index_name} IF NOT EXISTS
        FOR (n:{node_type})
        ON n.embedding
        OPTIONS {{indexConfig: {{
            `vector.dimensions`: {VECTOR_INDEX_CONFIG['dimensions']},
            `vector.similarity_function`: '{VECTOR_INDEX_CONFIG['similarity_function']}'
        }}}}
        """
        
        with self.driver.session() as session:
            session.run(query)
        logger.info(f"  ✓ Vector index: {index_name}")
    
    def _create_property_index(self, node_type: str, property_name: str):
        """Create a property index for lookups"""
        index_name = f"{node_type.lower()}_{property_name}_idx"
        query = f"""
        CREATE INDEX {index_name} IF NOT EXISTS
        FOR (n:{node_type})
        ON (n.{property_name})
        """
        
        with self.driver.session() as session:
            session.run(query)
    
    def validate_and_get_statistics(self) -> Dict:
        """Validate graph integrity and return statistics"""
        with self.driver.session() as session:
            # Count nodes
            nodes = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(n) as count
            """)
            node_counts = {record['label']: record['count'] for record in nodes}
            
            # Count relationships
            rels = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as type, count(r) as count
            """)
            rel_counts = {record['type']: record['count'] for record in rels}
            
            # Check for orphaned devices (devices without capabilities)
            orphaned = session.run("""
                MATCH (d:Device)
                WHERE NOT (d)-[:HAS_CAPABILITY]->()
                RETURN count(d) as count
            """).single()['count']
            
            stats = {
                **{f"Nodes_{k}": v for k, v in node_counts.items()},
                **{f"Relationships_{k}": v for k, v in rel_counts.items()},
                "Orphaned_Devices": orphaned
            }
            
            return stats
    
    def get_graph_statistics(self) -> Dict:
        """Get detailed graph statistics"""
        return self.validate_and_get_statistics()

