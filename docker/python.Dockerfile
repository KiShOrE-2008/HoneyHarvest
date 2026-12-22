# Generic image for every HoneyHarvest Python service.
# Build with:  --build-arg SERVICE_DIR=<folder>   (e.g. devices/soil_sensor, tests)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && useradd --create-home --uid 1000 app

COPY common/ common/
ARG SERVICE_DIR
COPY ${SERVICE_DIR}/ ${SERVICE_DIR}/

USER app
