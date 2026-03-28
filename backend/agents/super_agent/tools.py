"""
Tools for Super_Agent to consult its subordinate expert agents.
"""

import os
from google import genai

def consult_psychological_expert(query: str) -> str:
    """Consult Agent 1 (Psyc_Implementer) to get educational psychology and pedagogical theories.
    
    Args:
        query: Your specific question regarding learning science, motivation,
               assessment theory, or instructional design for this scenario.
               
    Returns:
        str: The detailed pedagogical recommendations from Agent 1.
    """
    from backend.agents.psyc_implementer.agent import root_agent as psyc_agent
    
    try:
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        chat = client.chats.create(
            model=psyc_agent.model,
            config={
                "system_instruction": psyc_agent.instruction,
                "tools": psyc_agent.tools,
            }
        )
        response = chat.send_message(query)
        return response.text
    except Exception as e:
        return f"Error contacting Psychology Expert: {str(e)}"


def consult_course_expert(query: str, course_id: str) -> str:
    """Consult Agent 2 (Course_Expert) to get facts, syllabi details, and course-specific constraints.
    
    Args:
        query: Your question regarding the professor's uploaded materials, assignments, or pacing.
        course_id: The exact course ID to query (e.g., 'HIST-101').
               
    Returns:
        str: The course-specific details retrieved and synthesized by Agent 2.
    """
    from backend.agents.course_expert.agent import root_agent as course_agent
    
    try:
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        chat = client.chats.create(
            model=course_agent.model,
            config={
                "system_instruction": course_agent.instruction,
                "tools": course_agent.tools,
            }
        )
        
        # We explicitly enforce the course_id constraint in the prompt for Agent 2
        safe_query = f"[COURSE ID REQUIRED: {course_id}] {query}"
        response = chat.send_message(safe_query)
        return response.text
    except Exception as e:
        return f"Error contacting Course Expert: {str(e)}"
