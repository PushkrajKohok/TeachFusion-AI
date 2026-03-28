import os

# Base paths
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(PROJECT_ROOT, "data")
CHROMA_DB_DIR = os.path.join(DATA_DIR, "chroma_db")
PSYCHOLOGY_DOCS_DIR = os.path.join(DATA_DIR, "Psychology_Docs")

# Model configurations
# Model configurations
PSYC_IMPLEMENTER_MODEL = "models/gemini-2.5-flash"
COURSE_EXPERT_MODEL = "models/gemini-2.5-flash"
VISION_MODEL = "models/gemini-2.5-flash"
VIDEO_MODEL = "models/gemini-2.5-flash"
EMBEDDING_MODEL = "models/gemini-embedding-001"
IMAGE_GEN_MODEL = "imagen-4.0-generate-001"

# Vector Store configurations
COLLECTION_NAME = "psychology_course_materials"
COURSE_EXPERT_COLLECTION_NAME = "course_expert_materials"
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 200
