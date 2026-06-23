from sentence_transformers import SentenceTransformer
import json
from typing import List, Optional

class EmbeddingService:
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model = SentenceTransformer(model_name)
        self.dimension = self.model.get_embedding_dimension()

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for a single text"""
        embedding = self.model.encode(text, normalize_embeddings=True)
        return embedding.tolist()

    def generate_note_embedding(self, title: str, content: str) -> List[float]:
        """Better: Combine title + content for richer embedding"""
        combined_text = f"{title}\n{content}" if title else content
        return self.generate_embedding(combined_text)

embedding_service = EmbeddingService()