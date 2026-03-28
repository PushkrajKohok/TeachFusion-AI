from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from backend import models, schemas, auth
from backend.database import get_db

router = APIRouter()

# External agent function placeholders per requirements
def agent1(course_name: str, description: str, prompt: str) -> str:
    return f"strategy_output based on prompt: {prompt}"

def agent2(teaching_strategies: str, materials_text: str) -> str:
    return "draft_plan_output"

def agent3(plan: str) -> str:
    return "final_optimized_plan"

@router.post("/generate-plan", response_model=schemas.PlanOut)
def generate_plan(
    plan_req: schemas.PlanGenerate,
    db: Session = Depends(get_db), 
    current_user: models.Professor = Depends(auth.get_current_user)
):
    course = db.query(models.Course).filter(
        models.Course.id == plan_req.course_id, 
        models.Course.professor_id == current_user.id
    ).first()
    if not course:
        raise HTTPException(status_code=400, detail="Course not found")
        
    materials = db.query(models.Material).filter(models.Material.course_id == course.id).all()
    all_materials_text = "\n\n".join([m.content for m in materials if m.content])

    # 1. Get course + materials
    # 2. Call agent1
    strategies = agent1(course.name, course.description or "", plan_req.prompt)
    # 3. Call agent2
    draft_plan = agent2(strategies, all_materials_text)
    # 4. Call agent3
    final_plan = agent3(draft_plan)
    
    # 5. Store final plan in DB
    plan = db.query(models.Plan).filter(models.Plan.course_id == course.id).first()
    if not plan:
        plan = models.Plan(course_id=course.id)
        db.add(plan)
        
    plan.content = final_plan
    db.commit()
    db.refresh(plan)
    return plan

@router.get("/{course_id}", response_model=schemas.PlanOut)
def get_plan(
    course_id: int, 
    db: Session = Depends(get_db), 
    current_user: models.Professor = Depends(auth.get_current_user)
):
    course = db.query(models.Course).filter(models.Course.id == course_id, models.Course.professor_id == current_user.id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
        
    plan = db.query(models.Plan).filter(models.Plan.course_id == course.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not generated yet")
    return plan

@router.put("/update", response_model=schemas.PlanOut)
def update_plan(
    plan_update: schemas.PlanUpdate, 
    db: Session = Depends(get_db), 
    current_user: models.Professor = Depends(auth.get_current_user)
):
    course = db.query(models.Course).filter(
        models.Course.id == plan_update.course_id, 
        models.Course.professor_id == current_user.id
    ).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
        
    plan = db.query(models.Plan).filter(models.Plan.course_id == course.id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not generated yet")
        
    # Appending or recreating content based on the updated prompt using our agents
    strategies = agent1(course.name, course.description or "", plan_update.prompt)
    draft_plan = agent2(strategies, "Using existing materials")
    final_plan = agent3(draft_plan)
        
    plan.content = plan.content + f"\n\n--- Updated via: {plan_update.prompt} ---\n{final_plan}"
    db.commit()
    db.refresh(plan)
    return plan
