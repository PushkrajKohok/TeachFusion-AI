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


# ---------------------------------------------------------------------------
# Core: call Gemini with the Super Agent's system prompt
# ---------------------------------------------------------------------------
SUPER_AGENT_MODEL = "gemini-2.5-pro"


def call_super_agent(prompt: str, course_id: int, course_name: str,
                     course_description: str, materials_text: str) -> str:
    """
    Call Gemini directly using the Super Agent's system instruction.

    This mirrors exactly what the Super Agent does:
    - Uses the same model (gemini-2.5-pro)
    - Uses the same system instruction from TeachFusion-AI/shared/prompts/super_agent.py
    - Passes course context + materials + professor prompt

    The agent files in TeachFusion-AI/ are NOT imported or modified.
    """
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError(
            "GOOGLE_API_KEY not set. Add it to your .env file."
        )

    system_instruction = _load_super_agent_instruction()
    client = genai.Client(api_key=api_key)

    # Build the rich context message (same structure the Super Agent expects)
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

    response = client.models.generate_content(
        model=SUPER_AGENT_MODEL,
        contents=user_message,
        config={
            "system_instruction": system_instruction,
        },
    )
    return response.text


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
