# 🚀 Quick Start Guide

## Step-by-Step Setup (5 minutes)

### 1. Install Neo4j Desktop (if not already installed)

1. Download: https://neo4j.com/download/
2. Install and open Neo4j Desktop
3. Click "New" → "Create Project"
4. Click "Add" → "Local DBMS"
5. Set name: `SmartHomeGraph`
6. Set password: Choose a secure password (you'll need this!)
7. Click "Create"
8. Click "Start" to start the database

### 2. Setup Python Environment

Open terminal in this project directory:

```bash
# Create virtual environment
python -m venv venv

# Activate it
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies (will download ~500MB for models)
pip install -r requirements.txt
```

### 3. Configure Credentials

```bash
# Copy example file
copy .env.example .env    # Windows
# or
cp .env.example .env      # macOS/Linux

# Edit .env file with your credentials
# Required: NEO4J_PASSWORD (the one you set in step 1)
# Optional: GEMINI_API_KEY (get from https://makersuite.google.com/app/apikey)
```

Example `.env`:
```
NEO4J_URI=bolt://localhost:7687
NEO4J_USER=neo4j
NEO4J_PASSWORD=your_password_from_step1

# Optional - for LLM-assisted relationship creation
GEMINI_API_KEY=your_gemini_key_here
```

### 4. Test Components (Optional but Recommended)

```bash
python test_pipeline.py
```

Expected output:
```
✓ Parsed 12 rooms
✓ Parsed 35 devices
✓ Model loaded: 384 dimensions
✓ All Tests Passed!
```

### 5. Run Full Ingestion

```bash
python main.py
```

Expected output (takes ~15 seconds):
```
=== Graph Statistics ===
Total Nodes: 69
  Device: 35
  Room: 12
  Capability: 15
  Scenario: 7

Total Relationships: 179
  IN_ROOM: 35
  HAS_CAPABILITY: 87
  REQUIRES: 42
  OFTEN_USED_WITH: 15
```

### 6. Explore Your Graph

1. Open Neo4j Browser: http://localhost:7474
2. Login with:
   - Connect URL: `neo4j://localhost:7687`
   - Username: `neo4j`
   - Password: (your password from step 1)

3. Run test queries:

```cypher
// View everything
MATCH (n) RETURN n LIMIT 50

// Find all devices in bedroom
MATCH (d:Device)-[:IN_ROOM]->(r:Room {name: "Bed Room"})
RETURN d.name, d.type, d.status

// View sleep comfort scenario
MATCH (s:Scenario {name: "sleep_comfort"})-[r:REQUIRES]->(d:Device)
RETURN s.name, d.name, d.type, r.action, r.reasoning
ORDER BY r.priority

// Find all devices with cooling capability
MATCH (d:Device)-[:HAS_CAPABILITY]->(c:Capability {name: "cooling"})
RETURN d.name, d.type, d.room_name
```

## 🎉 Success!

You now have a fully functional Knowledge Graph with:
- ✅ Vector embeddings for semantic search
- ✅ 35 devices across 12 rooms
- ✅ 15 capabilities for implicit matching
- ✅ 7 scenarios for ambiguous commands
- ✅ LLM-suggested relationships (if Gemini configured)

## 🔍 Next Steps

### Test Fuzzy Matching

The embeddings enable fuzzy matching. These should all find the same device:
- "AC" / "air conditioner" / "cooling device"
- "bedroom" / "Bed Room" / "sleeping area"

### Add More Data

Edit `House Context.txt` and re-run:
```bash
python main.py
```

The parser automatically handles new rooms and devices!

### Query Layer (Phase 2)

Now that your Knowledge Graph is ready, you can build the query layer to:
1. Convert user commands to embeddings
2. Perform vector similarity search
3. Execute Cypher queries
4. Return matched devices

## 🐛 Troubleshooting

### "Failed to connect to Neo4j"
- ✅ Check Neo4j Desktop shows "Active" status
- ✅ Verify password in `.env` matches Neo4j

### "ModuleNotFoundError"
- ✅ Activate virtual environment: `venv\Scripts\activate`
- ✅ Install requirements: `pip install -r requirements.txt`

### "Gemini API Error"
- ℹ️ Gemini is optional! Pipeline works without it
- ℹ️ Get key from: https://makersuite.google.com/app/apikey

### Slow First Run
- ℹ️ First run downloads ~500MB for embedding model
- ℹ️ Subsequent runs are much faster (~15 seconds)

## 📊 Understanding the Output

```
Device embedding text: "AC air conditioner cooling device in Bed Room 
bedroom sleeping area for cooling temperature control comfort actions: 
cool chill lower temperature"
```

This rich text ensures queries like:
- "turn off air conditioner" ✓ matches
- "cool down the bedroom" ✓ matches  
- "AC in sleeping area" ✓ matches

All without exact text matching!

---

Need help? Check the detailed [README.md](README.md)

