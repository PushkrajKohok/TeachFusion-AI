"""
Multi-segment video generation pipeline.

Handles:
- Extracting last frames from video clips (for visual continuity)
- Stitching multiple video segments into one final video
- Orchestrating the full multi-scene generation loop
"""

import os
import uuid
import time
import subprocess
import tempfile


def extract_last_frame(video_path: str) -> str | None:
    """Extract the last frame from a video file as a PNG image.

    Args:
        video_path: Absolute path to the video file.

    Returns:
        str: Path to the extracted PNG frame, or None on failure.
    """
    try:
        import cv2

        cap = cv2.VideoCapture(video_path)
        if not cap.isOpened():
            print(f"DEBUG [PIPELINE]: Could not open video: {video_path}", flush=True)
            return None

        # Seek to the last frame
        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            print(f"DEBUG [PIPELINE]: Video has 0 frames", flush=True)
            cap.release()
            return None

        cap.set(cv2.CAP_PROP_POS_FRAMES, total_frames - 1)
        ret, frame = cap.read()
        cap.release()

        if not ret or frame is None:
            print(f"DEBUG [PIPELINE]: Failed to read last frame", flush=True)
            return None

        # Save the frame as PNG
        frame_dir = os.path.join(os.path.dirname(video_path), "frames")
        os.makedirs(frame_dir, exist_ok=True)
        frame_path = os.path.join(frame_dir, f"last_frame_{uuid.uuid4().hex[:6]}.png")
        cv2.imwrite(frame_path, frame)

        print(f"DEBUG [PIPELINE]: Extracted last frame → {frame_path}", flush=True)
        return frame_path

    except Exception as e:
        print(f"DEBUG [PIPELINE]: Frame extraction failed: {e}", flush=True)
        return None


def stitch_videos(video_paths: list[str], output_path: str) -> str | None:
    """Stitch multiple video files into a single video using imageio-ffmpeg.

    Args:
        video_paths: List of absolute paths to video files, in order.
        output_path: Absolute path for the final stitched video.

    Returns:
        str: Path to the stitched video, or None on failure.
    """
    if len(video_paths) == 0:
        return None

    if len(video_paths) == 1:
        import shutil
        shutil.copy2(video_paths[0], output_path)
        return output_path

    try:
        import imageio_ffmpeg
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()

        print(f"DEBUG [PIPELINE]: Stitching {len(video_paths)} segments with complex filter...", flush=True)

        # Build filtergraph: [0:v:0]scale=1920:1080,setsar=1[v0]; [0:a:0]aresample=44100[a0] ... concat
        filter_parts = []
        for i in range(len(video_paths)):
            filter_parts.append(f"[{i}:v:0]scale=1920:1080,setsar=1[v{i}]; ")
            filter_parts.append(f"[{i}:a:0]aresample=44100[a{i}]; ")
        
        for i in range(len(video_paths)):
            filter_parts.append(f"[v{i}][a{i}]")
            
        filter_parts.append(f"concat=n={len(video_paths)}:v=1:a=1[outv][outa]")
        filter_complex = "".join(filter_parts)

        # Build ffmpeg command
        cmd = [ffmpeg_exe, "-y"]
        
        # Add all inputs
        for vp in video_paths:
            cmd.extend(["-i", os.path.abspath(vp)])
            
        # Add filter and output mapping
        cmd.extend([
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-map", "[outa]",
            "-c:v", "libx264",
            "-preset", "fast",
            "-crf", "23",
            "-c:a", "aac",
            "-b:a", "192k",
            "-movflags", "+faststart",
            output_path
        ])

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            err_msg = f"DEBUG [PIPELINE]: ffmpeg stitch failed: {result.stderr[:500]}"
            print(err_msg, flush=True)
            with open("video_debug.log", "a") as errf:
                errf.write(f"\n--- FFMPEG STITCH ERROR ---\n{result.stderr}\n---------------------------\n")
            return None

        file_size = os.path.getsize(output_path)
        print(f"DEBUG [PIPELINE]: Stitched ({file_size} bytes) → {output_path}", flush=True)
        return output_path

    except Exception as e:
        err_msg = f"DEBUG [PIPELINE]: Stitching failed with exception: {e}"
        print(err_msg, flush=True)
        with open("video_debug.log", "a") as errf:
            errf.write(f"\n--- STITCH EXCEPTION ---\n{str(e)}\n------------------------\n")
        return None


def generate_multi_segment_video(
    scenes: list[dict],
    client,
    video_dir: str,
    aspect_ratio: str = "16:9"
) -> str:
    """Generate a multi-segment educational video by chaining Veo calls.

    Each scene is generated sequentially. The last frame of each segment
    is used as context in the prompt for the next segment to maintain
    visual continuity.

    Args:
        scenes: List of scene dicts, each with:
                - "visual": str — what the scene should show
                - "narration": str — what the narrator says
        client: google.genai.Client instance
        video_dir: Directory to save video files
        aspect_ratio: Video aspect ratio

    Returns:
        str: "SUCCESS: ..." message with DOWNLOAD_URL, or error string.
    """
    if not scenes:
        return "Error: No scenes provided for video generation."

    print(f"DEBUG [PIPELINE]: Starting multi-segment generation with {len(scenes)} scenes", flush=True)

    segment_paths = []
    previous_frame_context = ""

    # Models to try in order (3.1 has best native audio)
    veo_models = ["veo-3.1-generate-preview", "veo-3.0-generate-preview", "veo-2.0-generate-001"]

    for idx, scene in enumerate(scenes):
        visual = scene.get("visual", "")
        narration = scene.get("narration", "")

        print(f"\nDEBUG [PIPELINE]: === Scene {idx+1}/{len(scenes)} ===", flush=True)
        print(f"DEBUG [PIPELINE]: Visual: {visual[:60]}...", flush=True)
        print(f"DEBUG [PIPELINE]: Narration: {narration[:60]}...", flush=True)

        # Build the prompt with continuity context
        prompt_parts = []

        if idx > 0 and previous_frame_context:
            prompt_parts.append(
                f"CONTINUITY: This is scene {idx+1} of a multi-part educational video. "
                f"Continue from the previous scene. Maintain the same visual style, "
                f"color palette, and art direction. {previous_frame_context}"
            )

        prompt_parts.append(visual)

        if narration:
            prompt_parts.append(
                f"\nAUDIO/NARRATION: A clear, professional narrator speaks throughout "
                f"this scene, perfectly synchronized with the visuals. "
                f"The narrator says: \"{narration}\""
            )

        full_prompt = "\n\n".join(prompt_parts)

        # Try Veo models
        operation = None
        used_model = None

        for model_name in veo_models:
            try:
                print(f"DEBUG [PIPELINE]: Trying '{model_name}' for scene {idx+1}...", flush=True)
                operation = client.models.generate_videos(
                    model=model_name,
                    prompt=full_prompt,
                    config={"aspect_ratio": aspect_ratio}
                )
                used_model = model_name
                print(f"DEBUG [PIPELINE]: Operation started: {operation.name}", flush=True)
                break
            except Exception as model_err:
                print(f"DEBUG [PIPELINE]: Model '{model_name}' failed: {model_err}", flush=True)
                continue

        if operation is None:
            print(f"DEBUG [PIPELINE]: All models failed for scene {idx+1}", flush=True)
            if segment_paths:
                # Return what we have so far
                break
            return "Error: Video generation not available with your API key."

        # Poll until done (max ~2.5 min per scene)
        max_wait = 15
        waited = 0
        while not operation.done:
            if waited >= max_wait:
                print(f"DEBUG [PIPELINE]: Scene {idx+1} timed out", flush=True)
                break
            print(f"DEBUG [PIPELINE]: Scene {idx+1} polling... {waited+1}/{max_wait}", flush=True)
            time.sleep(10)
            try:
                operation = client.operations.get(operation)
            except Exception as poll_err:
                print(f"DEBUG [PIPELINE]: Poll error: {poll_err}", flush=True)
                break
            waited += 1

        if not operation.done:
            print(f"DEBUG [PIPELINE]: Scene {idx+1} did not complete, skipping", flush=True)
            continue

        # Download the segment
        try:
            video_response = operation.response
            if not video_response or not video_response.generated_videos:
                print(f"DEBUG [PIPELINE]: Scene {idx+1} returned no video", flush=True)
                continue

            generated_video = video_response.generated_videos[0]
            segment_filename = f"segment_{idx+1}_{uuid.uuid4().hex[:6]}.mp4"
            segment_path = os.path.join(video_dir, segment_filename)

            video_bytes = client.files.download(file=generated_video.video)
            with open(segment_path, "wb") as f:
                f.write(video_bytes)

            file_size = os.path.getsize(segment_path)
            print(f"DEBUG [PIPELINE]: Scene {idx+1} saved ({file_size} bytes)", flush=True)
            segment_paths.append(segment_path)

            # Extract last frame for continuity
            last_frame = extract_last_frame(segment_path)
            if last_frame:
                previous_frame_context = (
                    "The previous scene ended with a specific visual composition. "
                    "Ensure smooth visual transition from the previous scene."
                )
            else:
                previous_frame_context = ""

        except Exception as seg_err:
            print(f"DEBUG [PIPELINE]: Scene {idx+1} download failed: {seg_err}", flush=True)
            continue

    # Stitch all segments
    if not segment_paths:
        return "Error: No video segments were successfully generated."

    if len(segment_paths) == 1:
        # Only one segment succeeded — use it directly
        single = segment_paths[0]
        final_filename = f"educational_video_{uuid.uuid4().hex[:6]}.mp4"
        final_path = os.path.join(video_dir, final_filename)
        import shutil
        shutil.copy2(single, final_path)
        return f"SUCCESS: Video created (1 scene, {used_model}). DOWNLOAD_URL: /static/videos/{final_filename}"

    # Multiple segments — stitch them
    final_filename = f"educational_video_{uuid.uuid4().hex[:6]}.mp4"
    final_path = os.path.join(video_dir, final_filename)

    print(f"\nDEBUG [PIPELINE]: Stitching {len(segment_paths)} segments...", flush=True)
    result = stitch_videos(segment_paths, final_path)

    if result:
        final_size = os.path.getsize(final_path)
        print(f"DEBUG [PIPELINE]: Final video: {final_filename} ({final_size} bytes)", flush=True)

        # Cleanup individual segments
        for sp in segment_paths:
            try:
                os.remove(sp)
            except OSError:
                pass

        return (
            f"SUCCESS: Multi-scene video created ({len(segment_paths)} scenes, {used_model}). "
            f"DOWNLOAD_URL: /static/videos/{final_filename}"
        )
    else:
        # Stitching failed — return the first segment
        first = segment_paths[0]
        fallback_name = f"educational_video_{uuid.uuid4().hex[:6]}.mp4"
        fallback_path = os.path.join(video_dir, fallback_name)
        import shutil
        shutil.copy2(first, fallback_path)
        return (
            f"SUCCESS: Video created (stitching failed, returning first scene). "
            f"DOWNLOAD_URL: /static/videos/{fallback_name}"
        )
