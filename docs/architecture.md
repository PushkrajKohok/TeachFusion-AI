# TeachFusion-AI Architecture

The TeachFusion-AI platform uses a multi-agent backend powered by Google's Agent Development Kit (ADK) and Gemini. Information retrieval is powered by a RAG (Retrieval-Augmented Generation) pipeline over course materials (PDFs, PPTXs).

## Directory Structure

```text
TeachFusion-AI/
├── frontend/             # Frontend application (Next.js/React - planned)
├── backend/              # Middle-tier and Agent logic (FastAPI / ADK)
│   ├── agents/           # ADK Agents (e.g. psyc_implementer)
│   ├── ingestion/        # Document processing & embedding pipeline
│   ├── services/         # Shared backend services (e.g. ChromaDB vectorstore access)
│   └── requirements.txt  # Python dependencies
├── shared/               # Shared logic, prompts, and types
│   ├── prompts/          # Reusable system instructions for agents
│   └── constants.py      # Global configuration constants
├── data/                 # Raw data and vector databases (Not tracked in Git, except chroma_db/)
│   ├── chroma_db/        # Persistent ChromaDB vector database embeddings
│   └── Psychology_Docs/  # Raw PDF/PPTX course materials
├── docs/                 # Documentation
├── infra/                # Deployment and environment configuration
└── scripts/              # Setup and maintenance scripts
```

## Core Components

### 1. Agents (Google ADK)
Agents reside in `backend/agents/`. Each agent is a distinct folder containing its `agent.py` definition and specific `tools.py`.
- **Psyc_Implementer**: An expert psychology agent explicitly instructed to only answer questions by scanning the ChromaDB vector database via custom RAG tools. It uses `gemini-2.5-flash` for high-speed, cost-effective reasoning.

### 2. Ingestion Pipeline
Resides in `backend/ingestion/`. It handles extracting raw text from `data/Psychology_Docs/` files (using PyMuPDF for PDFs and python-pptx for PPTXs), chunking them into overlapping segments, passing them through `gemini-embedding-001` for vectorization, and saving them into the `data/chroma_db/` folder.
* **Command:** `python -m backend.ingestion.build_vectorstore` (run from the project root)

### 3. Vector Database (ChromaDB)
Stored in `data/chroma_db/`. The backend talks to ChromaDB via the `backend/services/vectorstore.py` shared service. The underlying raw documents (`Psychology_Docs`) are ignored by Git, but `chroma_db/` is pushed to GitHub, meaning the application is instantly functional on a fresh clone without needing to re-run document ingestion.

## Development Workflow
1. Use `scripts/setup.sh` to initialize the venv and install dependencies.
2. Ensure you have an active `.env` file at the root with `GOOGLE_API_KEY`.
3. To start the agent cluster: `cd backend/agents && adk web .`
