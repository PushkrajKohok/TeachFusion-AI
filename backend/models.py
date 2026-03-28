from sqlalchemy import Column, Integer, String, Text, ForeignKey
from sqlalchemy.orm import relationship
from backend.database import Base

class Professor(Base):
    __tablename__ = "professors"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    email = Column(String, unique=True, index=True, nullable=False)
    password = Column(String, nullable=False)
    course = relationship("Course", back_populates="professor", uselist=False)

class Course(Base):
    __tablename__ = "courses"
    id = Column(Integer, primary_key=True, index=True)
    professor_id = Column(Integer, ForeignKey("professors.id"), unique=True)
    name = Column(String, nullable=False)
    description = Column(Text)
    professor = relationship("Professor", back_populates="course")
    materials = relationship("Material", back_populates="course")
    plan = relationship("Plan", back_populates="course", uselist=False)

class Material(Base):
    __tablename__ = "materials"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"))
    filename = Column(String, nullable=False)
    content = Column(Text)
    course = relationship("Course", back_populates="materials")

class Plan(Base):
    __tablename__ = "plans"
    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("courses.id"), unique=True)
    content = Column(Text)
    course = relationship("Course", back_populates="plan")
