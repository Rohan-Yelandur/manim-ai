# Manim AI

# Setup

Project requires `.env` file for environment variables. Follow the template in `.env.example`

## Run the server in docker

1. Build an image: `docker build -t manim-ai:latest .`

2. Run the container: `docker run -p 8000:8000 --env-file .env manim-ai:latest`

The server will now be accessible from port 8000 on your local machine.

Optionally look inside the container using `docker exec -it <container id> /bin/bash`.

# Design

## Backend

### Switching Inference Providers

## Frontend

