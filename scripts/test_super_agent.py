#!/usr/bin/env python3
"""
Test script to verify the Super_Agent orchestrator.
"""

import os
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(root_dir, ".env"))

from google import genai
from backend.agents.super_agent.agent import root_agent

def main():
    print("=" * 70)
    print("🦸‍♂️ Testing SUPER_AGENT Orchestration")
    print("=" * 70)
    
    query = (
        "I am teaching HIST-101. The syllabus is attached to my course_id: HIST-101. "
        "My class size is large (50 undergrads), it's in-person, and I only have 1 hour per week. "
        "The students are passive and bored. "
        "What is the best teaching strategy to keep them engaged without overwhelming me? "
        "Hard constraint: I have no teaching assistants."
    )
    
    print(f"\n🗣️  PROFESSOR:\n{query}\n")
    
    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    
    chat = client.chats.create(
        model=root_agent.model,
        config={
            "system_instruction": root_agent.instruction,
            "tools": root_agent.tools,
            "temperature": 0.2, 
        }
    )
    
    print("⏳ Waiting for Super_Agent to consult its Expert Agents and optimize a matrix...")
    response = chat.send_message(query)
    
    print("\n✅ SUPER_AGENT RESPONSE:\n")
    print(response.text)
    
    print("\n" + "=" * 70)
    print("Trace History (To verify parallel tools were called):")
    for msg in chat.get_history():
        if msg.parts:
            for part in msg.parts:
                if part.function_call:
                    print(f"🔧 Tool Called: {part.function_call.name}")
                    for arg, val in part.function_call.args.items():
                        print(f"   - {arg}: {val}")

if __name__ == "__main__":
    main()
