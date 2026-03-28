import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env BEFORE any other imports so GOOGLE_API_KEY is available everywhere
_env_path = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(_env_path)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from backend.database import engine
from backend import models
from backend.routes import auth_routes, course_routes, material_routes, plan_routes

# Ensure static directories exist
static_pres = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "presentations")
static_imgs = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "images")
static_vids = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "videos")
os.makedirs(static_pres, exist_ok=True)
os.makedirs(static_imgs, exist_ok=True)
os.makedirs(static_vids, exist_ok=True)

models.Base.metadata.create_all(bind=engine)

app = FastAPI(title="TeachFusion AI Backend")

# CORS — allow Next.js dev server
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static file mounts
app.mount("/static/presentations", StaticFiles(directory=static_pres), name="presentations")
app.mount("/static/images", StaticFiles(directory=static_imgs), name="images")
app.mount("/static/videos", StaticFiles(directory=static_vids), name="videos")

app.include_router(auth_routes.router, tags=["auth"])
app.include_router(course_routes.router, prefix="/course", tags=["course"])
app.include_router(material_routes.router, tags=["material"])
app.include_router(plan_routes.router, prefix="/plan", tags=["plan"])

