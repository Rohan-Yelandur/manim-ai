FROM manimcommunity/manim:v0.22.1
USER root
RUN mkdir -p /app /rendered_videos && chown -R manimuser /app /rendered_videos
WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt
USER manimuser
COPY . .
EXPOSE 8000
CMD ["python", "-m", "uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8000"]