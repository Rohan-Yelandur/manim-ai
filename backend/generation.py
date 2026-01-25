from dotenv import load_dotenv
import os
import shutil
import subprocess
import base64
from manim import tempconfig
from google import genai
from google.genai import types
from elevenlabs.client import ElevenLabs
from textwrap import indent
from prompts import code_prompt, script_prompt
from configs import GEMINI_NARRATION_MODEL, GEMINI_MANIM_MODEL, ELEVENLABS_MODEL, ELEVENLABS_VOICE_ID

load_dotenv()
gemini_client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))
elevenlabs_client = ElevenLabs(api_key=os.getenv('ELEVENLABS_API_KEY'))

import shutil
from database import get_embedding, search_similar_videos, save_video_metadata, upload_video_to_storage, supabase

import time

def generate_script(user_query:str) -> str:
    # Get narration script from Gemini  
    retries = 3
    for attempt in range(retries):
        try:
            response = gemini_client.models.generate_content (
                model=GEMINI_NARRATION_MODEL,
                contents=script_prompt(user_query),
                config=types.GenerateContentConfig(
                    safety_settings=[
                        types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_NONE",
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_NONE",
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_NONE",
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_NONE",
                        ),
                    ]
                )
            )
            return response.text
        except Exception as e:
            if "503" in str(e) or "Overloaded" in str(e):
                if attempt < retries - 1:
                    print(f"Gemini 503 Error (Attempt {attempt+1}/{retries}). Retrying in 2s...")
                    time.sleep(2)
                    continue
            raise Exception(f'Gemini API call failed: {str(e)}')
    
def generate_audio(narration_script: str, request_id: str) -> dict:
    # Get audio from ElevenLabs
    try:
        response = elevenlabs_client.text_to_speech.convert_with_timestamps(
            voice_id=ELEVENLABS_VOICE_ID,
            model_id=ELEVENLABS_MODEL,
            text=narration_script,
            output_format="mp3_44100_128"
        )
    except Exception as e:
        raise Exception(f'ElevenLabs API call failed: {str(e)}')

    # 2. Save audio file with unique ID
    os.makedirs('elevenlabs_audios', exist_ok=True)
    audio_bytes = base64.b64decode(response.audio_base_64)
    with open(f'elevenlabs_audios/audio_{request_id}.mp3', 'wb') as audio_file:
        audio_file.write(audio_bytes)

    # 3. Convert character-level timings to word-level timings
    alignment = response.alignment
    characters = alignment.characters
    start_times = alignment.character_start_times_seconds
    timing_dict = {}
    current_word = ''
    word_start = None
    for char, start_time in zip(characters, start_times):
        if char.isspace():
            if current_word:
                timing_dict[current_word] = word_start
                current_word = ''
                word_start = None
        else:
            if word_start is None:
                word_start = start_time
            current_word += char
    if current_word:
        timing_dict[current_word] = word_start
    
    return timing_dict

def generate_manim_video(timing_data: str, request_id: str) -> str:
    # Get manim code from Gemini
    retries = 3
    for attempt in range(retries):
        try:
            response = gemini_client.models.generate_content (
                model=GEMINI_MANIM_MODEL,
                contents=code_prompt(timing_data),
                config=types.GenerateContentConfig(
                    safety_settings=[
                        types.SafetySetting(
                            category="HARM_CATEGORY_DANGEROUS_CONTENT",
                            threshold="BLOCK_NONE",
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_HATE_SPEECH",
                            threshold="BLOCK_NONE",
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_HARASSMENT",
                            threshold="BLOCK_NONE",
                        ),
                        types.SafetySetting(
                            category="HARM_CATEGORY_SEXUALLY_EXPLICIT",
                            threshold="BLOCK_NONE",
                        ),
                    ]
                )
            )
            if not response.text:
                print(f"Gemini response has no text. \nFinish Reason: {response.candidates[0].finish_reason if response.candidates else 'No candidates'}")
                raise Exception("Gemini returned empty text (probably blocked by safety filters)")
            
            code = response.text.replace('```python\n', '').replace('\n```', '')
            break # Success
        except Exception as e:
            if "503" in str(e) or "Overloaded" in str(e):
                if attempt < retries - 1:
                    print(f"Gemini 503 Error (Attempt {attempt+1}/{retries}). Retrying in 2s...")
                    time.sleep(2)
                    continue
            raise Exception(f'Gemini API call failed: {str(e)}')

    # Execute manim code and render the video
    try:
        # Create a safe, unique class name
        safe_id = request_id.replace("-", "_")
        class_name = f"ManimScene_{safe_id}"
        
        # Replace the default class name in the generated code
        # Assuming the generated code typically uses 'ManimScene' or 'Solution' or similar
        # We'll just append our class definition at the end or wrap it, but the prompt asks for 'ManimScene'.
        # A robust way is to dynamically rename the class in the string, or just accept whatever and find it.
        # However, to avoid conflicts, we should explicitly ask the LLM to name it weirdly OR we just rename it here.
        # Simplest approach: Replace "class ManimScene" with "class ManimScene_{safe_id}"
        
        code = code.replace("class ManimScene(Scene):", f"class {class_name}(Scene):")
        
        exec_globals = {}
        full_code = f'''
from manim import *
{code}
        '''
        exec(full_code, exec_globals)
        with tempconfig({
            'quality': 'low_quality',
            'frame_rate': 10,
            'media_dir': 'manim_videos', # We can use a shared dir or unique dir. 
            'verbosity': 'ERROR',
            'flush_cache': True,
            'output_file': f'{class_name}.mp4' # explicit output filename
        }):
            scene = exec_globals.get(class_name)()
            scene.render()
            manim_video_path = scene.renderer.file_writer.movie_file_path
    
    except Exception as e:
        print(f"Error rendering Manim video: {e}")
        # Improve error logging by printing the code that failed
        print(f"Failed Code:\n{code}")
        raise Exception(f'Rendering the Manim video failed: {str(e)}')
        
    return manim_video_path

def stitch_video_and_audio(video_path: str, request_id: str) -> str:
    os.makedirs('final_videos', exist_ok=True)
    unique_filename = f"video_{request_id}.mp4"
    output_path = f"final_videos/{unique_filename}"
    audio_path = f"elevenlabs_audios/audio_{request_id}.mp3"
    
    result = subprocess.run([
        'ffmpeg',
        '-i', f'{video_path}',
        '-i', audio_path,
        '-c:v', 'copy',
        '-c:a', 'aac',
        '-strict', 'experimental',
        '-y',
        output_path
    ], capture_output=True, text=True)
    
    if result.returncode != 0:
        raise Exception(f'FFmpeg failed: {result.stderr}')
    
    return output_path

def cleanup_files(request_id: str, video_path: str = None):
    """Removes temporary files associated with a request ID."""
    print(f"Cleaning up files for {request_id}...")
    try:
        # Remove audio
        audio_path = f"elevenlabs_audios/audio_{request_id}.mp3"
        if os.path.exists(audio_path):
            os.remove(audio_path)
            
        # Remove final video if provided (usually we just return it, so maybe don't delete immediately? 
        # Actually, if we return FileResponse(background=cleanup), we shouldn't delete the final video yet.
        # The user asked to remove "related data", which implies intermediates.)
        
        # Remove Manim temp files if possible. 
        # Since Manim creates a deep directory structure, we might want to clean up specific files.
        # But 'manim_videos' is a cache.
        
        # We can try to remove the specific video file generated by Manim
        # We don't have the exact path here easily unless passed, but we can infer or ignore.
        pass
            
    except Exception as e:
        print(f"Error during cleanup: {e}")