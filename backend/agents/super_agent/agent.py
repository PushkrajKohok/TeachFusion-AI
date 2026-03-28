"""
Super_Agent definition using Google ADK.
"""

import sys
import os

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from backend.agents.base import Agent
from backend.agents.super_agent.tools import (
    consult_psychological_expert,
    consult_course_expert,
    create_presentation,
    generate_educational_video,
)
from shared.prompts.super_agent import AGENT_INSTRUCTION

# We use the pro model for the highest quality orchestration and PowerPoint planning
SUPER_AGENT_MODEL = "models/gemini-2.5-pro"

root_agent = Agent(
    name="super_agent",
    model=SUPER_AGENT_MODEL,
    description=(
        "Supreme Orchestrator and Optimizer. Takes professor prompts, dynamically "
        "consults the Psychology and Course Expert Agents in parallel, heavily "
        "critiques their suggestions, and outputs an optimized recommendation matrix. "
        "Can generate PowerPoint presentations and cinematic, multi-scene educational videos "
        "with synchronized audio narration (Veo). When generating educational videos, you MUST "
        "use the 'scenes_json' argument to define the visual and narration components of each scene."
    ),
    instruction=AGENT_INSTRUCTION,
    tools=[
        consult_psychological_expert, consult_course_expert,
        create_presentation,
        generate_educational_video,
    ],
)

