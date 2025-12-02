#!/bin/bash

# Build and run backend with Docker
echo "🔨 Building Docker image..."
docker build -t multimodal-rag .

echo "🚀 Starting backend server..."
docker run -p 8000:8000 --env-file .env multimodal-rag
