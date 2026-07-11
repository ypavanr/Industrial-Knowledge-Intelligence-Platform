FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends libmagic1 && \
    rm -rf /var/lib/apt/lists/*

COPY shared/requirements-base.txt /app/shared-requirements-base.txt
COPY services/classifier-service/requirements.txt /app/service-requirements.txt
RUN pip install --no-cache-dir -r /app/shared-requirements-base.txt -r /app/service-requirements.txt

COPY shared /app/shared
COPY services/classifier-service/app /app/app

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["python", "-m", "app.main"]
