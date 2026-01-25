from supabase import create_client, Client
from configs import SUPABASE_URL, SUPABASE_KEY, GEMINI_NARRATION_MODEL, GEMINI_EMBEDDING_MODEL
from google import genai
import os
from dotenv import load_dotenv

load_dotenv()

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

# Initialize Gemini client for embeddings
gemini_client = genai.Client(api_key=os.getenv('GEMINI_API_KEY'))

def get_embedding(text: str) -> list[float]:
    """Generates an embedding for the given text using Gemini."""
    try:
        result = gemini_client.models.embed_content(
            model=GEMINI_EMBEDDING_MODEL,
            contents=text
        )
        return result.embeddings[0].values
    except Exception as e:
        print(f"Error generating embedding: {e}")
        return []

def upload_video_to_storage(file_path: str, file_name: str) -> str:
    """Uploads video to Supabase Storage 'Lesson Videos' bucket."""
    try:
        with open(file_path, 'rb') as f:
            supabase.storage.from_("Lesson Videos").upload(file_name, f, {"content-type": "video/mp4"})
        return file_name # Return path in bucket
    except Exception as e:
        print(f"Error uploading video: {e}")
        raise e

def search_similar_videos(embedding: list[float], threshold: float = 0.8) -> dict | None:
    """
    Searches for videos with similar prompts using Supabase pgvector.
    Returns the video record if a match is found, otherwise None.
    """
    try:
        response = supabase.rpc(
            'match_videos',
            {
                'query_embedding': embedding,
                'match_threshold': threshold,
                'match_count': 1
            }
        ).execute()
        
        if response.data and len(response.data) > 0:
            return response.data[0]
        return None
    except Exception as e:
        print(f"Error searching similar videos: {e}")
        return None

def save_video_metadata(user_id: str, prompt: str, video_path_in_bucket: str, title: str = "Generated Video", tags: str = "AI Generated"):
    """Saves video metadata and embedding to Supabase 'videos' table."""
    embedding = get_embedding(prompt)
    if not embedding:
        print("Skipping save: Could not generate embedding.")
        return

    try:
        data = {
            "user_id": user_id,
            "title": title,
            "prompt": prompt,
            "video_path": video_path_in_bucket,
            "embedding": embedding,
            "tags": tags 
        }
        supabase.table("videos").insert(data).execute()
        print("Video metadata saved successfully.")
    except Exception as e:
        print(f"Error saving video metadata: {e}")
        raise e

