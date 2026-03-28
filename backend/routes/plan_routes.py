"""
Plan routes — calls Gemini API directly using the Super Agent's system prompt
loaded from the TeachFusion-AI repository. No agent code is modified or imported.
"""
import os
from pathlib import Path
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from google import genai
from dotenv import load_dotenv

from backend import models, schemas, auth
from backend.database import get_db

load_dotenv()

router = APIRouter()

# ---------------------------------------------------------------------------
# Locate TeachFusion-AI prompt files (read-only, never modified)
# ---------------------------------------------------------------------------
TEACHFUSION_ROOT = Path(__file__).resolve().parent.parent.parent  # TeachFusion-AI/
SUPER_AGENT_PROMPT_FILE = TEACHFUSION_ROOT / "shared" / "prompts" / "super_agent.py"

_cached_instruction = None


def _load_super_agent_instruction() -> str:
    """Read the AGENT_INSTRUCTION string from the TeachFusion-AI super_agent prompt file."""
    global _cached_instruction
    if _cached_instruction is not None:
        return _cached_instruction

    if not SUPER_AGENT_PROMPT_FILE.exists():
        raise FileNotFoundError(
            f"Super agent prompt not found at {SUPER_AGENT_PROMPT_FILE}. "
            "Make sure the TeachFusion-AI repo is present."
        )

    # Execute the prompt file in an isolated namespace to extract AGENT_INSTRUCTION
    namespace = {}
    exec(SUPER_AGENT_PROMPT_FILE.read_text(encoding="utf-8"), namespace)
    _cached_instruction = namespace.get("AGENT_INSTRUCTION", "")

    if not _cached_instruction:
        raise ValueError("AGENT_INSTRUCTION not found in super_agent.py")

    return _cached_instruction


# ---------------------------------------------------------------------------
# Helper: fetch all material text for a course
# ---------------------------------------------------------------------------
def get_course_materials(course_id: int, db: Session) -> str:
    """Fetch all materials for a course and combine into a single string."""
    materials = db.query(models.Material).filter(
        models.Material.course_id == course_id
    ).all()
    texts = [m.content for m in materials if m.content]
    return "\n\n".join(texts)


from backend.agents.super_agent.agent import root_agent

def call_super_agent(prompt: str, course_id: int, course_name: str,
                      course_description: str, materials_text: str) -> str:
    """
    Call the Super_Agent using the ADK orchestration.
    
    This enables full tool calling (consulting experts, creating PPTs, generating images).
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not set.")

    # Build the rich context message
    # Build the rich context message
    user_message = f"""
PROFESSOR'S REQUEST:
{prompt}

COURSE CONTEXT:
- Course Name: {course_name}
- Course Description: {course_description or 'Not provided'}
- Course ID: {course_id}

UPLOADED COURSE MATERIALS:
{materials_text[:10000] if materials_text else 'No materials uploaded yet.'}
"""
    print(f"DEBUG: Super_Agent User Message: {user_message[:200]}...")

    from google.genai import types as genai_types

    client = genai.Client(api_key=api_key)
    chat = client.chats.create(
        model=root_agent.model,
        config={
            "system_instruction": root_agent.instruction,
            "tools": root_agent.tools,
        }
    )

    # --- tool-execution loop --------------------------------------------------
    # The model may respond with function_call parts instead of text.
    # We execute those calls locally, feed the results back, and repeat
    # until the model produces a final text answer.
    # --------------------------------------------------------------------------
    # --------------------------------------------------------------------------
    MAX_TOOL_ROUNDS = 12          # safety limit
    tool_map = {t.__name__: t for t in root_agent.tools}
    MAX_RETRIES = 3

    for _retry in range(MAX_RETRIES):
        # Re-initialize the chat session for each retry
        chat = client.chats.create(
            model=root_agent.model,
            config={
                "system_instruction": root_agent.instruction,
                "tools": root_agent.tools,
            }
        )
        response = chat.send_message(user_message)
        
        should_retry = False
        for _round in range(MAX_TOOL_ROUNDS):
            # Check if the response contains text → we're done
            try:
                if response.text:
                    print(f"DEBUG: Final text received (round {_round}, retry {_retry})")
                    return response.text
            except Exception:
                pass  # .text raises when there are only function_call parts

            # Otherwise, look for function_call parts and execute them
            func_responses = []
            has_calls = False
            
            # Guard against safety-filtered or empty responses
            if not response.candidates or not response.candidates[0].content or not response.candidates[0].content.parts:
                print(f"DEBUG: Empty parts payload received (round {_round}, retry {_retry})")
                print(f"DEBUG RAW RESPONSE: {repr(response)}")
                if _round == 0:
                    should_retry = True
                    break
                else:
                    break

            for part in response.candidates[0].content.parts:
                if part.function_call:
                    has_calls = True
                    fn_name = part.function_call.name
                    fn_args = dict(part.function_call.args) if part.function_call.args else {}
                    print(f"DEBUG: Tool call → {fn_name}({list(fn_args.keys())})")

                    fn = tool_map.get(fn_name)
                    if fn:
                        try:
                            result = fn(**fn_args)
                        except Exception as exc:
                            result = f"Error executing {fn_name}: {exc}"
                    else:
                        result = f"Unknown tool: {fn_name}"

                    func_responses.append(
                        genai_types.Part.from_function_response(
                            name=fn_name,
                            response={"result": str(result)},
                        )
                    )

            if should_retry:
                break

            if not has_calls:
                # No text AND no function calls → bail with what we have
                break

            # Feed tool results back to the model
            response = chat.send_message(genai_types.Content(parts=func_responses))

        # Fallback: try to extract any text we can before deciding to retry
        if not should_retry:
            try:
                if hasattr(response, 'text') and response.text:
                    return response.text
            except Exception:
                pass
            return "Agent finished without final text."
        
        print(f"DEBUG: Retrying request due to empty parts payload. Retry {_retry+1}/{MAX_RETRIES}")

    raise Exception("The agent returned an empty response multiple times (possibly blocked by safety filters on your input).")



# ---------------------------------------------------------------------------
# POST /plan/generate-plan
# ---------------------------------------------------------------------------
@router.post("/generate-plan", response_model=schemas.PlanOut)
def generate_plan(
    plan_req: schemas.PlanGenerate,
    db: Session = Depends(get_db),
    current_user: models.Professor = Depends(auth.get_current_user),
):
    # 1. Verify course ownership
    course = db.query(models.Course).filter(
        models.Course.id == plan_req.course_id,
        models.Course.professor_id == current_user.id,
    ).first()
    if not course:
        raise HTTPException(status_code=400, detail="Course not found")

    # 2. Fetch materials
    materials_text = get_course_materials(course.id, db)

    # 3. Call Gemini with the Super Agent prompt
    try:
        result = call_super_agent(
            prompt=plan_req.prompt,
            course_id=course.id,
            course_name=course.name,
            course_description=course.description or "",
            materials_text=materials_text,
        )
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    # 4. Store in DB
    plan = db.query(models.Plan).filter(
        models.Plan.course_id == course.id
    ).first()
    if not plan:
        plan = models.Plan(course_id=course.id)
        db.add(plan)

    plan.content = result
    db.commit()
    db.refresh(plan)
    return plan


# ---------------------------------------------------------------------------
# GET /plan/{course_id}
# ---------------------------------------------------------------------------
@router.get("/{course_id}", response_model=schemas.PlanOut)
def get_plan(
    course_id: int,
    db: Session = Depends(get_db),
    current_user: models.Professor = Depends(auth.get_current_user),
):
    course = db.query(models.Course).filter(
        models.Course.id == course_id,
        models.Course.professor_id == current_user.id,
    ).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    plan = db.query(models.Plan).filter(
        models.Plan.course_id == course.id
    ).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not generated yet")
    return plan


# ---------------------------------------------------------------------------
# PUT /plan/update
# ---------------------------------------------------------------------------
@router.put("/update", response_model=schemas.PlanOut)
def update_plan(
    plan_update: schemas.PlanUpdate,
    db: Session = Depends(get_db),
    current_user: models.Professor = Depends(auth.get_current_user),
):
    # 1. Verify course ownership
    course = db.query(models.Course).filter(
        models.Course.id == plan_update.course_id,
        models.Course.professor_id == current_user.id,
    ).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")

    plan = db.query(models.Plan).filter(
        models.Plan.course_id == course.id
    ).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not generated yet")

    # 2. Fetch materials for context
    materials_text = get_course_materials(course.id, db)

    # 3. Build refinement prompt including previous output
    refinement_prompt = f"""
REFINEMENT REQUEST:
{plan_update.prompt}

PREVIOUS OUTPUT (refine this):
{plan.content[:6000] if plan.content else 'No previous output.'}
"""

    # 4. Call Gemini again
    try:
        result = call_super_agent(
            prompt=refinement_prompt,
            course_id=course.id,
            course_name=course.name,
            course_description=course.description or "",
            materials_text=materials_text,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent error: {str(e)}")

    # 5. Replace plan content
    plan.content = result
    db.commit()
    db.refresh(plan)
    return plan
