# Quick Start Guide - New Catalog-Based Pipeline

## 🚀 **Getting Started**

The refactored pipeline uses your excellent `smart_home_device_catalog.json` for enrichment, eliminating LLM calls during ingestion.

---

## 📋 **Prerequisites**

1. ✅ Neo4j Aura database (already configured)
2. ✅ Python environment with dependencies installed
3. ✅ `House Context.txt` (topology data)
4. ✅ `smart_home_device_catalog.json` (enrichment data)

---

## 🏃 **Run Ingestion**

### **Simple Command:**
```bash
python main_new.py
```

### **Expected Output:**
```
======================================================================
Knowledge Graph Ingestion Pipeline - Catalog-Based
Started at: 2025-11-20 23:08:04
======================================================================

=== PHASE 1: Parsing & Merging Data ===
  ✓ Parsed 12 rooms, 31 devices
  ✓ Parsed catalog with 14 device definitions
  ✓ Merged data ready
Phase 1 completed in 0.18s

=== PHASE 2: Extracting Entities ===
  ✓ Extracted 49 capabilities
  ✓ Extracted 87 commands
  ✓ Generated 5 scenarios
Phase 2 completed in 0.07s

=== PHASE 3: Preparing Database ===
Database cleared
All indexes created
Phase 3 completed in 1.51s

=== PHASE 4: Creating Nodes ===
Created 1 home node
Created 12 room nodes
Created 49 capability nodes
Created 87 command nodes
Created 31 device nodes
Created 5 scenario nodes
Phase 4 completed in 27.74s

=== PHASE 5: Creating Relationships ===
Created 12 HAS_ROOM relationships
Created 31 CONTAINS relationships
Created 161 HAS_CAPABILITY relationships
Created 235 SUPPORTS_COMMAND relationships
Created 87 BELONGS_TO relationships
Created 18 REQUIRES and 14 USES_CAPABILITY relationships
Phase 5 completed in 29.67s

=== PHASE 6: Validating Graph ===
Graph Statistics:
  Nodes_Home: 1
  Nodes_Room: 12
  Nodes_Capability: 49
  Nodes_Command: 87
  Nodes_Device: 31
  Nodes_Scenario: 5
  Relationships: 558 total
  Orphaned_Devices: 0
Phase 6 completed in 0.25s

======================================================================
Knowledge Graph Ingestion Complete in 59.41s
======================================================================
```

---

## 📊 **What Gets Created**

### **Graph Structure:**
```
Home (1)
  ↓ HAS_ROOM
Room (12)
  ↓ CONTAINS
Device (31)
  ↓ HAS_CAPABILITY          ↓ SUPPORTS_COMMAND
Capability (49)           Command (87)
  ↑ BELONGS_TO              
  
Scenario (5)
  ↓ REQUIRES (devices)
  ↓ USES_CAPABILITY
```

### **Node Types:**
- **1 Home**: `My Smart Home`
- **12 Rooms**: Bed Room, Living room, Study, etc.
- **31 Devices**: All devices from House Context.txt with rich metadata
- **49 Capabilities**: Industry-standard (SmartThings/Matter)
- **87 Commands**: First-class command entities with parameters
- **5 Scenarios**: sleep_mode, movie_mode, away_mode, morning_mode, security_mode

### **Embeddings:**
All nodes have 384-dimensional semantic embeddings for vector search.

---

## 🔍 **Query Examples**

### **Neo4j Browser Cypher Queries:**

#### **1. View All Device Types:**
```cypher
MATCH (d:Device)
RETURN DISTINCT d.type, count(d) as count
ORDER BY count DESC
```

#### **2. View Devices with Capabilities:**
```cypher
MATCH (d:Device)-[:HAS_CAPABILITY]->(c:Capability)
RETURN d.name, d.type, collect(c.name) as capabilities
LIMIT 10
```

#### **3. View Commands for a Device:**
```cypher
MATCH (d:Device {name: "AC"})-[:SUPPORTS_COMMAND]->(cmd:Command)
RETURN d.name, cmd.name, cmd.capability, cmd.parameters
```

#### **4. View Scenario Details:**
```cypher
MATCH (s:Scenario)-[:REQUIRES]->(d:Device)
RETURN s.name, s.description, collect(d.name) as required_devices
```

#### **5. Find All Devices in a Room:**
```cypher
MATCH (r:Room {name: "Living room"})-[:CONTAINS]->(d:Device)
RETURN r.name, collect(d.name) as devices
```

#### **6. Vector Search for Similar Devices:**
```cypher
MATCH (d:Device {name: "AC"})
CALL db.index.vector.queryNodes('device_embeddings', 5, d.embedding)
YIELD node, score
RETURN node.name, node.type, score
ORDER BY score DESC
```

#### **7. View Graph Schema:**
```cypher
CALL db.schema.visualization()
```

#### **8. Count All Nodes and Relationships:**
```cypher
MATCH (n)
WITH labels(n) AS label, count(*) AS count
RETURN label[0] AS NodeType, count
UNION
MATCH ()-[r]->()
WITH type(r) AS relationship, count(*) AS count
RETURN relationship AS NodeType, count
ORDER BY NodeType
```

---

## 🔄 **Updating the Graph**

### **To Re-ingest:**
Just run `python main_new.py` again. It will:
1. Clear the existing graph
2. Rebuild from scratch
3. Take ~60 seconds

### **To Add New Devices:**
1. Update `House Context.txt` with new device entries
2. Update `smart_home_device_catalog.json` with device metadata
3. Run `python main_new.py`

### **To Add New Device Types:**
1. Add device definition to `smart_home_device_catalog.json`:
```json
{
  "device_id": "device_XX",
  "device_type": "NewDeviceType",
  "manufacturer": "Manufacturer",
  "model": "Model Name",
  "location": "Room Name",
  "current_status": "status",
  "capabilities": [
    {
      "capability_name": "CapabilityName",
      "description": "What it does",
      "commands": [
        {
          "command": "commandName",
          "parameters": ["param1", "param2"]
        }
      ],
      "attributes": [
        {
          "attribute": "attributeName",
          "type": "string",
          "values": ["value1", "value2"]
        }
      ]
    }
  ],
  "connectivity": ["WiFi", "Zigbee"],
  "power_source": "AC Mains"
}
```
2. Add corresponding entry in `House Context.txt`
3. Run ingestion

---

## 📁 **Output Files**

After running ingestion, you'll get:

1. **`ingestion_stats_YYYYMMDD_HHMMSS.txt`**
   - Complete graph statistics
   - Node and relationship counts
   - Timestamp and duration

2. **`ingestion.log`**
   - Detailed execution logs
   - Any warnings or errors
   - Performance metrics

---

## ⚙️ **Configuration**

Edit `config.py` to customize:

```python
# Input Files
HOUSE_CONTEXT_FILE = 'House Context.txt'
DEVICE_CATALOG_FILE = 'smart_home_device_catalog.json'

# Graph Options
CREATE_COMMAND_NODES = True        # Include Command nodes
CREATE_SIMILARITY_EDGES = True     # Compute device similarities
SIMILARITY_THRESHOLD = 0.85        # Similarity threshold

# Scenario Generation
AUTO_GENERATE_SCENARIOS = True
MIN_DEVICES_FOR_SCENARIO = 2
```

---

## 🐛 **Troubleshooting**

### **Problem: Neo4j Connection Error**
```
Solution: Check config.py credentials
- NEO4J_URI
- NEO4J_USER
- NEO4J_PASSWORD
```

### **Problem: File Not Found**
```
Solution: Ensure files exist:
- House Context.txt
- smart_home_device_catalog.json
```

### **Problem: Slow Ingestion**
```
Normal: ~60 seconds is expected
- 185 nodes with embeddings
- 558 relationships
- No API calls (all local)
```

### **Problem: Unicode Errors in Logs**
```
Ignore: These are cosmetic (checkmark characters)
Graph is created successfully despite logging errors
```

---

## 📈 **Performance Benchmarks**

| Phase | Time | What Happens |
|-------|------|--------------|
| Parsing & Merging | 0.18s | Read both files, merge data |
| Entity Extraction | 0.07s | Extract capabilities, commands, scenarios |
| Database Prep | 1.51s | Clear DB, create indexes |
| Node Creation | 27.74s | Create 185 nodes with embeddings |
| Relationship Creation | 29.67s | Create 558 relationships |
| Validation | 0.25s | Check graph integrity |
| **Total** | **~60s** | Complete ingestion |

---

## 🎯 **Key Advantages**

✅ **No LLM API Calls** - Zero rate limits  
✅ **Deterministic** - Same input = same graph  
✅ **Fast** - ~60 seconds consistent  
✅ **Reproducible** - Research-grade quality  
✅ **Industry Standard** - SmartThings/Matter compliant  
✅ **Command Nodes** - First-class command entities  
✅ **Rich Embeddings** - 384D semantic vectors  
✅ **Extensible** - Easy to add devices via JSON  

---

## 🔗 **Next Steps**

1. ✅ **Explore the graph** in Neo4j Browser
2. ✅ **Test queries** with the examples above
3. ✅ **Integrate with command pipeline** for end-to-end testing
4. ✅ **Add more devices** to your catalog
5. ✅ **Fine-tune embeddings** for your domain

---

## 📚 **Additional Resources**

- **Full Documentation**: See `REFACTORING_SUMMARY.md`
- **Architecture Details**: See `ARCHITECTURE.md`
- **Neo4j Browser**: `neo4j+s://e75960a9.databases.neo4j.io`

---

**Happy Querying! 🚀**

