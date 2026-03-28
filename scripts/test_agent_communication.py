#!/usr/bin/env python3
"""
Test script to verify multi-agent communication.
We will ask the Course_Expert a question about a specific course that requires
it to consult the Psyc_Implementer.
"""

import os
import sys

root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(root_dir, ".env"))

from google import genai
from backend.agents.course_expert.agent import root_agent

def main():
    print("=" * 60)
    print("🤖 Testing Multi-Agent Consultation: Course_Expert -> Psyc_Implementer")
    print("=" * 60)
    
    # We will pretend the user is in HIST-101 (from our previous ingestion test)
    query = (
        "My course_id is HIST-101. Based on my uploaded syllabus, "
        "how would B.F. Skinner suggest I design my exams? "
        "Please consult your psychology expert colleague to find out what Skinner believed, "
        "and then connect it specifically to the content you see in my History syllabus."
    )
    
    print(f"\n🗣️  USER: {query}\n")
    
    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    
    chat = client.chats.create(
        model=root_agent.model,
        config={
            "system_instruction": root_agent.instruction,
            "tools": root_agent.tools,
            "temperature": 0.2, # Low temp for more deterministic tool calling
        }
    )
    
    # Enable automatic tool execution in the SDK
    print("⏳ Waiting for Course_Expert to think, search its database, and consult Psyc_Implementer...")
    response = chat.send_message(query)
    
    print("\n✅ COURSE_EXPERT RESPONSE:\n")
    print(response.text)
    
    print("\n" + "=" * 60)
    print("Trace History (To verify tools were called):")
    for msg in chat.get_history():
        if msg.parts:
            for part in msg.parts:
                if part.function_call:
                    print(f"🔧 Tool Called: {part.function_call.name}")
                    # Print arguments if any
                    for arg, val in part.function_call.args.items():
                        print(f"   - {arg}: {val}")
                elif part.function_response:
                    print(f"📥 Tool Returned: {part.function_response.name}")

if __name__ == "__main__":
    main()
