FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

COPY backend/ /app/backend/

RUN python -m pip install --no-cache-dir --upgrade pip \
    && python -m pip install --no-cache-dir /app/backend

RUN mkdir -p /app/downloads

EXPOSE 8787

CMD ["uvicorn", "universal_crawler.server:create_app", "--factory", "--host", "0.0.0.0", "--port", "8787"]
