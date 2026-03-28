"""
Tools for the Course_Expert agent.
These allow the agent to query the strictly isolated course_expert_materials collection.
"""

import os
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.services.vectorstore import search_course_collection

def search_course_materials(query: str, course_id: str, top_k: int = 5) -> dict:
    """Search the professor's uploaded course materials for content relevant to a query.
    
    Use this tool to find specific information from the course curriculum. You
    must provide the exact course_id to ensure you only search the correct materials.
    
    Args:
        query: The search query describing what information you need.
            Be specific — e.g., "What is the late policy for assignments?"
        course_id: The ID of the current course (Required). DO NOT GUESS this. If it's not
            provided by the user or the system context, ask the user for it.
        top_k: Number of top results to return. Default is 5.
    
    Returns:
        dict: A dictionary containing matching content chunks and their source files.
    """
    if not course_id:
        return {
            "status": "error",
            "error_message": "course_id is strictly required to search isolated materials."
        }
        
    try:
        results = search_course_collection(query, str(course_id), top_k)
        
        # Format results
        formatted_results = []
        if results and results["documents"]:
            for i, (doc, metadata, distance) in enumerate(
                zip(results["documents"][0], results["metadatas"][0], results["distances"][0])
            ):
                # distance is euclidian/cosine depending on chroma config, convert to rough match score
                score = round((1.0 / (1.0 + distance)) * 100, 1) 
                
                formatted_results.append({
                    "rank": i + 1,
                    "content": doc,
                    "source_file": metadata.get("source", "unknown"),
                    "mime_type": metadata.get("mime_type", "unknown"),
                    "professor_id": metadata.get("professor_id", "unknown"),
                    "match_score": f"{score}%",
                })
        
        return {
            "status": "success",
            "course_id": course_id,
            "results": formatted_results,
            "total_results": len(formatted_results),
            "query": query,
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to search course materials: {str(e)}",
        }
