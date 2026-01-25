# Use the official Manim Community image as the base
# This image comes with Python, Manim, FFmpeg, LaTeX, and all system dependencies pre-installed.
# It is heavily recommended for Manim deployments to avoid dependency hell.
FROM manimcommunity/manim:v0.18.1

# Switch to root to install python packages
USER root

# Set working directory
WORKDIR /app

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies
# We use --no-cache-dir to keep the image smaller
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Create necessary directories for temp files
RUN mkdir -p elevenlabs_audios final_videos manim_videos

# Expose the port the app runs on
EXPOSE 8000

# Command to run the application
# We use 0.0.0.0 to allow external access (required for Render)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
