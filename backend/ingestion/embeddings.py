"""
Custom Gemini embedding function for ChromaDB.
Uses Google's text-embedding-004 model via the google-genai SDK.
"""

import os
from google import genai
from google.genai import types
from chromadb import Documents, EmbeddingFunction, Embeddings
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from shared.constants import EMBEDDING_MODEL
from dotenv import load_dotenv

load_dotenv(os.path.join(root_dir, ".env"))


class GeminiEmbeddingFunction(EmbeddingFunction):
    """ChromaDB-compatible embedding function using Gemini text-embedding-004."""
    
    def __init__(self, task_type: str = "RETRIEVAL_DOCUMENT"):
        """Initialize the embedding function.
        
        Args:
            task_type: The task type for the embedding.
                - "RETRIEVAL_DOCUMENT" for indexing documents
                - "RETRIEVAL_QUERY" for search queries
        """
        self._task_type = task_type
        self._client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        self._model = EMBEDDING_MODEL
    
    def __call__(self, input: Documents) -> Embeddings:
        """Generate embeddings for a list of texts.
        
        Args:
            input: List of text strings to embed.
        
        Returns:
            List of embedding vectors.
        """
        # Batch in groups of 100 (API limit)
        batch_size = 100
        all_embeddings = []
        
        for i in range(0, len(input), batch_size):
            batch = input[i:i + batch_size]
            
            response = self._client.models.embed_content(
                model=self._model,
                contents=batch,
                config=types.EmbedContentConfig(
                    task_type=self._task_type,
                ),
            )
            
            # Extract embedding vectors
            for embedding in response.embeddings:
                all_embeddings.append(embedding.values)
        
        return all_embeddings


def get_document_embedding_function() -> GeminiEmbeddingFunction:
    """Get an embedding function configured for document indexing."""
    return GeminiEmbeddingFunction(task_type="RETRIEVAL_DOCUMENT")


def get_query_embedding_function() -> GeminiEmbeddingFunction:
    """Get an embedding function configured for search queries."""
    return GeminiEmbeddingFunction(task_type="RETRIEVAL_QUERY")
