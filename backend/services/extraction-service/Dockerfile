FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (tesseract and magic)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libmagic1 \
    tesseract-ocr \
    tesseract-ocr-eng \
    libgl1 \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

COPY shared/requirements-base.txt /app/requirements-base.txt
COPY services/extraction-service/requirements.txt /app/requirements.txt

# Install dependencies
RUN pip install --no-cache-dir -r /app/requirements-base.txt -r /app/requirements.txt

# Copy shared library
COPY shared /app/shared

# Copy service code
COPY services/extraction-service/app /app/app

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["python", "-m", "app.main"]
