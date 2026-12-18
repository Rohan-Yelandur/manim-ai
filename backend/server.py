from fastapi import FastAPI
from pydantic import BaseModel
from llm_clients import ClaudeClient
from render import render_scene
from configs import CODE_MODEL

app = FastAPI()

class VideoCreate(BaseModel):
    query: str

@app.post('/create-video')
async def create_video(body: VideoCreate):
    llm = ClaudeClient(model_code=CODE_MODEL)
    manim_code = await llm.generate(body.query)
    return render_scene(manim_code)