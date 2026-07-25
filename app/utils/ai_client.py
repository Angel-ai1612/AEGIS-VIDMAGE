import cv2
import numpy as np
import base64
import tempfile
import os
import httpx
from typing import Optional

BITMIND_API_KEY = os.getenv("BITMIND_API_KEY")
BITMIND_API_URL = "https://api.bitmind.ai/detect-video"

async def detect_deepfake(image_base64: str) -> Optional[float]:
    """
    Send a single frame as a 1‑frame video to Bitmind.
    Returns fraud score (0–100) or 50.0 on failure.
    """
    temp_video_path = None
    try:
        if "base64," in image_base64:
            image_base64 = image_base64.split("base64,")[1]

        # Decode base64 to image (numpy array)
        img_data = base64.b64decode(image_base64)
        np_arr = np.frombuffer(img_data, np.uint8)
        img = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        if img is None:
            print("⚠️ Failed to decode image")
            return 50.0

        # Create temp video file (1 frame)
        temp_video = tempfile.NamedTemporaryFile(suffix=".mp4", delete=False)
        temp_video_path = temp_video.name
        temp_video.close()

        height, width = img.shape[:2]
        fourcc = cv2.VideoWriter_fourcc(*'mp4v')
        out = cv2.VideoWriter(temp_video_path, fourcc, 1.0, (width, height))
        out.write(img)
        out.release()

        print(f"📹 Temp video created: {temp_video_path}")

        headers = {"Authorization": f"Bearer {BITMIND_API_KEY}"}

        async with httpx.AsyncClient(timeout=15.0) as client:
            with open(temp_video_path, "rb") as f:
                files = {"video": ("frame.mp4", f, "video/mp4")}
                response = await client.post(BITMIND_API_URL, files=files, headers=headers)

            print(f"📡 Status: {response.status_code}")

            if response.status_code == 200:
                data = response.json()
                confidence = data.get("confidence", 0.0)
                score = confidence * 100
                print(f"✅ Bitmind score: {score:.1f}")
                return float(score)
            else:
                print(f"❌ API error: {response.text[:200]}")
                return 50.0

    except Exception as e:
        print(f"❌ Bitmind error: {e}")
        return 50.0
    finally:
        if temp_video_path and os.path.exists(temp_video_path):
            os.remove(temp_video_path)