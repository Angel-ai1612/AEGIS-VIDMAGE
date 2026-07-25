# 1. IMPORTS FIRST
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import uuid
import os
from dotenv import load_dotenv
from supabase import create_client, Client
from app.logic_sandwich import evaluate_frame, SessionState
import asyncio
from app.utils.ai_client import detect_deepfake

# 2. LOAD ENV VARIABLES
load_dotenv()

bitmind_key = os.getenv("BITMIND_API_KEY")
print(f"🔑 Bitmind Key Loaded: {'YES' if bitmind_key else 'NO'}")
print(f"🔑 Key starts with: {bitmind_key[:10] if bitmind_key else 'None'}")

# 3. CREATE THE APP INSTANCE (THIS MUST COME BEFORE USING @app)
app = FastAPI(title="AEGIS Backend", description="Shield against synthetic identity fraud.")

# 4. CORS MIDDLEWARE
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 5. SUPABASE CLIENT
supabase: Client = create_client(
    os.getenv("SUPABASE_URL"),
    os.getenv("SUPABASE_SERVICE_KEY")
)

# 6. REQUEST MODEL
class FramePayload(BaseModel):
    session_id: str
    image_base64: str

# 7. IN-MEMORY STORE
session_states = {}

# 8. ROUTES (THESE COME AFTER app IS DEFINED)
@app.get("/")
def read_root():
    return {"message": "AEGIS Shield is Online 🛡️"}
@app.post("/api/init-session")
def init_session(user_id: str = "anonymous"):
    try:
        session_id = str(uuid.uuid4())
        data = {
            "id": session_id,
            "user_id": user_id,  # Now accepts "anonymous" as TEXT
            "status": "PENDING"
        }
        supabase.table("sessions").insert(data).execute()
        session_states[session_id] = SessionState()
        return {"session_id": session_id, "status": "PENDING"}
    except Exception as e:
        print(f"🔥 Supabase Error: {e}")
        # Even if DB fails, return a session for testing
        session_id = str(uuid.uuid4())
        session_states[session_id] = SessionState()
        return {"session_id": session_id, "status": "PENDING", "warning": "DB not connected"}

@app.post("/api/upload-frame")
async def upload_frame(payload: FramePayload):
    if payload.session_id not in session_states:
        session_states[payload.session_id] = SessionState()
    
    state = session_states[payload.session_id]
    
    # --- REAL AI CALL ---
    fraud_score = await detect_deepfake(payload.image_base64)
    
    # If API fails, use fallback logic
    if fraud_score is None:
        fraud_score = 50.0  # Force MANUAL_REVIEW as safety
        print("⚠️ API Fallback: Forcing REVIEW for safety")
    
    # Run the Logic Sandwich
    verdict_result = state.add_frame(fraud_score)
    
    # Save to Supabase (with better error handling)
    try:
        # First check if session exists in DB
        session_check = supabase.table("sessions").select("id").eq("id", payload.session_id).execute()
        
        if session_check.data and len(session_check.data) > 0:
            # Session exists - insert frame
            frame_data = {
                "session_id": payload.session_id,
                "fraud_score": fraud_score,
                "verdict": verdict_result["verdict"]
            }
            supabase.table("frames").insert(frame_data).execute()
            
            # Update session status if enough frames
            final_verdict = state.get_final_verdict()
            if final_verdict != "REVIEW" and len(state.scores) > 5:
                supabase.table("sessions").update({"status": final_verdict}).eq("id", payload.session_id).execute()
        else:
            print("⚠️ Session not found in DB - skipping DB insert")
    except Exception as e:
        print(f"⚠️ DB Error: {e}")
    
    final_verdict = state.get_final_verdict()
    
    return {
        "session_id": payload.session_id,
        "frame_score": fraud_score,
        "frame_verdict": verdict_result["verdict"],
        "reason": verdict_result["reason"],
        "session_final_verdict": final_verdict,
        "total_frames_processed": len(state.scores)
    }