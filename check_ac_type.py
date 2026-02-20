from neo4j import GraphDatabase
import config

driver = GraphDatabase.driver(config.NEO4J_URI, auth=(config.NEO4J_USER, config.NEO4J_PASSWORD))

with driver.session() as session:
    # Check AC in Bed Room
    result = session.run('''
        MATCH (d:Device {room_name: "Bed Room"})
        WHERE toLower(d.type) CONTAINS "air" OR toLower(d.type) = "ac"
        RETURN d.id, d.name, d.type
    ''')
    devices = list(result)
    print(f"Found {len(devices)} AC devices in Bed Room:")
    for d in devices:
        print(f"  {d['d.id']}: {d['d.name']} (type='{d['d.type']}')")

driver.close()

