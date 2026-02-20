
"""
Configuration file for Knowledge Graph Ingestion Pipeline
"""
import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Neo4j Configuration
# Your database: Graph_RAG_PRISM
# Connection details from Neo4j Desktop/Browser
NEO4J_URI = os.getenv("NEO4J_URI", "neo4j+s://e75960a9.databases.neo4j.io")
NEO4J_USER = os.getenv("NEO4J_USER", "neo4j")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD", "ZZB4I5ZfP_H45s3Jtd0MGylOmt5SFEO5R_fMmVCHaKA")

# LLM Configuration
#Add your llm api keys here

# LLM Provider Selection (gemini, openai, ollama)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "ollama").lower()

# Model configurations per provider
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.0-flash-exp")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:3b")
OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")

# LLM rate limiting: minimum seconds between API calls
# For Ollama (local): 0.0 (no rate limit needed)
# For OpenAI/Gemini: 6.0 for ~10 req/min to avoid quota
LLM_MIN_REQUEST_INTERVAL = float(os.getenv("LLM_MIN_REQUEST_INTERVAL", "0.0"))

# Embedding Model Configuration
EMBEDDING_MODEL = "all-MiniLM-L6-v2"
EMBEDDING_DIM = 384

# Input Data Files
HOUSE_CONTEXT_FILE = os.getenv('HOUSE_CONTEXT_FILE', 'House Context.txt')
DEVICE_CATALOG_FILE = os.getenv('DEVICE_CATALOG_FILE', 'smart_home_device_catalog.json')

# Graph Configuration
CREATE_COMMAND_NODES = os.getenv('CREATE_COMMAND_NODES', 'true').lower() == 'true'
CREATE_SIMILARITY_EDGES = os.getenv('CREATE_SIMILARITY_EDGES', 'true').lower() == 'true'
SIMILARITY_THRESHOLD = float(os.getenv('SIMILARITY_THRESHOLD', '0.85'))

# Scenario Generation
AUTO_GENERATE_SCENARIOS = os.getenv('AUTO_GENERATE_SCENARIOS', 'true').lower() == 'true'
MIN_DEVICES_FOR_SCENARIO = int(os.getenv('MIN_DEVICES_FOR_SCENARIO', '2'))

# Logging Configuration
LOG_LEVEL = "INFO"
LOG_FILE = "ingestion.log"

