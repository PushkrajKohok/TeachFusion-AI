import os
import time
from dotenv import load_dotenv
from backend.agents.super_agent.tools import generate_educational_video

def test_video_generation():
    # Load environment variables (API Key)
    load_dotenv()
    
    if not os.getenv("GOOGLE_API_KEY"):
        print("❌ Error: GOOGLE_API_KEY not found in .env file")
        return

    print("🚀 Starting AI Video Generation Test...")
    print("🎬 Prompt: 'A 5-second cinematic micro-animation of a neural network activating.'")
    
    try:
        # Call the tool directly
        # Note: This might take 1-3 minutes as it polls the Veo API
        result = generate_educational_video(
            prompt="A 5-second cinematic micro-animation of a neural network activating, futuristic blue glow, 4k.",
            aspect_ratio="16:9"
        )
        
        print(f"\n✅ Result: {result}")
        
        if "DOWNLOAD_URL" in result:
            # Extract path to verify file exists
            relative_path = result.split("DOWNLOAD_URL: ")[1]
            # Convert /static/videos/filename.mp4 to local path
            filename = os.path.basename(relative_path)
            
            backend_dir = os.path.dirname(os.path.abspath(__file__))
            abs_path = os.path.join(backend_dir, "backend", "static", "videos", filename)
            
            if os.path.exists(abs_path):
                print(f"📂 File verified at: {abs_path}")
                print(f"📏 Size: {os.path.getsize(abs_path)} bytes")
            else:
                print(f"❌ File not found at expected path: {abs_path}")
        else:
            print("❌ Video generation failed or timed out.")

    except Exception as e:
        print(f"❌ Unexpected Error: {str(e)}")

if __name__ == "__main__":
    test_video_generation()
