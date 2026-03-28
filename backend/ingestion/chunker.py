"""
Text chunker for splitting documents into overlapping segments.
Preserves document metadata through each chunk for RAG retrieval.
"""

from backend.ingestion.document_loader import Document


def chunk_text(text: str, chunk_size: int = 1000, overlap: int = 200) -> list[str]:
    """Split text into overlapping chunks.
    
    Args:
        text: The full text to split.
        chunk_size: Maximum number of characters per chunk.
        overlap: Number of overlapping characters between consecutive chunks.
    
    Returns:
        List of text chunks.
    """
    if len(text) <= chunk_size:
        return [text]
    
    chunks = []
    start = 0
    
    while start < len(text):
        end = start + chunk_size
        
        # Try to break at a sentence or paragraph boundary
        if end < len(text):
            # Look for paragraph break first
            para_break = text.rfind("\n\n", start + chunk_size // 2, end)
            if para_break != -1:
                end = para_break + 2
            else:
                # Look for sentence break
                for sep in [". ", ".\n", "! ", "? "]:
                    sent_break = text.rfind(sep, start + chunk_size // 2, end)
                    if sent_break != -1:
                        end = sent_break + len(sep)
                        break
        
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        
        start = end - overlap
        if start >= len(text):
            break
    
    return chunks


def chunk_documents(documents: list[Document], chunk_size: int = 1000, overlap: int = 200) -> tuple[list[str], list[dict], list[str]]:
    """Chunk all documents and prepare data for ChromaDB insertion.
    
    Args:
        documents: List of Document objects from document_loader.
        chunk_size: Maximum characters per chunk.
        overlap: Overlap between consecutive chunks.
    
    Returns:
        Tuple of (texts, metadatas, ids) ready for ChromaDB.
    """
    all_texts = []
    all_metadatas = []
    all_ids = []
    
    chunk_counter = 0
    
    for doc in documents:
        chunks = chunk_text(doc.text, chunk_size, overlap)
        
        for i, chunk in enumerate(chunks):
            chunk_counter += 1
            
            # Create metadata for this chunk
            metadata = {
                "week": doc.metadata["week"],
                "week_folder": doc.metadata["week_folder"],
                "filename": doc.metadata["filename"],
                "source_type": doc.metadata["source_type"],
                "chunk_index": i,
                "total_chunks": len(chunks),
            }
            
            # Create a unique ID
            doc_id = f"week{doc.metadata['week']}_{doc.metadata['filename']}_{i}"
            # Clean ID (ChromaDB requires valid characters)
            doc_id = "".join(c if c.isalnum() or c in "_-." else "_" for c in doc_id)
            
            all_texts.append(chunk)
            all_metadatas.append(metadata)
            all_ids.append(doc_id)
    
    return all_texts, all_metadatas, all_ids
