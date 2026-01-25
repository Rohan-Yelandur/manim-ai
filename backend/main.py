from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from generation import generate_manim_video, generate_script, generate_audio, stitch_video_and_audio

app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic model
class CreateVideo(BaseModel):
    query: str

import os
import uuid
from typing import Annotated
from fastapi import Header, HTTPException
from database import get_embedding, search_similar_videos, save_video_metadata, upload_video_to_storage, supabase

@app.post('/create-video')
def create_video(request: CreateVideo, authorization: Annotated[str | None, Header()] = None):
    # Verify User (Optional for generation if we want to allow guests, but currently App.js enforces it)
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization Header")
    
    # Check cache
    print(f"Checking cache for: {request.query}")
    embedding = get_embedding(request.query)
    cached_video = search_similar_videos(embedding)

    if cached_video and cached_video.get('video_path'):
        print(f"Cache hit! returning {cached_video['video_path']}")
        # Get signed URL for the cached video
        try:
           # We return the actual file content for now to maintain frontend compatibility
           video_bytes = supabase.storage.from_("Lesson Videos").download(cached_video['video_path'])
           temp_path = f"final_videos/cached_{uuid.uuid4()}.mp4"
           with open(temp_path, "wb") as f:
               f.write(video_bytes)
           return FileResponse(path=temp_path, media_type='video/mp4', filename='video.mp4')
        except Exception as e:
            print(f"Error serving cached video: {e}")
    
    print("Cache miss, generating...")
    script = generate_script(request.query)
    timing_data = generate_audio(script)
    manim_video_path = generate_manim_video(timing_data)
    final_video_path = stitch_video_and_audio(manim_video_path)
    
    # NOTE: We do NOT save to storage/DB here anymore. 
    # The frontend receives the blob and decides if/when to save.
    
    file_response = FileResponse(path=final_video_path, media_type='video/mp4', filename='video.mp4')
    return file_response

class SaveVideoRequest(BaseModel):
    prompt: str
    video_path: str
    title: str
    tags: str

@app.post('/save-video-metadata')
def save_video_metadata_endpoint(request: SaveVideoRequest, authorization: Annotated[str | None, Header()] = None):
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing Authorization Header")
    
    try:
        token = authorization.split(" ")[1]
        user_response = supabase.auth.get_user(token)
        user_id = user_response.user.id
        
        # Save metadata and generate embedding
        save_video_metadata(user_id, request.prompt, request.video_path, request.title, request.tags)
        
        return {"status": "success", "message": "Video saved to gallery with embeddings"}
    except Exception as e:
        print(f"Error in save-video-metadata: {e}")
        raise HTTPException(status_code=500, detail=str(e))