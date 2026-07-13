FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libmagic1 \
    tesseract-ocr \
    tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*

COPY shared/requirements-base.txt /app/requirements-base.txt
COPY services/document-router-service/requirements.txt /app/requirements.txt

# Install dependencies
RUN pip install --no-cache-dir -r /app/requirements-base.txt -r /app/requirements.txt

# Copy shared library
COPY shared /app/shared

# Copy service code
COPY services/document-router-service/app /app/app
COPY services/document-router-service/.env.example /app/.env.example

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["python", "-m", "app.main"]
