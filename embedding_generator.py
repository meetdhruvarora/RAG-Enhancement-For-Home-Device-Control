"""
Generate embeddings using sentence-transformers
Creates rich embedding text for fuzzy semantic matching
"""
from sentence_transformers import SentenceTransformer
import numpy as np
from typing import List, Dict, Optional
import logging
from agents.knowledge_enrichment_agent import KnowledgeEnrichmentAgent

logger = logging.getLogger(__name__)


class EmbeddingGenerator:
    """Generate 384-dim embeddings for nodes using sentence-transformers"""
    
    def __init__(
        self,
        model_name: str = 'all-MiniLM-L6-v2',
        enrichment_agent: Optional[KnowledgeEnrichmentAgent] = None,
    ):
        """
        Initialize embedding model
        
        Args:
            model_name: Name of the sentence-transformers model
        """
        logger.info(f"Loading embedding model: {model_name}")
        self.model = SentenceTransformer(model_name)
        self.embedding_dim = self.model.get_sentence_embedding_dimension()
        self.enrichment_agent = enrichment_agent
        logger.info(f"Model loaded. Embedding dimension: {self.embedding_dim}")
    
    def generate_device_embedding(self, device: Dict) -> List[float]:
        """
        Generate embedding for a device with rich context for fuzzy matching
        
        Format: "[name] [type] [synonyms] in [room] [room_aliases] for [capabilities] actions: [verbs]"
        
        Args:
            device: Device dictionary with id, name, type, room_name, status
            
        Returns:
            List of floats representing the embedding vector
        """
        enrichment = device.get("enrichment")
        if not enrichment and self.enrichment_agent:
            enrichment = self.enrichment_agent.enrich_device(device)
        if not enrichment:
            enrichment = self._fallback_device_enrichment(device)

        type_synonyms = enrichment.get("synonyms", [device['type']])
        room_aliases = enrichment.get("room_aliases", [device['room_name']])
        capabilities = enrichment.get("capabilities", ["generic_control"])
        action_verbs = enrichment.get("action_verbs", ["control"])
        
        # Build rich embedding text
        text_parts = [
            device['name'],
            device['type'],
            ' '.join(type_synonyms),
            'in',
            device['room_name'],
            ' '.join(room_aliases),
            'for',
            ' '.join(capabilities),
            'actions:',
            ' '.join(action_verbs)
        ]
        
        text = ' '.join(text_parts)
        
        logger.debug(f"Device embedding text for {device['id']}: {text[:100]}...")
        
        # Generate and normalize embedding
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
    
    def generate_room_embedding(self, room: Dict) -> List[float]:
        """
        Generate embedding for a room with aliases and activities
        
        Format: "[name] [aliases] room for [typical_activities] [purpose]"
        
        Args:
            room: Room dictionary with id, name
            
        Returns:
            List of floats representing the embedding vector
        """
        if self.enrichment_agent:
            room_meta = self.enrichment_agent.enrich_room(room['name'])
            aliases = room_meta.get("aliases", [room['name']])
            activities = room_meta.get("activities", "general activities")
        else:
            aliases = [room['name']]
            activities = "general activities"
        
        text = f"{room['name']} {' '.join(aliases)} room for {activities}"
        
        logger.debug(f"Room embedding text for {room['id']}: {text}")
        
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
    
    def generate_capability_embedding(self, capability: str) -> List[float]:
        """
        Generate embedding for a capability with user intents
        
        Format: "[capability]: [user_intents] [implicit_phrases] [action_keywords]"
        
        Args:
            capability: Capability name (e.g., 'cooling', 'illumination')
            
        Returns:
            List of floats representing the embedding vector
        """
        if self.enrichment_agent:
            description = self.enrichment_agent.describe_capability(capability)
        else:
            description = f"{capability} capability"
        text = f"{capability}: {description}"
        
        logger.debug(f"Capability embedding text for {capability}: {text[:100]}...")
        
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
    
    def generate_scenario_embedding(self, scenario: Dict) -> List[float]:
        """
        Generate embedding for a scenario with context keywords
        
        Format: "[scenario_name]: [keywords] [context] [user_goals]"
        
        Args:
            scenario: Scenario dictionary with name, keywords, description
            
        Returns:
            List of floats representing the embedding vector
        """
        text = f"{scenario['name']}: {scenario['description']}"
        
        logger.debug(f"Scenario embedding text for {scenario['name']}: {text[:100]}...")
        
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()
    
    def generate_query_embedding(self, query_text: str) -> List[float]:
        """
        Generate embedding for a user query
        
        Args:
            query_text: User's natural language query
            
        Returns:
            List of floats representing the embedding vector
        """
        embedding = self.model.encode(query_text, normalize_embeddings=True)
        return embedding.tolist()
    
    def batch_generate_embeddings(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embeddings for multiple texts in batch (more efficient)
        
        Args:
            texts: List of text strings
            
        Returns:
            List of embedding vectors
        """
        embeddings = self.model.encode(texts, normalize_embeddings=True, batch_size=32)
        return embeddings.tolist()

    # ------------------------------------------------------------------ #
    def _fallback_device_enrichment(self, device: Dict) -> Dict[str, List[str]]:
        return {
            "synonyms": [device.get("type", "device")],
            "room_aliases": [device.get("room_name", "room")],
            "capabilities": ["generic_control"],
            "action_verbs": ["control"],
        }


if __name__ == "__main__":
    # Test the embedding generator
    logging.basicConfig(level=logging.DEBUG)
    
    generator = EmbeddingGenerator()
    
    # Test device embedding
    test_device = {
        'id': 'device_11',
        'name': 'AC',
        'type': 'AirConditioner',
        'room_name': 'Bed Room',
        'status': 'off'
    }
    
    embedding = generator.generate_device_embedding(test_device)
    print(f"\n=== Device Embedding ===")
    print(f"Dimension: {len(embedding)}")
    print(f"First 10 values: {embedding[:10]}")
    print(f"Normalized (should be ~1.0): {np.linalg.norm(embedding):.6f}")
    
    # Test room embedding
    test_room = {
        'id': 'room_1',
        'name': 'Bed Room'
    }
    
    room_embedding = generator.generate_room_embedding(test_room)
    print(f"\n=== Room Embedding ===")
    print(f"Dimension: {len(room_embedding)}")
    print(f"Normalized (should be ~1.0): {np.linalg.norm(room_embedding):.6f}")
    
    # Test similarity
    query = "turn off the air conditioner in bedroom"
    query_embedding = generator.generate_query_embedding(query)
    
    from numpy import dot
    from numpy.linalg import norm
    
    similarity = dot(embedding, query_embedding) / (norm(embedding) * norm(query_embedding))
    print(f"\n=== Similarity Test ===")
    print(f"Query: '{query}'")
    print(f"Device: {test_device['name']} ({test_device['type']}) in {test_device['room_name']}")
    print(f"Cosine Similarity: {similarity:.4f}")

