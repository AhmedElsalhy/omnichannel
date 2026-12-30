FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    APP_HOST=0.0.0.0 \
    APP_PORT=5000

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY src/requirements.txt src/requirements.txt
RUN pip install --no-cache-dir -r src/requirements.txt

COPY run.py ./
COPY migrations ./migrations
COPY src ./src

RUN mkdir -p src/static/uploads src/logs \
    && useradd --create-home appuser \
    && chown -R appuser:appuser /app
USER appuser

EXPOSE 5000
CMD ["python", "run.py"]
