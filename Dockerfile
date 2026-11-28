FROM python:3.11-slim

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends make \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir scikit-learn pytest

COPY . /app

ENV PYTHONPATH=/app

CMD ["make", "predict"]