from neo4j import GraphDatabase
import config

driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))

with driver.session() as session:
    # Test the exact query from graph_hierarchical_search
    query = """
    MATCH (r:Room)-[:CONTAINS]->(d:Device)
    WHERE toLower(r.name) = toLower($room)
      AND ($device_types IS NULL OR toLower(d.type) IN [t IN $device_types | toLower(t)])
      AND ($keyword IS NULL 
           OR toLower(d.name) CONTAINS toLower($keyword)
           OR toLower(d.type) CONTAINS toLower($keyword))
    RETURN d.id AS device_id,
           d.name AS device_name,
           d.type AS device_type,
           d.room_name AS room_name,
           d.status AS status,
           0.95 AS score,
           'graph_hierarchical' AS source
    ORDER BY d.name
    """
    
    params = {
        "room": "Bed Room",
        "device_types": ["airconditioner"],  # lowercase as per the code
        "keyword": None
    }
    
    print(f"Testing query with params: {params}")
    result = session.run(query, params)
    devices = list(result)
    print(f"\nFound {len(devices)} devices:")
    for d in devices:
        print(f"  - {d['device_name']} ({d['device_type']}) in {d['room_name']}")

driver.close()

