from fastapi import APIRouter, Depends, HTTPException
from typing import List
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend import models, schemas, auth
from backend.database import get_db

router = APIRouter()

@router.post("/create", response_model=schemas.CourseOut)
def create_course(
    course_in: schemas.CourseCreate, 
    db: Session = Depends(get_db), 
    current_user: models.Professor = Depends(auth.get_current_user)
):
    existing_course = db.query(models.Course).filter(models.Course.professor_id == current_user.id).first()
    if existing_course:
        raise HTTPException(status_code=400, detail="Professor can only create one course")
    
    new_course = models.Course(**course_in.dict(), professor_id=current_user.id)
    try:
        db.add(new_course)
        db.commit()
        db.refresh(new_course)
        return new_course
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Database integrity error")

@router.get("", response_model=List[schemas.CourseOut])
def get_courses(
    db: Session = Depends(get_db),
    current_user: models.Professor = Depends(auth.get_current_user)
):
    return db.query(models.Course).filter(models.Course.professor_id == current_user.id).all()
