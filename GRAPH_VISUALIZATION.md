# 📊 Knowledge Graph Visualization Guide

## Graph Structure Overview

```
                         🏠 Smart Home Knowledge Graph
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                 │                 │
                    ▼                 ▼                 ▼
            
     ┌──────────────────┐   ┌──────────────────┐   ┌──────────────────┐
     │   ROOM NODES     │   │  DEVICE NODES    │   │ CAPABILITY NODES │
     │   (12 total)     │   │   (35 total)     │   │   (15 total)     │
     │                  │   │                  │   │                  │
     │ • Bed Room       │   │ • AC             │   │ • cooling        │
     │ • Study          │   │ • Light          │   │ • heating        │
     │ • Living room    │   │ • Thermostat     │   │ • illumination   │
     │ • Kitchen        │   │ • SmartPlug      │   │ • security       │
     │ • ...            │   │ • Television     │   │ • monitoring     │
     │                  │   │ • Camera         │   │ • ...            │
     │ [embedding: 384] │   │ [embedding: 384] │   │ [embedding: 384] │
     └──────────────────┘   └──────────────────┘   └──────────────────┘
                                      │
                                      │
                    ┌─────────────────┼─────────────────┐
                    │                                   │
                    ▼                                   ▼
     ┌──────────────────────────────┐   ┌──────────────────────────────┐
     │    SCENARIO NODES (7)        │   │      RELATIONSHIPS           │
     │                              │   │                              │
     │ • sleep_comfort              │   │ • IN_ROOM                    │
     │ • movie_night                │   │ • HAS_CAPABILITY             │
     │ • energy_saving              │   │ • REQUIRES                   │
     │ • work_mode                  │   │ • OFTEN_USED_WITH (LLM)      │
     │ • feeling_hot                │   │                              │
     │ • security_mode              │   │                              │
     │                              │   │                              │
     │ [embedding: 384]             │   │                              │
     └──────────────────────────────┘   └──────────────────────────────┘
```

## Example: Bedroom Subgraph

```
                    ┌─────────────────────────────────┐
                    │    Room: "Bed Room"              │
                    │    embedding: [0.234, ...]       │
                    └─────────────────────────────────┘
                                   ▲
                                   │
                         ┌─────────┼─────────┐
                         │ IN_ROOM │ IN_ROOM │ IN_ROOM
                         │         │         │
                    ┌────┴───┐ ┌──┴────┐ ┌──┴────┐
                    │device_1│ │device_│ │device_│
                    │        │ │   11  │ │  29   │
                    │Thermo- │ │  AC   │ │ Light │
                    │stat    │ │       │ │       │
                    └────┬───┘ └───┬───┘ └───┬───┘
                         │         │         │
                HAS_CAPABILITY HAS_CAPABILITY HAS_CAPABILITY
                         │         │         │
                    ┌────▼────┐ ┌──▼─────┐ ┌─▼────────┐
                    │heating  │ │cooling │ │illumina- │
                    │         │ │        │ │tion      │
                    └─────────┘ └────────┘ └──────────┘
                         ▲         ▲           ▲
                         │         │           │
                         └─────────┴───────────┘
                                   │
                            ┌──────▼──────┐
                            │  Scenario:  │
                            │sleep_comfort│
                            │             │
                            │ REQUIRES    │
                            │ devices for │
                            │ sleep setup │
                            └─────────────┘
```

## Command Matching Flow

### Example 1: "Turn off the AC in bedroom" (Explicit)

```
USER QUERY: "Turn off the AC in bedroom"
     ↓ (embed with same model)
[0.123, -0.456, 0.789, ..., 0.234]  (384-dim vector)
     ↓
┌────────────────────────────────────────────────────┐
│  VECTOR SIMILARITY SEARCH                          │
│  db.index.vector.queryNodes('device_embeddings',5) │
└────────────────────────────────────────────────────┘
     ↓
Compare with all Device embeddings using cosine similarity
     ↓
┌─────────────────────────────────────────────────┐
│ Top Matches:                                    │
│ 1. device_11 (AC in Bed Room)    score: 0.89  │
│ 2. device_35 (AC in Living room) score: 0.67  │
│ 3. device_1 (Thermostat)         score: 0.45  │
└─────────────────────────────────────────────────┘
     ↓
CYPHER: Filter by room="Bed Room"
     ↓
┌─────────────────────────────────────┐
│  RESULT: device_11                  │
│  Name: AC                           │
│  Type: AirConditioner               │
│  Room: Bed Room                     │
│  Status: off → turn_off             │
└─────────────────────────────────────┘
```

### Example 2: "I'm feeling hot in living room" (Implicit)

```
USER QUERY: "I'm feeling hot in living room"
     ↓
[0.345, 0.123, -0.567, ..., 0.890]
     ↓
┌────────────────────────────────────────────────────┐
│  STEP 1: Vector search Capability embeddings       │
└────────────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────────┐
│ Top Matches:                                    │
│ 1. cooling           score: 0.88               │
│ 2. temperature_ctrl  score: 0.65               │
│ 3. comfort           score: 0.52               │
└─────────────────────────────────────────────────┘
     ↓
┌────────────────────────────────────────────────────┐
│  STEP 2: Graph traversal                           │
│  MATCH (c:Capability {name: "cooling"})            │
│        <-[:HAS_CAPABILITY]-(d:Device)              │
│        -[:IN_ROOM]->(r:Room {name: "Living room"}) │
└────────────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────┐
│  RESULT: device_35                  │
│  Name: AC                           │
│  Type: AirConditioner               │
│  Room: Living room                  │
│  Action: Turn on cooling            │
└─────────────────────────────────────┘
```

### Example 3: "Make bedroom comfortable for sleep" (Ambiguous)

```
USER QUERY: "Make bedroom comfortable for sleep"
     ↓
[0.456, -0.789, 0.234, ..., 0.567]
     ↓
┌────────────────────────────────────────────────────┐
│  STEP 1: Vector search Scenario embeddings         │
└────────────────────────────────────────────────────┘
     ↓
┌─────────────────────────────────────────────────┐
│ Top Matches:                                    │
│ 1. sleep_comfort     score: 0.91               │
│ 2. work_mode         score: 0.34               │
│ 3. energy_saving     score: 0.28               │
└─────────────────────────────────────────────────┘
     ↓
┌────────────────────────────────────────────────────┐
│  STEP 2: Multi-hop graph traversal                 │
│  MATCH (s:Scenario {name: "sleep_comfort"})        │
│        -[r:REQUIRES]->(d:Device)                   │
│  WHERE d.room_name = "Bed Room"                    │
│  RETURN d, r.action, r.priority, r.reasoning       │
└────────────────────────────────────────────────────┘
     ↓
┌──────────────────────────────────────────────────┐
│  RESULTS (ordered by priority):                  │
│                                                  │
│  1. device_29 (Light)                           │
│     Action: turn_off                            │
│     Priority: 1                                 │
│     Reasoning: "darkness promotes sleep"        │
│                                                  │
│  2. device_11 (AC)                              │
│     Action: cool_19                             │
│     Priority: 2                                 │
│     Reasoning: "optimal sleep temperature"      │
│                                                  │
│  3. device_1 (Thermostat)                       │
│     Action: turn_off                            │
│     Priority: 3                                 │
│     Reasoning: "prevent overheating"            │
└──────────────────────────────────────────────────┘
```

## Cypher Queries for Visualization

### 1. View Entire Graph (limit 50 nodes)
```cypher
MATCH (n)
RETURN n
LIMIT 50
```

### 2. View Bedroom Subgraph
```cypher
MATCH path = (d:Device)-[:IN_ROOM]->(r:Room {name: "Bed Room"})
OPTIONAL MATCH (d)-[:HAS_CAPABILITY]->(c:Capability)
RETURN path, d, c
```

### 3. View All Scenarios and Their Devices
```cypher
MATCH (s:Scenario)-[r:REQUIRES]->(d:Device)
RETURN s, r, d
```

### 4. View Capability Network
```cypher
MATCH (d:Device)-[:HAS_CAPABILITY]->(c:Capability)
WITH c, count(d) as device_count
WHERE device_count > 1
MATCH (d:Device)-[:HAS_CAPABILITY]->(c)
RETURN c, d, device_count
ORDER BY device_count DESC
```

### 5. View LLM-Suggested Relationships
```cypher
MATCH (d1:Device)-[r:OFTEN_USED_WITH]->(d2:Device)
WHERE r.suggested_by = 'LLM'
RETURN d1, r, d2
```

### 6. Find Devices by Capability
```cypher
MATCH (c:Capability {name: "cooling"})<-[:HAS_CAPABILITY]-(d:Device)
RETURN d.name, d.type, d.room_name
```

### 7. Room with Most Devices
```cypher
MATCH (d:Device)-[:IN_ROOM]->(r:Room)
WITH r, count(d) as device_count
RETURN r.name, device_count
ORDER BY device_count DESC
```

## Neo4j Browser Visualization Tips

### Color Coding
Neo4j Browser automatically assigns colors to node types. Customize:
1. Click on a node label (e.g., "Device") in the left panel
2. Adjust:
   - **Color**: By node type
   - **Size**: By property (e.g., device_count for rooms)
   - **Caption**: Display name property

### Recommended Settings
```
Device nodes:
  - Caption: name
  - Color: Blue
  - Size: default

Room nodes:
  - Caption: name
  - Color: Green
  - Size: device_count

Capability nodes:
  - Caption: name
  - Color: Orange
  - Size: default

Scenario nodes:
  - Caption: name
  - Color: Purple
  - Size: default
```

### Example Screenshot Layout

```
                    🟢 Bed Room
                        │
        ┌───────────────┼───────────────┐
        │               │               │
    🔵 AC          🔵 Light      🔵 Thermostat
        │               │               │
        └───────────────┼───────────────┘
                        │
                  🟠 cooling
                        │
                  🟠 illumination
                        │
                  🟠 heating
                        │
                  🟣 sleep_comfort
```

## Graph Metrics

After ingestion, check these metrics:

```cypher
// Total node count by type
CALL db.labels() YIELD label
CALL apoc.cypher.run('MATCH (:`'+label+'`) RETURN count(*) as count', {})
YIELD value
RETURN label, value.count AS count
ORDER BY count DESC

// Total relationship count by type
CALL db.relationshipTypes() YIELD relationshipType
CALL apoc.cypher.run('MATCH ()-[:`'+relationshipType+'`]->() RETURN count(*) as count', {})
YIELD value
RETURN relationshipType, value.count AS count
ORDER BY count DESC

// Average relationships per device
MATCH (d:Device)
OPTIONAL MATCH (d)-[r]->()
WITH d, count(r) as rel_count
RETURN avg(rel_count) as avg_relationships_per_device

// Most connected devices
MATCH (d:Device)
OPTIONAL MATCH (d)-[r]->()
WITH d, count(r) as connections
RETURN d.name, d.type, d.room_name, connections
ORDER BY connections DESC
LIMIT 10
```

## 3D Graph Visualization

For advanced visualization, export to tools like:

### Neo4j Bloom (Built-in)
1. Open Neo4j Desktop
2. Click "Open with Bloom"
3. Natural language queries + visual exploration

### Gephi (Export)
```cypher
// Export for Gephi
MATCH (n)-[r]->(m)
RETURN id(n) as source, id(m) as target, type(r) as relationship
```

### yFiles (Neo4j Plugin)
Install yFiles graph explorer for Neo4j Browser

---

## Next: Query Layer

With your graph ready, build the query execution layer:

1. **Query Embedding**: Convert user input to vector
2. **Vector Search**: Find similar nodes in Neo4j
3. **Graph Traversal**: Execute Cypher based on match type
4. **Result Ranking**: Score and rank devices
5. **Action Execution**: Send commands to devices

See `QUICKSTART.md` to begin querying your graph!

