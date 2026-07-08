FROM python:3.11-slim
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY prajanidhi ./prajanidhi
COPY serve.py dashboard.html prajanidhi-counterfactual.html ./
# warm cache ships inside prajanidhi/data/extract_cache_seed.json (see extract.py)

ENV GOOGLE_CLOUD_LOCATION=us-central1
# Cloud Run injects PORT (8080); serve.py reads it.
CMD ["python", "serve.py"]
