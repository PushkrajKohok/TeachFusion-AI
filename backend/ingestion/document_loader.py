"""
Document loader for Psychology_Docs.
Extracts text from PDFs (via PyMuPDF) and PPTX (via python-pptx).
"""

import os
import fitz  # PyMuPDF
from pptx import Presentation
from dataclasses import dataclass, field


@dataclass
class Document:
    """Represents a single loaded document with its text and metadata."""
    text: str
    metadata: dict = field(default_factory=dict)


def load_pdf(filepath: str) -> str:
    """Extract all text from a PDF file using PyMuPDF.
    
    Args:
        filepath: Absolute or relative path to the PDF.
    
    Returns:
        Extracted text as a single string.
    """
    try:
        doc = fitz.open(filepath)
        text_parts = []
        for page_num, page in enumerate(doc):
            page_text = page.get_text()
            if page_text.strip():
                text_parts.append(page_text)
        doc.close()
        return "\n\n".join(text_parts)
    except Exception as e:
        print(f"  ⚠️  Error loading PDF {filepath}: {e}")
        return ""


def load_pptx(filepath: str) -> str:
    """Extract all text from a PPTX file using python-pptx.
    
    Args:
        filepath: Absolute or relative path to the PPTX.
    
    Returns:
        Extracted text from all slides as a single string.
    """
    try:
        prs = Presentation(filepath)
        text_parts = []
        for slide_num, slide in enumerate(prs.slides):
            slide_texts = []
            for shape in slide.shapes:
                if shape.has_text_frame:
                    for paragraph in shape.text_frame.paragraphs:
                        para_text = paragraph.text.strip()
                        if para_text:
                            slide_texts.append(para_text)
            if slide_texts:
                text_parts.append(f"--- Slide {slide_num + 1} ---\n" + "\n".join(slide_texts))
        return "\n\n".join(text_parts)
    except Exception as e:
        print(f"  ⚠️  Error loading PPTX {filepath}: {e}")
        return ""


def load_all_documents(base_dir: str) -> list[Document]:
    """Walk through all week folders in Psychology_Docs and load all documents.
    
    Args:
        base_dir: Path to the Psychology_Docs directory.
    
    Returns:
        List of Document objects with extracted text and metadata.
    """
    documents = []
    supported_extensions = {".pdf", ".pptx"}
    
    # Sort week folders naturally (Week 1, Week 2, ..., Week 13)
    week_folders = sorted(
        [f for f in os.listdir(base_dir) if os.path.isdir(os.path.join(base_dir, f)) and f.startswith("Week")],
        key=lambda x: int(x.split()[-1])
    )
    
    for week_folder in week_folders:
        week_path = os.path.join(base_dir, week_folder)
        week_number = week_folder.split()[-1]
        
        print(f"\n📂 Processing {week_folder}...")
        
        files = sorted(os.listdir(week_path))
        for filename in files:
            filepath = os.path.join(week_path, filename)
            ext = os.path.splitext(filename)[1].lower()
            
            if ext not in supported_extensions:
                continue
            
            print(f"  📄 Loading: {filename}")
            
            if ext == ".pdf":
                text = load_pdf(filepath)
            elif ext == ".pptx":
                text = load_pptx(filepath)
            else:
                continue
            
            if text.strip():
                doc = Document(
                    text=text,
                    metadata={
                        "week": week_number,
                        "week_folder": week_folder,
                        "filename": filename,
                        "source_type": ext.replace(".", ""),
                        "filepath": filepath,
                    }
                )
                documents.append(doc)
                print(f"    ✅ Loaded ({len(text):,} chars)")
            else:
                print(f"    ⚠️  Skipped (no text extracted)")
    
    return documents
