"""
Course_Expert Agent definition using Google ADK.
"""

import sys
import os

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.agents.base import Agent
from backend.agents.course_expert.tools import search_course_materials
from shared.prompts.course_expert import AGENT_INSTRUCTION
from shared.constants import COURSE_EXPERT_MODEL

root_agent = Agent(
    name="course_expert",
    model=COURSE_EXPERT_MODEL,
    description=(
        "Adaptive, intelligent teaching assistant that queries a real-time, "
        "dynamically updated vector database of multimodal course materials "
        "(text, PDFs, images, videos) specific to a single course session."
    ),
    instruction=AGENT_INSTRUCTION,
    tools=[search_course_materials],
)
