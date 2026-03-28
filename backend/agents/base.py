"""
A lightweight replacement for the internal google-adk Agent class.
Provides metadata needed for the tool-calling loop in plan_routes.py.
"""
from typing import List, Callable, Optional

class Agent:
    def __init__(
        self,
        name: str,
        model: str,
        instruction: str,
        description: str,
        tools: Optional[List[Callable]] = None
    ):
        self.name = name
        self.model = model
        self.instruction = instruction
        self.description = description
        self.tools = tools or []

    def __repr__(self):
        return f"<Agent name={self.name} model={self.model}>"
