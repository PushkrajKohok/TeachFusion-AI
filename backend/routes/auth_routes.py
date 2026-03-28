from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from backend import models, schemas, auth
from backend.database import get_db

router = APIRouter()

@router.post("/register", response_model=schemas.ProfessorOut)
def register(user_in: schemas.ProfessorCreate, db: Session = Depends(get_db)):
    hashed_pwd = auth.get_password_hash(user_in.password)
    new_user = models.Professor(name=user_in.name, email=user_in.email, password=hashed_pwd)
    try:
        db.add(new_user)
        db.commit()
        db.refresh(new_user)
        return new_user
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Email already registered")

@router.post("/login", response_model=schemas.Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.Professor).filter(models.Professor.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Incorrect email or password")
    
    access_token = auth.create_access_token(data={"sub": user.email})
    return {"access_token": access_token, "token_type": "bearer"}
