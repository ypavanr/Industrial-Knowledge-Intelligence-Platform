FROM python:3.11-slim

WORKDIR /app

# tesseract-ocr pulls in tesseract-ocr-eng by default (Debian "Recommends").
# libmagic1 kept for consistency with the shared package's file-type helpers.
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmagic1 \
    tesseract-ocr \
    && rm -rf /var/lib/apt/lists/*

COPY shared/requirements-base.txt /app/shared-requirements-base.txt
COPY services/ocr-service/requirements.txt /app/service-requirements.txt
RUN pip install --no-cache-dir -r /app/shared-requirements-base.txt -r /app/service-requirements.txt

COPY shared /app/shared
COPY services/ocr-service/app /app/app

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["python", "-m", "app.main"]
