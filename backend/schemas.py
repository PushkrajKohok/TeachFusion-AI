from pydantic import BaseModel, EmailStr
from typing import Optional

class ProfessorCreate(BaseModel):
    name: str
    email: EmailStr
    password: str

class ProfessorOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    class Config:
        from_attributes = True

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    email: Optional[str] = None

class CourseCreate(BaseModel):
    name: str
    description: Optional[str] = None

class CourseOut(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    professor_id: int
    class Config:
        from_attributes = True

class MaterialOut(BaseModel):
    id: int
    filename: str
    course_id: int
    content: str
    class Config:
        from_attributes = True

class PlanGenerate(BaseModel):
    course_id: int
    prompt: str

class PlanUpdate(BaseModel):
    course_id: int
    prompt: str

class PlanOut(BaseModel):
    id: int
    course_id: int
    content: Optional[str] = None
    class Config:
        from_attributes = True
