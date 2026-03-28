"""
Tools for the Psyc_Implementer agent.
These Python functions are automatically converted to Gemini function calls by ADK.
"""

import os
import sys
from dotenv import load_dotenv

load_dotenv()

# Add root directory to python path
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.services.vectorstore import search_collection, get_week_materials

def search_course_material(query: str, week: str = "", top_k: int = 5) -> dict:
    """Search the psychology course materials for content relevant to a query.
    
    Use this tool to find specific information from the 13 weeks of psychology
    course materials. You should ALWAYS call this before answering questions
    about course content, theories, psychologists, or learning concepts.
    
    Args:
        query: The search query describing what information you need.
            Be specific — e.g., "Skinner's operant conditioning experiments"
            rather than just "Skinner".
        week: Optional. Filter results to a specific week number (1-13).
            Leave empty to search all weeks.
        top_k: Number of top results to return. Default is 5.
    
    Returns:
        dict: A dictionary containing:
            - status: "success" or "error"
            - results: List of matching content chunks with metadata
            - total_results: Number of results found
    """
    try:
        results = search_collection(query, week, top_k)
        
        # Format results
        formatted_results = []
        if results and results["documents"]:
            for i, (doc, metadata, distance) in enumerate(
                zip(results["documents"][0], results["metadatas"][0], results["distances"][0])
            ):
                formatted_results.append({
                    "rank": i + 1,
                    "content": doc,
                    "week": metadata.get("week", "unknown"),
                    "source_file": metadata.get("filename", "unknown"),
                    "source_type": metadata.get("source_type", "unknown"),
                    "relevance_score": round(1 - distance, 4),  # Convert distance to similarity
                })
        
        return {
            "status": "success",
            "results": formatted_results,
            "total_results": len(formatted_results),
            "query": query,
            "week_filter": week if week else "all weeks",
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to search course materials: {str(e)}",
        }


def list_available_topics() -> dict:
    """List all 13 weeks of psychology course content and their key topics.
    
    Use this tool when a user asks what topics are covered, what the course
    includes, or when you need to orient yourself about the curriculum.
    
    Returns:
        dict: A dictionary containing the course curriculum organized by week.
    """
    curriculum = {
        "1": {
            "title": "Introduction to Educational Technology & Learning Theory",
            "key_topics": ["EdTech foundations", "Learning theory overview", "PSYC-423 course introduction"],
        },
        "2": {
            "title": "Behaviorism",
            "key_topics": ["B.F. Skinner", "Ivan Pavlov", "Edward Thorndike", "Little Albert", "Operant conditioning"],
        },
        "3": {
            "title": "Cognitivism",
            "key_topics": ["Jean Piaget", "Edward Tolman", "Information processing theory", "Memory systems"],
        },
        "4": {
            "title": "Learner Analysis",
            "key_topics": ["Learner analysis methods", "EdTech design principles"],
        },
        "5": {
            "title": "Constructivism",
            "key_topics": ["Albert Bandura", "Lev Vygotsky", "Zone of proximal development"],
        },
        "6": {
            "title": "Connectivism & Design Thinking",
            "key_topics": ["Connectivism", "George Siemens", "Design thinking", "UDL"],
        },
        "7": {
            "title": "Learning Theories Debate",
            "key_topics": ["Comparative analysis of learning theories"],
        },
        "8": {
            "title": "Experiential Learning & Gagné",
            "key_topics": ["David Kolb", "Experiential learning cycle", "Robert Gagné's conditions", "Microlearning"],
        },
        "9": {
            "title": "Design Thinking & Lesson Planning",
            "key_topics": ["UDL implementation", "Lesson planning"],
        },
        "10": {
            "title": "Attention, Memory & Motivation",
            "key_topics": ["Attention", "Working memory", "Hippocampus", "Self-determination theory"],
        },
        "11": {
            "title": "Motivation & Sleep",
            "key_topics": ["Motivation as achievement predictor", "Sleep and learning"],
        },
        "12": {
            "title": "Intelligence, AI & Assessment",
            "key_topics": ["Fluid/crystallized intelligence", "AI in education", "Rubrics"],
        },
        "13": {
            "title": "Instructional Design & Bloom's Taxonomy",
            "key_topics": ["Bloom's taxonomy", "Backward design"],
        },
    }
    
    return {
        "status": "success",
        "course": "PSYC-423: Learning Theory & Educational Psychology",
        "total_weeks": 13,
        "curriculum": curriculum,
    }


def get_week_overview(week_number: int) -> dict:
    """Get a detailed overview of all documents available for a specific week.
    
    Use this tool when a user asks about a specific week's content, or when
    you need to understand what materials are available for a given week.
    
    Args:
        week_number: The week number (1-13) to get an overview for.
    
    Returns:
        dict: Overview of the week including all available documents.
    """
    if week_number < 1 or week_number > 13:
        return {
            "status": "error",
            "error_message": f"Invalid week number: {week_number}. Must be between 1 and 13.",
        }
    
    try:
        results = get_week_materials(str(week_number))
        
        # Aggregate by source file
        source_files = {}
        if results and results["metadatas"]:
            for metadata in results["metadatas"]:
                filename = metadata.get("filename", "unknown")
                if filename not in source_files:
                    source_files[filename] = {
                        "filename": filename,
                        "source_type": metadata.get("source_type", "unknown"),
                        "total_chunks": 0,
                    }
                source_files[filename]["total_chunks"] += 1
        
        # Get topic info
        topics = list_available_topics()
        week_info = topics["curriculum"].get(str(week_number), {})
        
        return {
            "status": "success",
            "week_number": week_number,
            "title": week_info.get("title", "Unknown"),
            "key_topics": week_info.get("key_topics", []),
            "source_documents": list(source_files.values()),
            "total_documents": len(source_files),
            "total_chunks": sum(f["total_chunks"] for f in source_files.values()),
        }
    
    except Exception as e:
        return {
            "status": "error",
            "error_message": f"Failed to get week overview: {str(e)}",
        }
