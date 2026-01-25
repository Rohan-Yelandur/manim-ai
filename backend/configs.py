import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_NARRATION_MODEL = 'gemini-2.5-flash-lite'
GEMINI_MANIM_MODEL = 'gemini-3-flash-preview' # pro makes more errors
GEMINI_EMBEDDING_MODEL = 'text-embedding-004'

ELEVENLABS_MODEL = 'eleven_flash_v2'
ELEVENLABS_VOICE_ID = 'onwK4e9ZLuTAKqWW03F9'

SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_SERVICE_ROLE_KEY') or os.getenv('SUPABASE_PUBLISHABLE_KEY')