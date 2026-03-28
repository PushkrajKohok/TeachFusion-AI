"""
Psyc_Implementer Agent definition using Google ADK.

This is the core agent — a psychology expert that has deeply studied
13 weeks of educational psychology course materials and answers
questions grounded in that content.
"""

import sys
import os

# Add root directory to python path for shared modules
root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.agents.base import Agent
from backend.agents.psyc_implementer.tools import (
    search_course_material,
    list_available_topics,
    get_week_overview,
)
from shared.prompts.psyc_implementer import AGENT_INSTRUCTION
from shared.constants import PSYC_IMPLEMENTER_MODEL


root_agent = Agent(
    name="psyc_implementer",
    model=PSYC_IMPLEMENTER_MODEL,
    description=(
        "Expert psychology agent specialized in educational psychology and learning theory. "
        "Has thoroughly studied 13 weeks of PSYC-423 course materials including behaviorism, "
        "cognitivism, constructivism, connectivism, experiential learning, attention, memory, "
        "motivation, intelligence, and instructional design."
    ),
    instruction=AGENT_INSTRUCTION,
    tools=[search_course_material, list_available_topics, get_week_overview],
)
