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


def generate_educational_video(
    prompt: str = "",
    narration_script: str = "",
    scenes_json: str = "",
    aspect_ratio: str = "16:9"
) -> str:
    """Generate a high-quality educational video WITH synchronized audio narration
    using Google's Veo AI model. Supports both single-scene and multi-scene modes.

    The Super_Agent MUST call this tool when the professor asks to 'create a video',
    'generate a video', or 'visualize this in video'. 
    
    For SHORT videos (single concept): provide prompt + narration_script.
    For LONGER multi-scene videos: provide the scenes_json parameter instead.

    IMPORTANT: For educational videos, ALWAYS prefer multi-scene mode by providing
    scenes_json with 3-6 scenes. This produces longer, more comprehensive
    videos (30-60 seconds) instead of short 8-second clips.

    Args:
        prompt: (Single-scene mode) A descriptive visual prompt for the video.
                Only used if scenes_json is not provided.
        narration_script: (Single-scene mode) Spoken narration text.
                Only used if scenes_json is not provided.
        scenes_json: (Multi-scene mode — PREFERRED) A JSON string containing a list
                of scene objects. Each object MUST have:
                - "visual" (str): What the scene should show visually.
                - "narration" (str): What the narrator says during this scene.
                Example value:
                '[{"visual": "Intro scene with title card and topic name", "narration": "Welcome to our lesson on async await."}, {"visual": "Animation of a conveyor belt stopping when a heavy box arrives", "narration": "When a long task blocks the main thread, your app freezes."}, {"visual": "Summary scene with bullet points floating in", "narration": "In summary, async await keeps your app responsive."}]'
        aspect_ratio: The aspect ratio ('16:9', '9:16', or '1:1'). Default '16:9'.

    Returns:
        str: On success, a message with DOWNLOAD_URL. On failure, an error message.
    """
    import os
    import time
    import uuid
    import json
    from google import genai

    api_key = os.getenv("GOOGLE_API_KEY")
    if not api_key:
        return "Error: GOOGLE_API_KEY is not set. Cannot generate video."

    # Parse scenes_json if provided
    scenes = None
    if scenes_json and scenes_json.strip():
        # Clean potential markdown backticks
        clean_json = scenes_json.strip()
        if clean_json.startswith("```json"):
            clean_json = clean_json[7:]
        if clean_json.startswith("```"):
            clean_json = clean_json[3:]
        if clean_json.endswith("```"):
            clean_json = clean_json[:-3]
        clean_json = clean_json.strip()

        try:
            scenes = json.loads(clean_json)
            if not isinstance(scenes, list):
                scenes = None
                print("DEBUG [VIDEO]: scenes_json was not a list, falling back to single-scene", flush=True)
        except json.JSONDecodeError as je:
            print(f"DEBUG [VIDEO]: Failed to parse scenes_json: {je} \nString was: {clean_json[:100]}", flush=True)
            scenes = None

    # Write a quick status to a log file so we can debug without the terminal
    with open("video_debug.log", "a") as logf:
        logf.write(f"[{time.strftime('%X')}] Video tool called. Scenes found: {len(scenes) if scenes else 0}\n")

    try:
        client = genai.Client(api_key=api_key)

        # Determine backend root path
        backend_path = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        video_dir = os.path.join(backend_path, "static", "videos")
        os.makedirs(video_dir, exist_ok=True)

        # ============================================================
        # MULTI-SCENE MODE (preferred for educational videos)
        # ============================================================
        if scenes and isinstance(scenes, list) and len(scenes) > 0:
            print(f"DEBUG [VIDEO]: Multi-scene mode with {len(scenes)} scenes", flush=True)
            from backend.agents.super_agent.video_pipeline import generate_multi_segment_video
            return generate_multi_segment_video(
                scenes=scenes,
                client=client,
                video_dir=video_dir,
                aspect_ratio=aspect_ratio
            )

        # ============================================================
        # SINGLE-SCENE MODE (fallback / simple requests)
        # ============================================================
        if not prompt:
            return "Error: No prompt or scenes provided."

        # Build enhanced prompt with narration cues
        if narration_script:
            full_prompt = (
                f"{prompt}\n\n"
                f"AUDIO/NARRATION: A clear, professional narrator speaks throughout "
                f"the video, perfectly synchronized with the visuals. "
                f"The narrator says: \"{narration_script}\""
            )
        else:
            full_prompt = prompt

        print(f"DEBUG [VIDEO]: Single-scene mode", flush=True)
        print(f"DEBUG [VIDEO]: Visual: {prompt[:80]}...", flush=True)
        if narration_script:
            print(f"DEBUG [VIDEO]: Narration: {narration_script[:80]}...", flush=True)

        # Try models in order
        veo_models = ["veo-3.1-generate-preview", "veo-3.0-generate-preview", "veo-2.0-generate-001"]
        operation = None
        used_model = None

        for model_name in veo_models:
            try:
                print(f"DEBUG [VIDEO]: Trying '{model_name}'...", flush=True)
                operation = client.models.generate_videos(
                    model=model_name,
                    prompt=full_prompt,
                    config={"aspect_ratio": aspect_ratio}
                )
                used_model = model_name
                print(f"DEBUG [VIDEO]: Operation started: {operation.name}", flush=True)
                break
            except Exception as model_err:
                print(f"DEBUG [VIDEO]: Model '{model_name}' failed: {model_err}", flush=True)
                continue

        if operation is None:
            return ("Error: Video generation not available with your current API key. "
                    "Ensure Veo access is enabled.")

        # Poll
        max_wait = 30
        waited = 0
        while not operation.done:
            if waited >= max_wait:
                return "TIMEOUT: Video generation exceeded 5 minutes."
            print(f"DEBUG [VIDEO]: Polling... {waited+1}/{max_wait}", flush=True)
            time.sleep(10)
            try:
                operation = client.operations.get(operation)
            except Exception as poll_err:
                return f"Error during polling: {str(poll_err)}"
            waited += 1

        # Download
        print(f"DEBUG [VIDEO]: Generation complete, downloading...", flush=True)
        video_response = operation.response
        if not video_response or not video_response.generated_videos:
            return "Error: Video generation completed but no video returned."

        generated_video = video_response.generated_videos[0]
        unique_id = uuid.uuid4().hex[:6]
        filename = f"educational_video_{unique_id}.mp4"
        abs_path = os.path.join(video_dir, filename)

        video_bytes = client.files.download(file=generated_video.video)
        with open(abs_path, "wb") as f:
            f.write(video_bytes)

        file_size = os.path.getsize(abs_path)
        print(f"DEBUG [VIDEO]: Saved '{filename}' ({file_size} bytes)", flush=True)

        return f"SUCCESS: Video created ({used_model}). DOWNLOAD_URL: /static/videos/{filename}"

    except Exception as e:
        print(f"DEBUG [VIDEO]: EXCEPTION: {type(e).__name__}: {e}", flush=True)
        return f"Error generating video: {str(e)}"

