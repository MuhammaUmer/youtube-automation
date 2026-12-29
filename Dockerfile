# Lightweight: python slim + ffmpeg CPU only. No GPU, no local AI model.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY yt_auto/ yt_auto/
COPY config.example.yaml .
# 8GB RAM laptop: cap container memory, one render at a time inside
CMD ["python", "-m", "yt_auto", "run-daily"]
