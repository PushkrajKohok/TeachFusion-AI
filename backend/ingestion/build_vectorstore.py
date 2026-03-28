"""
Main ingestion script — processes all Psychology_Docs into a ChromaDB vector store.

Usage:
    cd backend
    python -m ingestion.build_vectorstore
"""

import os
import sys
import time
import chromadb

# Add project root to path
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(root_dir, ".env"))

from backend.ingestion.document_loader import load_all_documents
from backend.ingestion.chunker import chunk_documents
from backend.ingestion.embeddings import get_document_embedding_function
from shared.constants import (
    PSYCHOLOGY_DOCS_DIR, CHROMA_DB_DIR, COLLECTION_NAME, 
    CHUNK_SIZE, CHUNK_OVERLAP
)


def build_vectorstore():
    """Run the full ingestion pipeline."""
    
    print("=" * 60)
    print("🧠 TeachFusion-AI — Document Ingestion Pipeline")
    print("=" * 60)
    
    if not os.path.exists(PSYCHOLOGY_DOCS_DIR):
        print(f"\n❌ Error: Psychology_Docs not found at {PSYCHOLOGY_DOCS_DIR}")
        sys.exit(1)
    
    print("\n📚 Step 1: Loading documents from Psychology_Docs/...")
    start_time = time.time()
    documents = load_all_documents(PSYCHOLOGY_DOCS_DIR)
    load_time = time.time() - start_time
    print(f"\n✅ Loaded {len(documents)} documents in {load_time:.1f}s")
    
    if not documents:
        print("❌ No documents loaded. Exiting.")
        sys.exit(1)
    
    print(f"\n✂️  Step 2: Chunking documents (size={CHUNK_SIZE}, overlap={CHUNK_OVERLAP})...")
    start_time = time.time()
    texts, metadatas, ids = chunk_documents(documents, CHUNK_SIZE, CHUNK_OVERLAP)
    chunk_time = time.time() - start_time
    print(f"✅ Created {len(texts)} chunks in {chunk_time:.1f}s")
    
    print(f"\n🔮 Step 3: Embedding chunks with Gemini...")
    print(f"   Storing in ChromaDB at: {CHROMA_DB_DIR}")
    start_time = time.time()
    
    os.makedirs(os.path.dirname(CHROMA_DB_DIR), exist_ok=True)
    client = chromadb.PersistentClient(path=CHROMA_DB_DIR)
    
    try:
        client.delete_collection(COLLECTION_NAME)
        print(f"   🗑️  Deleted existing '{COLLECTION_NAME}' collection")
    except Exception:
        pass
    
    embedding_fn = get_document_embedding_function()
    collection = client.create_collection(
        name=COLLECTION_NAME,
        embedding_function=embedding_fn,
        metadata={"description": "Psychology course materials for TeachFusion-AI"}
    )
    
    batch_size = 50
    total_batches = (len(texts) + batch_size - 1) // batch_size
    
    for i in range(0, len(texts), batch_size):
        batch_num = i // batch_size + 1
        end = min(i + batch_size, len(texts))
        print(f"   📦 Embedding batch {batch_num}/{total_batches} ({end}/{len(texts)} chunks)...")
        
        collection.add(
            documents=texts[i:end],
            metadatas=metadatas[i:end],
            ids=ids[i:end],
        )
    
    embed_time = time.time() - start_time
    print(f"✅ Embedded and stored {len(texts)} chunks in {embed_time:.1f}s")
    
    print("\n" + "=" * 60)
    print("🎉 Ingestion Complete!")
    print(f"   💾 ChromaDB location:  {CHROMA_DB_DIR}")

if __name__ == "__main__":
    build_vectorstore()
