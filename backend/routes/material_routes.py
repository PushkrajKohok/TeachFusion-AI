from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from backend import models, schemas, auth
from backend.database import get_db
from backend.utils.file_parser import extract_text

router = APIRouter()

@router.post("/upload-material")
async def upload_material(
    course_id: int = Form(...),
    file: UploadFile = File(...), 
    db: Session = Depends(get_db), 
    current_user: models.Professor = Depends(auth.get_current_user)
):
    course = db.query(models.Course).filter(
        models.Course.id == course_id, 
        models.Course.professor_id == current_user.id
    ).first()
    if not course:
        raise HTTPException(status_code=400, detail="Course not found or unauthorized.")
    
    contents = await file.read()
    try:
        text = extract_text(contents, file.filename)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    material = models.Material(course_id=course.id, filename=file.filename, content=text)
    db.add(material)
    db.commit()
    db.refresh(material)
    
    return {"message": "Successfully uploaded", "filename": material.filename}
