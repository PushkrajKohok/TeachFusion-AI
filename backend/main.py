from fastapi import FastAPI
from backend.database import engine
from backend import models
from backend.routes import auth_routes, course_routes, material_routes, plan_routes

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="Backend API")

app.include_router(auth_routes.router, tags=["auth"])
app.include_router(course_routes.router, prefix="/course", tags=["course"])
app.include_router(material_routes.router, tags=["material"])
app.include_router(plan_routes.router, prefix="/plan", tags=["plan"])
