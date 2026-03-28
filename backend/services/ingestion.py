"""
Dynamic real-time ingestion service for the Course_Expert agent.
Processes multimodal files (Text, PDF, Images, Video) and pushes embeddings
to the isolated course collections.
"""

import os
import sys
import time
import uuid
import mimetypes
from pathlib import Path
from google import genai
from google.genai import types

root_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from shared.constants import VISION_MODEL, VIDEO_MODEL, CHUNK_SIZE, CHUNK_OVERLAP
from backend.services.vectorstore import get_course_expert_collection
from backend.ingestion.document_loader import load_pdf
from backend.ingestion.chunker import chunk_text
from dotenv import load_dotenv

load_dotenv(os.path.join(root_dir, ".env"))

def _get_genai_client():
    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY environment variable is not set.")
    return genai.Client(api_key=api_key)

def process_image(file_path: str) -> str:
    """Use Gemini Vision to extract a highly detailed text description of an image."""
    client = _get_genai_client()
    
    # Upload to Gemini File API
    print(f"Uploading image to Gemini: {file_path}")
    uploaded_file = client.files.upload(file=file_path)
    
    try:
        print(f"Analyzing image with {VISION_MODEL}...")
        prompt = (
            "You are an expert data extractor bridging multimodal content for an AI teaching assistant. "
            "Please provide an extremely detailed text description of this image. If there is text, "
            "transcribe it completely. If it's a diagram, chart, or graph, explain all data points "
            "and relationships clearly so a text-based search engine can easily find the concepts."
        )
        response = client.models.generate_content(
            model=VISION_MODEL,
            contents=[uploaded_file, prompt]
        )
        return response.text
    finally:
        print("Cleaning up Gemini file...")
        client.files.delete(name=uploaded_file.name)

def process_video(file_path: str) -> str:
    """Use Gemini Flash Lite to extract a transcript/summary of a video."""
    client = _get_genai_client()
    
    print(f"Uploading video to Gemini: {file_path}")
    uploaded_file = client.files.upload(file=file_path)
    
    try:
        # Wait for video processing to complete on Google's side
        print("Waiting for video processing...")
        while uploaded_file.state.name == "PROCESSING":
            time.sleep(2)
            uploaded_file = client.files.get(name=uploaded_file.name)
            
        if uploaded_file.state.name == "FAILED":
            raise Exception("Video processing failed on Gemini servers.")
            
        print(f"Analyzing video with {VIDEO_MODEL}...")
        prompt = (
            "You are an expert transcriber and summarizing agent for a university course. "
            "Provide a comprehensive textual summary and full transcript of the key points in this video. "
            "Include timestamps for major topics. Do not leave out any educational details, as this will "
            "be used to answer student questions."
        )
        response = client.models.generate_content(
            model=VIDEO_MODEL,
            contents=[uploaded_file, prompt]
        )
        return response.text
    finally:
        print("Cleaning up Gemini file...")
        client.files.delete(name=uploaded_file.name)

def process_uploaded_file(file_path: str, course_id: str, professor_id: str = "") -> dict:
    """
    Main entrypoint for real-time document ingestion.
    Processes the file, chunks it, embeds it into ChromaDB, and deletes the raw file.
    
    Args:
        file_path: Absolute path to the uploaded file.
        course_id: The ID of the course this file belongs to.
        professor_id: Optional ID of the professor uploading it.
        
    Returns:
        dict: Status report containing number of chunks embedded.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"File not found: {file_path}")
        
    mime_type, _ = mimetypes.guess_type(file_path)
    filename = os.path.basename(file_path)
    
    print(f"Processing uploaded file: {filename} ({mime_type}) for Course: {course_id}")
    
    extracted_text = ""
    
    # 1. Routing by file type
    try:
        if file_path.lower().endswith('.pdf'):
            docs = load_pdf(file_path)
            extracted_text = "\n\n".join([d.page_content for d in docs])
        elif mime_type and mime_type.startswith('image/'):
            extracted_text = process_image(file_path)
        elif mime_type and mime_type.startswith('video/'):
            extracted_text = process_video(file_path)
        elif mime_type and mime_type.startswith('text/'):
            with open(file_path, 'r', encoding='utf-8') as f:
                extracted_text = f.read()
        else:
            raise ValueError(f"Unsupported file type: {mime_type}")
            
        if not extracted_text.strip():
            raise ValueError("No text could be extracted from the file.")
            
        # 2. Chunking
        print("Chunking extracted text...")
        chunks = chunk_text(extracted_text, CHUNK_SIZE, CHUNK_OVERLAP)
        
        # 3. Prepare Metadata & IDs
        metadatas = []
        ids = []
        doc_id = str(uuid.uuid4())
        
        for i in range(len(chunks)):
            ids.append(f"{doc_id}_chunk_{i}")
            metadatas.append({
                "source": filename,
                "course_id": str(course_id),
                "professor_id": str(professor_id),
                "mime_type": str(mime_type),
                "chunk_index": i
            })
            
        # 4. Embed and Store
        print(f"Embedding {len(chunks)} chunks to ChromaDB...")
        collection = get_course_expert_collection()
        collection.add(
            documents=chunks,
            metadatas=metadatas,
            ids=ids
        )
        
        print("Ingestion successful.")
        
        return {
            "status": "success",
            "file": filename,
            "chunks_embedded": len(chunks),
            "course_id": course_id
        }
        
    finally:
        # 5. Clean up - always delete the raw file if it exists
        if os.path.exists(file_path):
            print(f"Deleting raw file from disk: {file_path}")
            os.remove(file_path)
