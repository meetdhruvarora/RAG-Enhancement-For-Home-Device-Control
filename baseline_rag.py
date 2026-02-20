#!/usr/bin/env python3
"""
Traditional RAG Baseline (Vector-Only, No Graph)
Uses same embedding model as GraphRAG-Prism for fair comparison
"""
import json
import pickle
from pathlib import Path
from typing import List, Dict, Any, Tuple
import numpy as np
from sentence_transformers import SentenceTransformer
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class TraditionalRAG:
    """Traditional RAG: Vector embeddings only, no graph structure"""
    
    def __init__(self, house_context_file: str = "House Context.txt", 
                 model_name: str = "all-MiniLM-L6-v2",
                 cache_file: str = "baseline_embeddings.pkl"):
        """
        Initialize Traditional RAG system
        
        Args:
            house_context_file: Path to device metadata
            model_name: Same embedding model as GraphRAG-Prism
            cache_file: Where to save/load embeddings
        """
        self.model = SentenceTransformer(model_name)
        self.cache_file = Path(cache_file)
        
        # Load or build embeddings
        if self.cache_file.exists():
            logger.info(f"Loading cached embeddings from {self.cache_file}")
            self._load_embeddings()
        else:
            logger.info("Building embeddings from scratch...")
            self.devices = self._parse_devices(house_context_file)
            self._build_embeddings()
            self._save_embeddings()
            logger.info(f"Embeddings saved to {self.cache_file}")
    
    def _parse_devices(self, filepath: str) -> List[Dict[str, Any]]:
        """Parse House Context.txt into device dictionaries"""
        devices = []
        current_room = None
        
        with open(filepath, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                
                # Skip empty lines and headers
                if not line or line.startswith('Home device') or line.startswith('"id"'):
                    continue
                
                # Detect room
                if line.startswith('room_'):
                    parts = line.split(':', 1)
                    if len(parts) == 2:
                        current_room = parts[1].strip().strip('"')
                    continue
                
                # Parse device line
                if line.startswith('device_') and ':' in line and current_room:
                    parts = line.split(':', 1)
                    device_id = parts[0].strip()
                    
                    # Skip group devices like "device_45: Light, all Lights in..."
                    if 'all ' in parts[1].lower():
                        continue
                    
                    # Parse: Type, "Name", "status"
                    rest = parts[1].strip()
                    components = [c.strip().strip('"') for c in rest.split(',')]
                    
                    if len(components) >= 2:
                        device = {
                            'id': device_id,
                            'type': components[0],
                            'name': components[1],
                            'room': current_room,
                            'status': components[2] if len(components) > 2 else 'unknown'
                        }
                        devices.append(device)
        
        logger.info(f"Parsed {len(devices)} devices from {filepath}")
        return devices
    
    def _build_embeddings(self):
        """Build embeddings for all devices"""
        # Create rich text descriptions (similar to GraphRAG but without graph context)
        self.device_texts = []
        for device in self.devices:
            text = f"Device: {device['name']} ({device['type']}) in {device['room']}"
            self.device_texts.append(text)
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(self.device_texts)} devices...")
        self.embeddings = self.model.encode(
            self.device_texts,
            show_progress_bar=True,
            convert_to_numpy=True
        )
        logger.info(f"Embeddings shape: {self.embeddings.shape}")
    
    def _save_embeddings(self):
        """Save embeddings and devices to disk"""
        data = {
            'devices': self.devices,
            'device_texts': self.device_texts,
            'embeddings': self.embeddings
        }
        with open(self.cache_file, 'wb') as f:
            pickle.dump(data, f)
    
    def _load_embeddings(self):
        """Load embeddings and devices from disk"""
        with open(self.cache_file, 'rb') as f:
            data = pickle.load(f)
        self.devices = data['devices']
        self.device_texts = data['device_texts']
        self.embeddings = data['embeddings']
        logger.info(f"Loaded {len(self.devices)} devices with embeddings")
    
    def query(self, command: str, top_k: int = 5) -> Tuple[List[Dict[str, Any]], List[float]]:
        """
        Query devices using semantic similarity only
        
        Args:
            command: User command
            top_k: Number of results to return
        
        Returns:
            (devices, scores) - List of device dicts and their similarity scores
        """
        # Encode query
        query_embedding = self.model.encode([command], convert_to_numpy=True)[0]
        
        # Compute cosine similarity
        # Normalize embeddings
        query_norm = query_embedding / np.linalg.norm(query_embedding)
        embeddings_norm = self.embeddings / np.linalg.norm(self.embeddings, axis=1, keepdims=True)
        
        # Cosine similarity
        similarities = np.dot(embeddings_norm, query_norm)
        
        # Get top-K
        top_indices = np.argsort(similarities)[::-1][:top_k]
        
        results = []
        scores = []
        for idx in top_indices:
            device = self.devices[idx].copy()
            device['similarity_score'] = float(similarities[idx])
            device['text'] = self.device_texts[idx]
            results.append(device)
            scores.append(float(similarities[idx]))
        
        return results, scores
    
    def rebuild_cache(self):
        """Force rebuild of embeddings cache"""
        if self.cache_file.exists():
            self.cache_file.unlink()
        self.devices = self._parse_devices("House Context.txt")
        self._build_embeddings()
        self._save_embeddings()
        logger.info("Cache rebuilt successfully")


def main():
    """Demo usage"""
    print("="*80)
    print("Traditional RAG Baseline - Building/Loading Embeddings")
    print("="*80)
    
    # Initialize
    rag = TraditionalRAG()
    
    # Test queries
    test_queries = [
        "Turn on lights in study",
        "Make the study brighter",
        "Prepare for movie time",
        "I feel hot",
        "Check for water leaks"
    ]
    
    print(f"\nTesting {len(test_queries)} queries...")
    print("="*80)
    
    for query in test_queries:
        print(f"\nQuery: \"{query}\"")
        print("-"*80)
        
        results, scores = rag.query(query, top_k=5)
        
        print(f"Top-5 Results:")
        for i, (device, score) in enumerate(zip(results, scores), 1):
            print(f"  {i}. {device['id']}: {device['name']} ({device['type']}) "
                  f"in {device['room']} | Score: {score:.3f}")


if __name__ == "__main__":
    main()

