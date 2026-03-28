from typing import List
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session
from backend import models, schemas, auth
from backend.database import get_db
from backend.utils.file_parser import extract_text

router = APIRouter()

@router.post("/upload-material")
async def upload_material(
    course_id: int = Form(...),
    files: List[UploadFile] = File(...), 
    db: Session = Depends(get_db), 
    current_user: models.Professor = Depends(auth.get_current_user)
):
    course = db.query(models.Course).filter(
        models.Course.id == course_id, 
        models.Course.professor_id == current_user.id
    ).first()
    if not course:
        raise HTTPException(status_code=400, detail="Course not found or unauthorized.")
    
    uploaded_filenames = []
    for file in files:
        contents = await file.read()
        try:
            text = extract_text(contents, file.filename)
            material = models.Material(course_id=course.id, filename=file.filename, content=text)
            db.add(material)
            uploaded_filenames.append(file.filename)
        except ValueError as e:
            # Skip invalid files or handle error
            continue
            
    db.commit()
    
    return {
        "message": f"Successfully uploaded {len(uploaded_filenames)} files", 
        "filenames": uploaded_filenames
    }
