"""
Neo4j Knowledge Graph Ingestion Pipeline
Creates nodes, relationships, and vector indexes
Uses Gemini LLM for intelligent relationship creation
"""
from neo4j import GraphDatabase
from typing import List, Dict, Any
import logging
import time
from embedding_generator import EmbeddingGenerator
from agents.knowledge_enrichment_agent import KnowledgeEnrichmentAgent
from agents.llm_client import create_llm_client
import google.generativeai as genai
import json

logger = logging.getLogger(__name__)


class Neo4jIngestionPipeline:
    """Main ingestion pipeline for Knowledge Graph construction"""
    
    def __init__(self, uri: str, user: str, password: str, gemini_api_key: str = None):
        """
        Initialize Neo4j connection and embedding generator
        
        Args:
            uri: Neo4j connection URI
            user: Neo4j username
            password: Neo4j password
            gemini_api_key: Optional Gemini API key for LLM-assisted ingestion
        """
        logger.info(f"Connecting to Neo4j at {uri}")
        self.driver = GraphDatabase.driver(uri, auth=(user, password))
        self.llm_client = create_llm_client(gemini_api_key) if gemini_api_key else None
        self.knowledge_agent = KnowledgeEnrichmentAgent(
            llm_client=self.llm_client,
            use_llm=bool(self.llm_client),
        )
        self.embedding_gen = EmbeddingGenerator(enrichment_agent=self.knowledge_agent)
        
        # Initialize Gemini if API key provided
        self.gemini_model = None
        if gemini_api_key:
            try:
                genai.configure(api_key=gemini_api_key)
                self.gemini_model = genai.GenerativeModel('gemini-2.0-flash-exp')
                logger.info("Gemini LLM initialized successfully")
            except Exception as e:
                logger.warning(f"Failed to initialize Gemini: {e}")
        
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
    
    def clear_database(self):
        """Clear existing data (for research/testing)"""
        logger.warning("Clearing all data from database...")
        with self.driver.session() as session:
            session.run("MATCH (n) DETACH DELETE n")
            logger.info("Database cleared")
    
    def create_vector_indexes(self):
        """Create vector indexes for similarity search"""
        logger.info("Creating vector indexes...")
        
        indexes = [
            ("device_embeddings", "Device", "embedding"),
            ("room_embeddings", "Room", "embedding"),
            ("capability_embeddings", "Capability", "embedding"),
            ("scenario_embeddings", "Scenario", "embedding")
        ]
        
        with self.driver.session() as session:
            for index_name, label, property_name in indexes:
                try:
                    query = f"""
                    CREATE VECTOR INDEX {index_name} IF NOT EXISTS
                    FOR (n:{label})
                    ON n.{property_name}
                    OPTIONS {{indexConfig: {{
                        `vector.dimensions`: 384,
                        `vector.similarity_function`: 'cosine'
                    }}}}
                    """
                    session.run(query)
                    logger.info(f"Created vector index: {index_name}")
                except Exception as e:
                    logger.warning(f"Index {index_name} may already exist: {e}")
            
            # Create regular indexes for lookups
            session.run("CREATE INDEX device_id_idx IF NOT EXISTS FOR (d:Device) ON (d.id)")
            session.run("CREATE INDEX room_id_idx IF NOT EXISTS FOR (r:Room) ON (r.id)")
            logger.info("Created lookup indexes")
    
    def ingest_rooms(self, rooms: List[Dict]):
        """
        Ingest Room nodes with embeddings
        
        Args:
            rooms: List of room dictionaries
        """
        logger.info(f"Ingesting {len(rooms)} rooms...")
        start_time = time.time()
        
        with self.driver.session() as session:
            for room in rooms:
                embedding = self.embedding_gen.generate_room_embedding(room)
                
                session.run("""
                    CREATE (r:Room {
                        id: $id,
                        name: $name,
                        aliases: $aliases,
                        activities: $activities,
                        embedding: $embedding,
                        device_count: $device_count
                    })
                """,
                    id=room['id'],
                    name=room['name'],
                    aliases=room.get('aliases', [room['name']]),
                    activities=room.get('activities', 'general activities'),
                    embedding=embedding,
                    device_count=len(room['devices'])
                )
        
        elapsed = time.time() - start_time
        logger.info(f"Ingested {len(rooms)} rooms in {elapsed:.2f}s")
    
    def ingest_devices(self, devices: List[Dict]):
        """
        Ingest Device nodes with embeddings
        
        Args:
            devices: List of device dictionaries
        """
        logger.info(f"Ingesting {len(devices)} devices...")
        start_time = time.time()
        
        with self.driver.session() as session:
            for i, device in enumerate(devices):
                embedding = self.embedding_gen.generate_device_embedding(device)
                
                session.run("""
                    CREATE (d:Device {
                        id: $id,
                        name: $name,
                        type: $type,
                        status: $status,
                        room_id: $room_id,
                        room_name: $room_name,
                        embedding: $embedding
                    })
                """,
                    id=device['id'],
                    name=device['name'],
                    type=device['type'],
                    status=device['status'],
                    room_id=device['room_id'],
                    room_name=device['room_name'],
                    embedding=embedding
                )
                
                if (i + 1) % 10 == 0:
                    logger.debug(f"Progress: {i + 1}/{len(devices)} devices ingested")
        
        elapsed = time.time() - start_time
        logger.info(f"Ingested {len(devices)} devices in {elapsed:.2f}s")
    
    def ingest_capabilities(self):
        """Ingest Capability nodes with embeddings"""
        all_capabilities = self.knowledge_agent.list_known_capabilities()
        logger.info(f"Ingesting {len(all_capabilities)} capabilities...")
        start_time = time.time()
        
        with self.driver.session() as session:
            for capability in all_capabilities:
                embedding = self.embedding_gen.generate_capability_embedding(capability)
                
                session.run("""
                    CREATE (c:Capability {
                        name: $name,
                        embedding: $embedding
                    })
                """,
                    name=capability,
                    embedding=embedding
                )
        
        elapsed = time.time() - start_time
        logger.info(f"Ingested {len(all_capabilities)} capabilities in {elapsed:.2f}s")
    
    def ingest_scenarios(self):
        """Ingest Scenario nodes with embeddings"""
        scenarios = self.knowledge_agent.get_scenarios()
        logger.info(f"Ingesting {len(scenarios)} scenarios...")
        start_time = time.time()
        
        with self.driver.session() as session:
            for scenario in scenarios:
                embedding = self.embedding_gen.generate_scenario_embedding(scenario)
                
                session.run("""
                    CREATE (s:Scenario {
                        name: $name,
                        keywords: $keywords,
                        room_types: $room_types,
                        description: $description,
                        embedding: $embedding
                    })
                """,
                    name=scenario['name'],
                    keywords=scenario['keywords'],
                    room_types=scenario['room_types'],
                    description=scenario['description'],
                    embedding=embedding
                )
        
        elapsed = time.time() - start_time
        logger.info(f"Ingested {len(scenarios)} scenarios in {elapsed:.2f}s")
    
    def create_device_room_relationships(self, devices: List[Dict]):
        """
        Create (Device)-[:IN_ROOM]->(Room) relationships
        
        Args:
            devices: List of device dictionaries
        """
        logger.info("Creating Device-Room relationships...")
        start_time = time.time()
        
        with self.driver.session() as session:
            for device in devices:
                session.run("""
                    MATCH (d:Device {id: $device_id})
                    MATCH (r:Room {id: $room_id})
                    CREATE (d)-[:IN_ROOM]->(r)
                """,
                    device_id=device['id'],
                    room_id=device['room_id']
                )
        
        elapsed = time.time() - start_time
        logger.info(f"Created {len(devices)} IN_ROOM relationships in {elapsed:.2f}s")
    
    def create_device_capability_relationships(self, devices: List[Dict]):
        """
        Create (Device)-[:HAS_CAPABILITY]->(Capability) relationships
        
        Args:
            devices: List of device dictionaries
        """
        logger.info("Creating Device-Capability relationships...")
        start_time = time.time()
        relationship_count = 0
        
        with self.driver.session() as session:
            for device in devices:
                capabilities = device.get('capabilities') or []
                if not capabilities:
                    enrichment = device.get('enrichment') or self.knowledge_agent.enrich_device(device)
                    capabilities = enrichment.get('capabilities', [])
                for capability in capabilities:
                    session.run("""
                        MATCH (d:Device {id: $device_id})
                        MATCH (c:Capability {name: $capability})
                        CREATE (d)-[:HAS_CAPABILITY]->(c)
                    """,
                        device_id=device['id'],
                        capability=capability
                    )
                    relationship_count += 1
        
        elapsed = time.time() - start_time
        logger.info(f"Created {relationship_count} HAS_CAPABILITY relationships in {elapsed:.2f}s")
    
    def create_scenario_device_relationships(self, devices: List[Dict]):
        """
        Create (Scenario)-[:REQUIRES {action, priority, reasoning}]->(Device) relationships
        
        Args:
            devices: List of device dictionaries
        """
        logger.info("Creating Scenario-Device relationships...")
        start_time = time.time()
        relationship_count = 0
        
        scenarios = self.knowledge_agent.get_scenarios()
        
        with self.driver.session() as session:
            for scenario in scenarios:
                for action in scenario['actions']:
                    # Match devices of the specified type
                    if scenario['room_types'][0] == 'all':
                        # Apply to all devices of this type
                        result = session.run("""
                            MATCH (s:Scenario {name: $scenario_name})
                            MATCH (d:Device {type: $device_type})
                            CREATE (s)-[:REQUIRES {
                                action: $action,
                                priority: $priority,
                                reasoning: $reasoning
                            }]->(d)
                            RETURN count(*) as count
                        """,
                            scenario_name=scenario['name'],
                            device_type=action['device_type'],
                            action=action['action'],
                            priority=action['priority'],
                            reasoning=action['reasoning']
                        )
                    else:
                        # Apply only to devices in specified rooms
                        result = session.run("""
                            MATCH (s:Scenario {name: $scenario_name})
                            MATCH (d:Device {type: $device_type})
                            WHERE d.room_name IN $room_types
                            CREATE (s)-[:REQUIRES {
                                action: $action,
                                priority: $priority,
                                reasoning: $reasoning
                            }]->(d)
                            RETURN count(*) as count
                        """,
                            scenario_name=scenario['name'],
                            device_type=action['device_type'],
                            room_types=scenario['room_types'],
                            action=action['action'],
                            priority=action['priority'],
                            reasoning=action['reasoning']
                        )
                    
                    count = result.single()['count']
                    relationship_count += count
        
        elapsed = time.time() - start_time
        logger.info(f"Created {relationship_count} REQUIRES relationships in {elapsed:.2f}s")
    
    def use_llm_for_additional_relationships(self):
        """
        Use Gemini LLM to identify and create additional intelligent relationships
        """
        if not self.gemini_model:
            logger.info("Gemini LLM not available, skipping LLM-based relationship creation")
            return
        
        logger.info("Using Gemini LLM to identify additional relationships...")
        
        # Get current graph structure
        with self.driver.session() as session:
            result = session.run("""
                MATCH (d:Device)-[:IN_ROOM]->(r:Room)
                RETURN d.id as device_id, d.name as device_name, d.type as device_type, 
                       r.name as room_name
                ORDER BY r.name, d.type
            """)
            devices_info = [dict(record) for record in result]
        
        # Create prompt for LLM
        prompt = f"""
You are analyzing a smart home device network. Based on the following devices and their locations, suggest additional meaningful relationships that could help with home automation.

Devices:
{json.dumps(devices_info, indent=2)}

Suggest relationships like:
- Devices that are OFTEN_USED_WITH each other (e.g., TV and specific SmartPlugs)
- Devices that should be CONTROLLED_TOGETHER for certain scenarios
- Devices that might CONFLICT with each other (e.g., heater and AC in same room)

Return ONLY a JSON array of relationship suggestions in this exact format:
[
  {{
    "from_device_id": "device_11",
    "to_device_id": "device_29",
    "relationship_type": "OFTEN_USED_WITH",
    "reasoning": "AC and lights often controlled together for sleep comfort"
  }}
]

Limit to the 10 most important relationships. Return ONLY the JSON array, no other text.
"""
        
        try:
            response = self.gemini_model.generate_content(prompt)
            response_text = response.text.strip()
            
            # Extract JSON from response
            if '```json' in response_text:
                response_text = response_text.split('```json')[1].split('```')[0].strip()
            elif '```' in response_text:
                response_text = response_text.split('```')[1].split('```')[0].strip()
            
            suggestions = json.loads(response_text)
            
            logger.info(f"LLM suggested {len(suggestions)} additional relationships")
            
            # Create the suggested relationships
            with self.driver.session() as session:
                for suggestion in suggestions:
                    try:
                        session.run(f"""
                            MATCH (d1:Device {{id: $from_id}})
                            MATCH (d2:Device {{id: $to_id}})
                            CREATE (d1)-[r:{suggestion['relationship_type']} {{
                                reasoning: $reasoning,
                                suggested_by: 'LLM'
                            }}]->(d2)
                        """,
                            from_id=suggestion['from_device_id'],
                            to_id=suggestion['to_device_id'],
                            reasoning=suggestion['reasoning']
                        )
                        logger.debug(f"Created {suggestion['relationship_type']}: {suggestion['from_device_id']} -> {suggestion['to_device_id']}")
                    except Exception as e:
                        logger.warning(f"Failed to create relationship: {e}")
            
            logger.info(f"Created {len(suggestions)} LLM-suggested relationships")
            
        except Exception as e:
            logger.error(f"Failed to get LLM suggestions: {e}")
    
    def get_graph_statistics(self) -> Dict[str, Any]:
        """Get statistics about the ingested graph"""
        with self.driver.session() as session:
            # Node counts
            node_result = session.run("""
                MATCH (n)
                RETURN labels(n)[0] as label, count(*) as count
                ORDER BY label
            """)
            nodes = {record['label']: record['count'] for record in node_result}
            
            # Relationship counts
            rel_result = session.run("""
                MATCH ()-[r]->()
                RETURN type(r) as type, count(*) as count
                ORDER BY type
            """)
            relationships = {record['type']: record['count'] for record in rel_result}
            
            return {
                'nodes': nodes,
                'relationships': relationships,
                'total_nodes': sum(nodes.values()),
                'total_relationships': sum(relationships.values())
            }
    
    def run_full_ingestion(self, data: Dict):
        """
        Execute full ingestion pipeline
        
        Args:
            data: Parsed data dictionary with rooms, devices, etc.
        """
        logger.info("="*70)
        logger.info("Starting Knowledge Graph Ingestion Pipeline")
        logger.info("="*70)
        
        overall_start = time.time()

        # Share known device types with enrichment agent
        device_types = [device.get("type") for device in data.get("devices", [])]
        self.knowledge_agent.set_known_device_types(device_types)

        # Enrich raw parsed data via agent
        self._prepare_data(data)
        
        # Step 1: Clear database
        self.clear_database()
        
        # Step 2: Create indexes
        self.create_vector_indexes()
        
        # Step 3: Ingest nodes
        self.ingest_rooms(data['rooms'])
        self.ingest_devices(data['devices'])
        self.ingest_capabilities()
        self.ingest_scenarios()
        
        # Step 4: Create relationships
        self.create_device_room_relationships(data['devices'])
        self.create_device_capability_relationships(data['devices'])
        self.create_scenario_device_relationships(data['devices'])
        
        # Step 5: Use LLM for additional relationships
        self.use_llm_for_additional_relationships()
        
        # Get statistics
        stats = self.get_graph_statistics()
        
        overall_elapsed = time.time() - overall_start
        
        logger.info("="*70)
        logger.info("Knowledge Graph Ingestion Complete!")
        logger.info("="*70)
        logger.info(f"\nTotal time: {overall_elapsed:.2f}s")
        logger.info(f"\n=== Graph Statistics ===")
        logger.info(f"Total Nodes: {stats['total_nodes']}")
        for label, count in stats['nodes'].items():
            logger.info(f"  {label}: {count}")
        logger.info(f"\nTotal Relationships: {stats['total_relationships']}")
        for rel_type, count in stats['relationships'].items():
            logger.info(f"  {rel_type}: {count}")
        
        return stats

    def _prepare_data(self, data: Dict[str, Any]) -> None:
        """
        Run enrichment on rooms/devices prior to ingestion.
        """
        for room in data.get("rooms", []):
            room_meta = self.knowledge_agent.enrich_room(room['name'])
            room['aliases'] = room_meta.get('aliases', [room['name']])
            room['activities'] = room_meta.get('activities', 'general activities')

        for device in data.get("devices", []):
            enrichment = self.knowledge_agent.enrich_device(device)
            device['enrichment'] = enrichment
            device['capabilities'] = enrichment.get('capabilities', ['generic_control'])

