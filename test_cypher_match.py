from neo4j import GraphDatabase
import config

driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))

with driver.session() as session:
    # Test exact match with lowercase
    result = session.run('''
        MATCH (d:Device {room_name: "Bed Room"})
        WHERE toLower(d.type) IN $types
        RETURN d.id, d.name, d.type
    ''', types=['airconditioner'])
    devices = list(result)
    print(f"Found {len(devices)} devices with toLower(d.type) IN ['airconditioner']:")
    for d in devices:
        print(f"  {d['d.id']}: {d['d.name']} ({d['d.type']})")

driver.close()

