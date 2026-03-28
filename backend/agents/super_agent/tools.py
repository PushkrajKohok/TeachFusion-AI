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

        # Dynamically determine the backend root path (3 levels up from this file)
        root_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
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


def generate_educational_video(prompt: str, aspect_ratio: str = "16:9") -> str:
    """Generate a high-quality educational video using Google's Veo AI model.

    The Super_Agent should call this tool when the professor specifically asks to 
    'create a video', 'generate a video', or 'visualize this in video' for a concept.
    The tool performs a long-running generation and returns a download link.

    Args:
        prompt: A highly descriptive prompt for the video generation. 
                e.g., 'Cinematic 4k animation of a human brain showing synaptic firing 
                during learning, futuristic style.'
        aspect_ratio: The aspect ratio of the video ('16:9', '9:16', or '1:1').
                      Default is '16:9'.

    Returns:
        str: On success, a message with DOWNLOAD_URL. On failure, an error message.
    """
    import os
    import time
    import uuid
    from google import genai

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return "Error: GOOGLE_API_KEY is not set. Cannot generate video."

    try:
        client = genai.Client(api_key=api_key)
        
        # Determine backend root path (backend/ directory)
        # tools.py is at backend/agents/super_agent/tools.py
        # dirname x3 on abspath: super_agent → agents → backend
        backend_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        video_dir = os.path.join(backend_path, "static", "videos")
        os.makedirs(video_dir, exist_ok=True)

        print(f"DEBUG [VIDEO]: Starting Veo video generation...", flush=True)
        print(f"DEBUG [VIDEO]: Prompt: {prompt[:80]}...", flush=True)
        
        # Try models in order of preference
        veo_models = ["veo-3.0-generate-preview", "veo-2.0-generate-001"]
        operation = None
        used_model = None

        for model_name in veo_models:
            try:
                print(f"DEBUG [VIDEO]: Trying model '{model_name}'...", flush=True)
                operation = client.models.generate_videos(
                    model=model_name,
                    prompt=prompt,
                    config={
                        "aspect_ratio": aspect_ratio,
                    }
                )
                used_model = model_name
                print(f"DEBUG [VIDEO]: Operation started with '{model_name}': {operation.name}", flush=True)
                break  # Success — stop trying
            except Exception as model_err:
                print(f"DEBUG [VIDEO]: Model '{model_name}' failed: {model_err}", flush=True)
                continue

        if operation is None:
            return ("Error: Video generation is not available with your current API key. "
                    "Ensure your Google AI API key has access to Veo models. "
                    "You may need to enable billing or use a Vertex AI key.")

        # Poll the operation until completion
        max_wait = 30  # ~5 minutes (30 * 10 seconds)
        waited = 0
        while not operation.done:
            if waited >= max_wait:
                return "TIMEOUT: Video generation exceeded 5 minutes. The video may still be processing on Google's servers."
            
            print(f"DEBUG [VIDEO]: Polling... round {waited+1}/{max_wait}", flush=True)
            time.sleep(10)
            try:
                operation = client.operations.get(operation)
            except Exception as poll_err:
                print(f"DEBUG [VIDEO]: Poll error: {poll_err}", flush=True)
                return f"Error during video polling: {str(poll_err)}"
            waited += 1

        # Access result
        print(f"DEBUG [VIDEO]: Generation complete! Extracting video...", flush=True)
        
        # Use operation.response for the completed result
        video_response = operation.response
        if not video_response or not video_response.generated_videos:
             return "Error: Video generation completed but no video was returned."

        generated_video = video_response.generated_videos[0]
        print(f"DEBUG [VIDEO]: Video object received, downloading...", flush=True)

        unique_id = uuid.uuid4().hex[:6]
        filename = f"educational_video_{unique_id}.mp4"
        abs_path = os.path.join(video_dir, filename)

        # Use the SDK's file downloader (handles auth + remote URIs)
        video_bytes = client.files.download(file=generated_video.video)
        with open(abs_path, "wb") as f:
            f.write(video_bytes)
        
        file_size = os.path.getsize(abs_path)
        print(f"DEBUG [VIDEO]: Saved '{filename}' ({file_size} bytes)", flush=True)

        return f"SUCCESS: Video created ({used_model}). DOWNLOAD_URL: /static/videos/{filename}"

    except Exception as e:
        print(f"DEBUG [VIDEO]: EXCEPTION: {type(e).__name__}: {e}", flush=True)
        return f"Error generating video: {str(e)}"


