FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    NLTK_DATA=/usr/local/share/nltk_data

WORKDIR /app

# Build dependencies for lxml / newspaper3k
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libxml2-dev \
    libxslt1-dev \
    zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && pip install -r requirements.txt

# Pre-download NLTK tokenizer data in case newspaper3k nlp() is called
RUN python -c "import nltk; nltk.download('punkt', download_dir='/usr/local/share/nltk_data'); nltk.download('punkt_tab', download_dir='/usr/local/share/nltk_data')"

# Create a non-root user and ensure /app is writable for SQLite/session files
RUN useradd -m -u 10001 appuser && mkdir -p /app/config /app/data && chown -R appuser:appuser /app

COPY --chown=appuser:appuser bot.py chat.py ./
COPY --chown=appuser:appuser src/ ./src/

USER appuser

CMD ["python", "bot.py"]
