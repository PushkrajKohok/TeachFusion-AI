"""
Shared vectorstore service for accessing ChromaDB across the backend.
"""

import chromadb
from pathlib import Path
import sys
import os

# Add root to python path to import shared constants directly if run standalone
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from shared.constants import CHROMA_DB_DIR, COLLECTION_NAME, COURSE_EXPERT_COLLECTION_NAME
from backend.ingestion.embeddings import get_query_embedding_function

_collection = None
_course_expert_collection = None

def get_collection():
    """Lazy-load the ChromaDB collection for Psyc_Implementer."""
    global _collection
    if _collection is None:
        client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        _collection = client.get_collection(
            name=COLLECTION_NAME,
            embedding_function=get_query_embedding_function(),
        )
    return _collection

def get_course_expert_collection():
    """Lazy-load the ChromaDB collection for Course_Expert."""
    global _course_expert_collection
    if _course_expert_collection is None:
        client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
        # Use get_or_create since it might not exist yet if no prof has uploaded
        _course_expert_collection = client.get_or_create_collection(
            name=COURSE_EXPERT_COLLECTION_NAME,
            embedding_function=get_query_embedding_function(),
        )
    return _course_expert_collection

def search_collection(query: str, week: str = "", top_k: int = 5):
    """Utility method for querying the Psyc_Implementer collection."""
    collection = get_collection()
    
    query_params = {
        "query_texts": [query],
        "n_results": top_k,
    }
    
    if week and week.strip():
        query_params["where"] = {"week": str(week).strip()}
    
    return collection.query(**query_params)

def search_course_collection(query: str, course_id: str, top_k: int = 5):
    """Utility method for querying the Course_Expert collection, strictly isolated by course_id."""
    collection = get_course_expert_collection()
    
    # ALWAYS filter by course_id to guarantee isolation
    return collection.query(
        query_texts=[query],
        n_results=top_k,
        where={"course_id": str(course_id).strip()}
    )

def get_week_materials(week: str):
    """Utility method to get all materials for a specific week (Psyc)."""
    collection = get_collection()
    return collection.get(
        where={"week": str(week)},
        include=["metadatas"],
    )
