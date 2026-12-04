FROM python:3.11-slim-bookworm
WORKDIR /app
RUN apt-get update && apt-get install -y --no-install-recommends nginx openssl curl && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py engine.py ./
COPY backend ./backend
COPY frontend ./frontend
COPY demo_repo ./demo_repo
COPY render_start.sh render_nginx.conf.template ./
EXPOSE 10000
CMD ["bash", "/app/render_start.sh"]
