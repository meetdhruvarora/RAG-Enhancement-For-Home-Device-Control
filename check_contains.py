from neo4j import GraphDatabase
import config

driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))

with driver.session() as session:
    # Check CONTAINS relationships
    result = session.run('MATCH (r:Room)-[rel:CONTAINS]->(d:Device) RETURN count(rel) as count')
    contains_count = result.single()["count"]
    print(f"CONTAINS relationships: {contains_count}")
    
    # Check a specific example
    result = session.run("""
        MATCH (r:Room {name: 'Bed Room'})-[:CONTAINS]->(d:Device {type: 'AirConditioner'})
        RETURN d.name as device_name, d.type as device_type
    """)
    devices = list(result)
    print(f"\nAirConditioner in Bed Room: {len(devices)} devices")
    for d in devices:
        print(f"  - {d['device_name']} ({d['device_type']})")
    
    # Check all devices in Bed Room
    result = session.run("""
        MATCH (r:Room {name: 'Bed Room'})-[:CONTAINS]->(d:Device)
        RETURN d.name as device_name, d.type as device_type
    """)
    devices = list(result)
    print(f"\nAll devices in Bed Room via CONTAINS: {len(devices)} devices")
    for d in devices:
        print(f"  - {d['device_name']} ({d['device_type']})")

driver.close()

