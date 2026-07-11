FROM python:3.11-slim

WORKDIR /app

COPY gateway/requirements.txt /app/service-requirements.txt
RUN pip install --no-cache-dir -r /app/service-requirements.txt

COPY shared /app/shared
COPY gateway/app /app/app

ENV PYTHONPATH=/app
EXPOSE 8000

CMD ["python", "-m", "app.main"]
