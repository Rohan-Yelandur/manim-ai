*** System Diagram ***

user query -> cheap gemini call -> script -> elevenlabs -> timestamps -> expensive gemini call ->
manim code -> ffmpeg -> video -> returned to user

Two gemini api calls, first to generate script, second for code.
First uses cheap model, second uses paid model.
Sync audio to animations via word-level timestamps.

Every saved video has it's vector embedding put in the database.
Whenever a prompt is entered, get its embedding and check for a semantically similar video in the database.
If found, return that video, else generate a new one.

Due to limited backend compute, a user grabs a lock when they start
generating videos, and releases it when they finish. This ensures that
only one user can generate a video at a time.

*** Tech Stack ***

FastAPI (ASGI) over Flask (WSGI)

Auth w/ Json Web tokens for session management. Email and password, not OAuth.
Magic links in email.

PostgreSQL database.
S3 for video storage.


*** Prompting ***

Positive prompting is better than negative (What to DO instead of what NOT to do). 
Use few-shot prompting with input output pairs.


*** Fine-tuning ***
Exisiting dataset problems:
- code didn't match the question
- code didn't compile due to syntax errors

Jsonl format to stream data rather than load entire object into memory at once.

Synthetically generated high quality data with Gemini 3 Pro.