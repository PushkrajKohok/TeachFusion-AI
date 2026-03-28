"""
Tools for Super_Agent to consult its subordinate expert agents.
"""

import os
from google import genai

def consult_psychological_expert(query: str) -> str:
    """Consult Agent 1 (Psyc_Implementer) to get educational psychology and pedagogical theories.
    
    Args:
        query: Your specific question regarding learning science, motivation,
               assessment theory, or instructional design for this scenario.
               
    Returns:
        str: The detailed pedagogical recommendations from Agent 1.
    """
    from backend.agents.psyc_implementer.agent import root_agent as psyc_agent
    
    try:
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        chat = client.chats.create(
            model=psyc_agent.model,
            config={
                "system_instruction": psyc_agent.instruction,
                "tools": psyc_agent.tools,
            }
        )
        response = chat.send_message(query)
        return response.text
    except Exception as e:
        return f"Error contacting Psychology Expert: {str(e)}"


def consult_course_expert(query: str, course_id: str) -> str:
    """Consult Agent 2 (Course_Expert) to get facts, syllabi details, and course-specific constraints.
    
    Args:
        query: Your question regarding the professor's uploaded materials, assignments, or pacing.
        course_id: The exact course ID to query (e.g., 'HIST-101').
               
    Returns:
        str: The course-specific details retrieved and synthesized by Agent 2.
    """
    from backend.agents.course_expert.agent import root_agent as course_agent
    
    try:
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
        chat = client.chats.create(
            model=course_agent.model,
            config={
                "system_instruction": course_agent.instruction,
                "tools": course_agent.tools,
            }
        )
        
        # We explicitly enforce the course_id constraint in the prompt for Agent 2
        safe_query = f"[COURSE ID REQUIRED: {course_id}] {query}"
        response = chat.send_message(safe_query)
        return response.text
    except Exception as e:
        return f"Error contacting Course Expert: {str(e)}"




def create_presentation(slides_json: list[dict], filename: str) -> str:
    """Create a real downloadable PowerPoint (.pptx) presentation file.

    The Super_Agent MUST call this tool whenever the professor requests a
    presentation / slide deck / PPT.  The tool builds the file locally using
    python-pptx so no external credentials are needed.

    Args:
        slides_json: A list of slide dicts.  Each dict MUST have:
                     - "title" (str): The slide heading.
                     - "content" (str): Bullet-point body text for the slide.
                     Optional:
                     - "image_prompt" (str): A descriptive prompt for Nano Banana 2. You MUST provide 
                       this for EVERY slide to generate a relevant visual (e.g. 'minimalist 4k 
                       vector art diagram of classical conditioning'). Nano Banana 2 will inject it.
                     Provide at least 5–7 slides for a useful deck.
        filename:    A short human-readable name (no extension needed).
                     Example: "Intro_to_Psychology_Plan"

    Returns:
        str: On success a message containing DOWNLOAD_URL that the frontend
             uses to show a download button.  On failure an error string.
    """
    from pptx import Presentation
    from pptx.util import Inches, Pt, Emu
    from pptx.dml.color import RGBColor
    from pptx.enum.text import PP_ALIGN
    from google import genai
    from shared.constants import IMAGE_GEN_MODEL
    import uuid
    import os

    try:
        prs = Presentation()
        # Use widescreen 16:9
        prs.slide_width = Inches(13.333)
        prs.slide_height = Inches(7.5)

        root_path = "/Users/apple/Desktop/TeachFusion-AI/TeachFusion-AI/backend"
        # Setup GenAI client for Nano Banana 2
        client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

        for idx, slide_data in enumerate(slides_json):
            slide_layout = prs.slide_layouts[1]   # Title + Content
            slide = prs.slides.add_slide(slide_layout)

            # --- title ---
            title_ph = slide.shapes.title
            title_ph.text = slide_data.get("title", "Untitled Slide")
            for run in title_ph.text_frame.paragraphs[0].runs:
                run.font.size = Pt(32)
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x1A, 0x23, 0x7E)

            # --- body ---
            body_ph = slide.placeholders[1]
            body_ph.text = slide_data.get("content", "")
            for para in body_ph.text_frame.paragraphs:
                for run in para.runs:
                    run.font.size = Pt(18)

            # --- optional image generation ---
            image_prompt = slide_data.get("image_prompt")
            if image_prompt:
                try:
                    # Generate the visual via Nano Banana 2
                    img_response = client.models.generate_images(
                        model=IMAGE_GEN_MODEL,
                        prompt=image_prompt
                    )
                    
                    image_dir = os.path.join(root_path, "static", "images")
                    os.makedirs(image_dir, exist_ok=True)
                    
                    img_filename = f"slide_{idx}_{uuid.uuid4().hex[:6]}.png"
                    abs_img = os.path.join(image_dir, img_filename)
                    
                    img_response.generated_images[0].image.save(abs_img)
                    
                    # Embed the generated image into the slide
                    if os.path.exists(abs_img):
                        slide.shapes.add_picture(
                            abs_img, Inches(8.5), Inches(1.8), width=Inches(4)
                        )
                except Exception as img_e:
                    print(f"DEBUG: Error generating image for slide {idx}: {img_e}")

        # ---- save -----------------------------------------------------------
        output_dir = os.path.join(root_path, "static", "presentations")
        os.makedirs(output_dir, exist_ok=True)

        safe = "".join(c for c in filename if c.isalnum() or c in (" ", "_", "-")).strip()
        unique = f"{safe}_{uuid.uuid4().hex[:6]}.pptx"
        path = os.path.join(output_dir, unique)
        prs.save(path)

        return f"SUCCESS: Presentation created. DOWNLOAD_URL: /static/presentations/{unique}"
    except Exception as e:
        return f"Error creating presentation: {str(e)}"
