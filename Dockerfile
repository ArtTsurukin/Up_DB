FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y \
    gcc python3-dev libjpeg-dev zlib1g-dev \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install gunicorn

COPY app/ ./app/
COPY run.py .

RUN useradd -m appuser
USER appuser

EXPOSE 5000

CMD ["gуunicorn", "-w", "4", "-b", "0.0.0.0:5000", "run:app"]