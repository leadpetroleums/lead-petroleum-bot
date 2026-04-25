# Render deployment - Lead Petroleum AI Chatbot
# Base image: Python 3.12 slim (minimal, ~160MB)
FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy project files
COPY requirements.txt .
COPY data/ ./data/
COPY api/ ./api/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Expose port (Render will use this)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Start the FastAPI server
# Render sets PORT env var; default to 8000 if not set
CMD ["sh", "-c", "uvicorn api.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
