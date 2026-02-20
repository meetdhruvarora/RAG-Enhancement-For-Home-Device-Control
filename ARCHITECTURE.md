# 🏗️ Architecture Overview

## System Components

```
┌─────────────────────────────────────────────────────────────────┐
│                     INPUT DATA LAYER                             │
│  House Context.txt → Hierarchical device & room structure        │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                     PARSING LAYER                                │
│  parser.py → Extract devices, rooms, types, relationships        │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   ENRICHMENT LAYER                               │
│  capability_mapper.py → Add capabilities, synonyms, scenarios    │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   EMBEDDING LAYER                                │
│  embedding_generator.py → sentence-transformers (384-dim)        │
│  • Device embeddings (name + type + synonyms + room + caps)     │
│  • Room embeddings (name + aliases + activities)                │
│  • Capability embeddings (name + user intents)                  │
│  • Scenario embeddings (name + keywords + context)              │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                    LLM AUGMENTATION (Optional)                   │
│  Gemini 2.0 Flash → Identify additional relationships           │
│  • OFTEN_USED_WITH patterns                                     │
│  • CONTROLLED_TOGETHER groups                                   │
│  • CONFLICT detection                                           │
└─────────────────────────────────────────────────────────────────┘
                              ↓
┌─────────────────────────────────────────────────────────────────┐
│                   KNOWLEDGE GRAPH LAYER                          │
│  Neo4j Database with Vector Indexes                              │
│  • Nodes: Device, Room, Capability, Scenario                    │
│  • Relationships: IN_ROOM, HAS_CAPABILITY, REQUIRES, etc.       │
│  • Vector Indexes: For cosine similarity search                 │
└─────────────────────────────────────────────────────────────────┘
```

## Data Flow

### 1. Input Processing

```
House Context.txt
├── location_1: "Home"
│   ├── room_1: "Bed Room"
│   │   ├── device_1: Thermostat, "eWeLink Outlet Heater", "off"
│   │   └── device_2: Switch, "eWeLink Outlet Mirror", "on"
│   └── room_2: "Study"
│       └── device_3: Light, "Philips Light", "on"
```

### 2. Parsing → Structured Data

```python
{
  "rooms": [
    {"id": "room_1", "name": "Bed Room", "devices": ["device_1", "device_2"]}
  ],
  "devices": [
    {
      "id": "device_1",
      "type": "Thermostat",
      "name": "eWeLink Outlet Heater",
      "status": "off",
      "room_id": "room_1",
      "room_name": "Bed Room"
    }
  ]
}
```

### 3. Enrichment → Add Semantic Context

```python
Device "device_1" (Thermostat):
├── Capabilities: ["temperature_control", "heating", "climate", "comfort"]
├── Type Synonyms: ["heater", "temperature control", "heating device"]
├── Room Aliases: ["bedroom", "sleeping area", "master bedroom"]
└── Action Verbs: ["heat", "warm", "warm up", "raise temperature"]
```

### 4. Embedding Generation

```python
# Rich embedding text for device_1
text = """
eWeLink Outlet Heater Thermostat heater temperature control heating device
in Bed Room bedroom sleeping area master bedroom
for temperature_control heating climate comfort
actions: heat warm warm up raise temperature set temperature
"""

# Convert to 384-dim vector using sentence-transformers
embedding = model.encode(text, normalize_embeddings=True)
# → [0.123, -0.456, 0.789, ..., 0.234] (384 floats)
```

### 5. Graph Construction

```cypher
// Create Device node with embedding
CREATE (d:Device {
  id: "device_1",
  name: "eWeLink Outlet Heater",
  type: "Thermostat",
  status: "off",
  room_id: "room_1",
  room_name: "Bed Room",
  embedding: [0.123, -0.456, ..., 0.234]  // 384 dims
})

// Create relationships
MATCH (d:Device {id: "device_1"})
MATCH (r:Room {id: "room_1"})
CREATE (d)-[:IN_ROOM]->(r)

MATCH (d:Device {id: "device_1"})
MATCH (c:Capability {name: "heating"})
CREATE (d)-[:HAS_CAPABILITY]->(c)
```

## Graph Schema Details

### Node Types

#### 1. Device (35 nodes)
```
Properties:
  - id: string (primary key)
  - name: string
  - type: string
  - status: string
  - room_id: string
  - room_name: string
  - embedding: float[384]

Indexes:
  - Regular: id
  - Vector: embedding (cosine similarity)
```

#### 2. Room (12 nodes)
```
Properties:
  - id: string (primary key)
  - name: string
  - device_count: integer
  - embedding: float[384]

Indexes:
  - Regular: id
  - Vector: embedding (cosine similarity)
```

#### 3. Capability (15 nodes)
```
Properties:
  - name: string (primary key)
  - embedding: float[384]

Indexes:
  - Vector: embedding (cosine similarity)
```

#### 4. Scenario (7 nodes)
```
Properties:
  - name: string (primary key)
  - keywords: string[]
  - room_types: string[]
  - description: string
  - embedding: float[384]

Indexes:
  - Vector: embedding (cosine similarity)
```

### Relationship Types

#### 1. IN_ROOM
```
Pattern: (Device)-[:IN_ROOM]->(Room)
Properties: none
Purpose: Spatial location of devices
Count: 35 (one per device)
```

#### 2. HAS_CAPABILITY
```
Pattern: (Device)-[:HAS_CAPABILITY]->(Capability)
Properties: none
Purpose: Functional capabilities of devices
Count: ~87 (multiple capabilities per device)
```

#### 3. REQUIRES
```
Pattern: (Scenario)-[:REQUIRES]->(Device)
Properties:
  - action: string (e.g., "turn_off", "cool_19")
  - priority: integer (1-5)
  - reasoning: string
Purpose: Multi-device coordination for scenarios
Count: ~42
```

#### 4. OFTEN_USED_WITH (LLM-suggested)
```
Pattern: (Device)-[:OFTEN_USED_WITH]->(Device)
Properties:
  - reasoning: string
  - suggested_by: "LLM"
Purpose: Usage patterns identified by Gemini
Count: ~10-15 (depends on LLM analysis)
```

## Embedding Strategy

### Why Rich Embeddings?

**Problem**: User says "turn off air conditioner in bedroom"
- Device name is "AC"
- Room name is "Bed Room"
- Exact text matching fails!

**Solution**: Embed rich context

```python
# For device "AC" in "Bed Room"
embedding_text = """
AC air conditioner cooling device climate control HVAC
in Bed Room bedroom sleeping area master bedroom
for cooling temperature control comfort climate
actions: cool chill lower temperature make cold air condition
"""
```

**Result**: Vector similarity matches even with different words:
- "air conditioner" ≈ "AC" ✓
- "bedroom" ≈ "Bed Room" ✓
- "cool down" ≈ "cooling" ✓

### Embedding Model

```python
Model: all-MiniLM-L6-v2
Dimensions: 384
Size: ~80MB
Speed: ~5-10ms per embedding
Similarity: Cosine similarity (dot product for normalized vectors)
```

### Similarity Calculation

```python
# Both vectors normalized to unit length
cosine_similarity = dot(embedding1, embedding2)

# Scores range from -1 to 1
# > 0.7: Strong match
# 0.5-0.7: Moderate match
# < 0.5: Weak match
```

## Query Execution Patterns

### Explicit Commands (42%)
```
User: "Turn off AC in bedroom"
       ↓
1. Embed query → [0.234, -0.567, ...]
2. Vector search devices
3. Filter by room
4. Return top match
       ↓
Result: device_11 (AC in Bed Room)
Latency: ~20ms
```

### Implicit Commands (32%)
```
User: "I'm feeling hot in living room"
       ↓
1. Embed query → [0.345, 0.123, ...]
2. Vector search capabilities
3. Find "cooling" capability
4. Traverse: Capability ← Device → Room
5. Filter by room
       ↓
Result: device_35 (AC in Living room)
Latency: ~35ms
```

### Ambiguous Commands (26%)
```
User: "Make bedroom comfortable for sleep"
       ↓
1. Embed query → [0.456, -0.789, ...]
2. Vector search scenarios
3. Find "sleep_comfort" scenario
4. Traverse: Scenario → Devices
5. Filter by room
       ↓
Results:
  - device_29 (Light): turn_off, priority 1
  - device_11 (AC): cool_19, priority 2
  - device_1 (Heater): turn_off, priority 3
Latency: ~60ms
```

## Technology Stack

### Core Components
- **Python 3.9+**: Application logic
- **Neo4j 5.11+**: Graph database with vector indexes
- **sentence-transformers**: Embedding model
- **Gemini 2.0 Flash**: LLM for relationship discovery

### Python Libraries
```
neo4j>=5.14.0                  # Neo4j driver
sentence-transformers>=2.2.2   # Embedding model
torch>=2.0.0                   # PyTorch (for transformers)
google-generativeai>=0.3.0     # Gemini LLM
python-dotenv>=1.0.0           # Environment variables
numpy>=1.24.0                  # Numerical operations
```

## Performance Characteristics

### Ingestion Performance
```
Parsing:              ~0.5s   (50 devices)
Embedding Generation: ~2.5s   (50 devices)
Neo4j Insertion:      ~8.0s   (all nodes + relationships)
LLM Analysis:         ~3.0s   (optional, with Gemini)
─────────────────────────────
Total:                ~14s
```

### Query Performance (after ingestion)
```
Vector Search:        ~15-25ms  (device embeddings)
Graph Traversal:      ~5-10ms   (1-2 hops)
LLM Cypher Gen:       ~500-2000ms (if used for complex queries)
```

### Memory Usage
```
Embedding Model:      ~500MB   (sentence-transformers)
Application:          ~100MB   (Python + libraries)
Neo4j:                ~200MB   (for this dataset)
─────────────────────────────
Total:                ~800MB
```

## Scalability Considerations

### Current Scale (Research)
- ✅ Devices: 35
- ✅ Rooms: 12
- ✅ Latency: <50ms
- ✅ Memory: <1GB

### Production Scale (Estimated)
- 📈 Devices: 10,000+
- 📈 Rooms: 100+
- 📈 Latency: <100ms (with tuning)
- 📈 Memory: ~2-3GB

### Scaling Strategies

#### For More Devices (1000+)
1. Batch embedding generation
2. Use Neo4j APOC procedures
3. Partition graph by location/building

#### For More Queries (100+ QPS)
1. Add Redis cache for frequent queries
2. Replicate Neo4j for read scaling
3. Pre-compute common query patterns

#### For Real-Time Status
1. Move status to MongoDB/Redis
2. Keep only `mongo_id` in Neo4j Device nodes
3. Fetch full device data after graph query

## Extension Points

### Adding New Device Types
```python
# capability_mapper.py
DEVICE_CAPABILITIES['NewType'] = ['cap1', 'cap2']
DEVICE_TYPE_SYNONYMS['NewType'] = ['synonym1', 'synonym2']
```

### Adding New Scenarios
```python
# capability_mapper.py
SCENARIOS.append({
    'name': 'new_scenario',
    'keywords': ['key1', 'key2'],
    'description': 'rich description',
    'room_types': ['Room Name'],
    'actions': [...]
})
```

### Custom Relationship Logic
```python
# neo4j_ingestion.py
def create_custom_relationships(self):
    with self.driver.session() as session:
        session.run("""
            // Your custom Cypher query
            MATCH (d1:Device), (d2:Device)
            WHERE <your_condition>
            CREATE (d1)-[:CUSTOM_REL]->(d2)
        """)
```

---

Built for GraphRAG Research | Smart Home Automation

