FROM python:3.11-slim

# Install system dependencies including Stockfish chess engine
RUN apt-get update && \
    apt-get install -y --no-install-recommends stockfish curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

ENV PORT=8000
ENV HOST=0.0.0.0
EXPOSE 8000

CMD ["python", "run.py"]
